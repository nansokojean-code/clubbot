#!/usr/bin/env python3
"""v5 typography examples: letters built from the elements of the picture (like the Doom reference,
where the medallion on his chest IS the O).

  E1 AUSRUESTUNG  Bobby's captain helmet (File 1, 154.45 s): the leather front piece
                  "LOS ANGELES 118 CAPTAIN" is the O, the two rails of the truck are the bars of the E
  E2 UMGEBUNG     church (File 1, 98.35 s): LOVE stands vertically in the nave - the rose window
                  is the O, the two wall lamps sit at the tips of the V, the E glows in the open door
                  behind the figure walking in
  E3 SILHOUETTE   firefighter at the lab door (File 1, 4.40 s): the helmeted head with the glowing
                  mask is the O, the raised arm cuts through the L, V and E stand in the door's backlight

Usage: examples_v5.py --source FILE1 --cache DIR --ex E1 --out clip.mp4 [--stills t1,t2 --stilldir DIR]
"""
import argparse, math, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_v4 as V4
from render_v4 import R, K, W, H, FPS, Masker2

F = 'Montserrat-Black.ttf'
CAP = K.cap_height(F, 1000) / 1000.0
SQ = 1080                    # square picture band for E1 / E3
SQ_Y0 = (H - SQ) // 2
OPACITY_MUL = 1.0           # global letter opacity factor (the final edit makes them more transparent)

V4.SHOTS['e1'] = dict(out=[0.0, 2.20], src=154.40, sp=0.55, look=('funeral', dict(sat=0.78, con=0.30)), ev=0.10)
V4.SHOTS['e2'] = dict(out=[0.0, 2.40], src=98.35, sp=0.30, look=('cold', dict(sat=0.80, gain=(1.03, 0.99, 0.97))), ev=0.30)
V4.SHOTS['e3'] = dict(out=[0.0, 2.10], src=4.40, sp=0.43, look=('base', dict(gain=(1.06, 0.99, 0.93), con=0.32)), ev=0.30)
for sid in ('e1', 'e2', 'e3'):
    s = V4.SHOTS[sid]
    base, ov = s['look']
    s['preset'] = 'v5_' + sid
    R.PRESETS[s['preset']] = dict(R.PRESETS[base], **ov)

DEFAULT = dict(
    E1=dict(sid='e1', dur=2.20, beats=[0.00, 0.56, 1.12, 1.67], shine=1.85),
    E2=dict(sid='e2', dur=2.40, beats=[0.05, 0.63, 1.25, 1.86], shine=2.00),
    E3=dict(sid='e3', dur=2.10, beats=[0.23, 0.60, 0.98, 1.20], shine=1.45),
)
SONG = dict(E1=(22.80, 25.00), E2=(15.05, 17.45), E3=(0.0, 2.10))


# ---------------------------------------------------------------- glyphs placed by their real size
def glyph(ch, cx, cy, cap, sx=1.0, sy=1.0, op=1.0):
    """one letter whose cap height is `cap` px, centred on (cx, cy)"""
    g = K.layout(ch, F, cap / CAP, 0, 0)[0]
    g.update(x=cx, y=cy, sx=sx, sy=sy, op=op)
    return g


def letter_alpha(gs, blur=0.0):
    a = np.zeros((H, W), np.float32)
    for g in gs:
        K.draw(a, g)
    if blur > 0.3:
        a = cv2.GaussianBlur(a, (0, 0), blur)
    return a


def appear(t, t0, d=0.16):
    return K.ease_out((t - t0) / d) if t >= t0 else 0.0


# ---------------------------------------------------------------- integration of the letters into the light of the shot
def integrate(x, a, occ=None, top=(1.0, 0.98, 0.95), bottom=(0.70, 0.72, 0.74), light=0.55, opacity=0.86,
              shadow=0.45, glow=0.30, shine=None, texture=0.55):
    """composite letter alpha `a` into x so the letters take the light, texture and shadow of the scene"""
    opacity *= OPACITY_MUL
    if occ is not None:
        a = a * (1 - occ)
    if a.max() < 0.003:
        return x
    small = cv2.resize(x, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    env = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
    envL = env.mean(axis=2, keepdims=True)
    gy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    base = np.array(top, np.float32) * (1 - gy) + np.array(bottom, np.float32) * gy
    # letters are lit by the scene: brighter where the shot is bright, coloured by its light
    col = base * (1 - light) + light * (0.35 + 1.6 * env / max(1e-3, float(envL.mean()) * 2 + 0.15))
    col = np.clip(col, 0, 1.15)
    # film texture inside the letters (fine detail of the shot shows through)
    gray = x.mean(axis=2, keepdims=True)
    detail = gray - cv2.GaussianBlur(gray, (0, 0), 2.0)[..., None]
    col = col + texture * detail
    if shine is not None:
        col = col + shine[..., None] * 0.5
    # soft contact shadow so the letters sit in the picture, not on top of it
    if shadow > 0:
        sh = cv2.GaussianBlur(np.roll(np.roll(a, 6, axis=0), 4, axis=1), (0, 0), 9) * shadow
        x = x * (1 - (sh * (1 - a))[..., None])
    aa = (a * opacity)[..., None]
    x = x * (1 - aa) + col * aa
    if glow > 0:
        gl = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 6),
                        (W, H), interpolation=cv2.INTER_LINEAR)
        x = x + gl[..., None] * glow * 0.35 * np.clip(env / max(1e-3, float(env.max())), 0.3, 1.0)
    return x


def ellipse_mask(cx, cy, ax, ay, ang, feather=3.0):
    m = np.zeros((H, W), np.float32)
    cv2.ellipse(m, (int(cx), int(cy)), (int(ax), int(ay)), ang, 0, 360, 1.0, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), feather)


# ---------------------------------------------------------------- the three examples
class Example:
    def __init__(self, ex, src, cfg=None):
        self.ex, self.src = ex, src
        self.cfg = cfg or DEFAULT[ex]
        self.masker = None
        self.prev = None
        self.pts = None
        self.off = np.zeros(2, np.float32)
        self.state = {}

    # plate: square band with soft fill (E1, E3) or full frame (E2)
    def plate(self, sid, t, cx, cy, z):
        o0, o1 = V4.SHOTS[sid]['out']
        view = dict(sid=sid, cx=cx, cy=cy, z=z, t0=o0, t1=o1)
        t = t + o0                                        # local time -> shot time
        if self.ex == 'E2':
            return V4.sample(self.src, view, t, W, H), None
        x = np.zeros((H, W, 3), np.float32)
        bg = V4.sample(self.src, view, t, W // 6, H // 6)
        x[:] = cv2.resize(cv2.GaussianBlur(bg, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR) * 0.28
        x[SQ_Y0:SQ_Y0 + SQ] = V4.sample(self.src, view, t, W, SQ)
        region = np.zeros((H, W), np.float32)
        region[SQ_Y0:SQ_Y0 + SQ] = 1
        sh = cv2.GaussianBlur(region, (0, 0), 18)
        x *= (1 - 0.55 * np.clip(sh - region, 0, 1))[..., None]
        return x, region

    def track(self, x, roi):
        """median optical flow of features inside roi (x0, y0, x1, y1) -> accumulated offset"""
        g = cv2.cvtColor((np.clip(x, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        if self.prev is not None and self.pts is not None and len(self.pts) >= 5:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(self.prev, g, self.pts, None, winSize=(31, 31), maxLevel=3)
            ok = st.ravel() == 1
            if ok.sum() >= 5:
                self.off += np.clip(np.median((nxt[ok] - self.pts[ok]).reshape(-1, 2), axis=0), -30, 30)
        m = np.zeros_like(g)
        x0, y0, x1, y1 = [int(v) for v in roi]
        m[max(0, y0 + int(self.off[1])):y1 + int(self.off[1]), max(0, x0 + int(self.off[0])):x1 + int(self.off[0])] = 255
        self.pts = cv2.goodFeaturesToTrack(g, 120, 0.01, 6, mask=m)
        self.prev = g
        return self.off.copy()

    def masks(self, x, region):
        if self.masker is None:
            self.masker = Masker2()
        p, h = self.masker.both(0, x)
        if region is not None:
            p, h = p * region, h * region
        return p, h

    # ------------------------------------------------------------ E1
    def e1(self, t):
        # square crop of File 1 x 154..746 -> output: X = cx * 1.824, Y = 420 + cy * 1.824
        sc = SQ / 592.0
        zt = 1.0 + 0.035 * t / self.cfg['dur']          # slow push-in
        x, region = self.plate(self.cfg['sid'], t, 450 / 1050, 0.5, zt)
        off = self.track(x, (200, SQ_Y0 + 200, 1080, SQ_Y0 + 760))

        def P(cx, cy):                                    # crop px -> output px (with push-in about the centre)
            X = (cx - 296) * sc * zt + W / 2 + off[0]
            Y = (cy - 296) * sc * zt + SQ_Y0 + SQ / 2 + off[1]
            return X, Y
        cap = 106 * sc * zt
        beats = self.cfg['beats']
        ox, oy = P(282, 302)
        # the badge is the O: rotoscoped ellipse, it lights up on its beat like the medallion
        k_o = appear(t, beats[1], 0.20)
        badge = ellipse_mask(ox, oy, 104 * sc * zt, 64 * sc * zt, -3)
        x = x * (1 + badge[..., None] * (0.30 * k_o + 0.35 * K.beat_env(t, [beats[1]], 0.25)))
        rim = np.clip(ellipse_mask(ox, oy, 112 * sc * zt, 71 * sc * zt, -3, 4) - ellipse_mask(ox, oy, 104 * sc * zt, 64 * sc * zt, -3, 4), 0, 1)
        gs = []
        bl = 0.0
        for ch, (cx, cy), t0 in (('L', P(130, 318), beats[0]), ('V', P(437, 318), beats[2]), ('E', P(530, 318), beats[3])):
            k = appear(t, t0)
            if k > 0:
                gs.append(glyph(ch, cx, cy, cap * (1.12 - 0.12 * k), op=k))
                bl = max(bl, (1 - k) * 6)
        a = letter_alpha(gs, bl)
        a = np.maximum(a, rim * 0.85 * k_o)               # a thin light rim closes the O around the badge
        shine = K.sweep(t, self.cfg['shine'], dur=0.40)
        return integrate(x, a, occ=None, top=(1.0, 0.99, 0.97), bottom=(0.78, 0.80, 0.82), light=0.45,
                         opacity=0.84, shine=shine), region

    # ------------------------------------------------------------ E2
    def e2(self, t):
        # full 9:16 frame, File-1 window x 356..689 (crop of the 592 square from x 226: 130..463)
        zt = 1.0 + 0.04 * t / self.cfg['dur']
        x, region = self.plate(self.cfg['sid'], t, 522 / 1050, 0.5, zt)
        s = H / 592.0

        def P(cx, cy):                                    # square-crop px (x0 = 226) -> output
            X = (cx + 226 - 522) * s * zt + W / 2
            Y = (cy - 296) * s * zt + H / 2
            return X, Y
        beats = self.cfg['beats']
        person, head = self.masks(x, region)
        cap = 105 * s * zt
        # O: the rose window brightens on its beat and a ring of light closes around it
        wx, wy = P(298, 197)
        k_o = appear(t, beats[1], 0.25)
        win = ellipse_mask(wx, wy, 50 * s * zt, 50 * s * zt, 0, 6)
        x = x * (1 + win[..., None] * (0.35 * k_o + 0.45 * K.beat_env(t, [beats[1]], 0.30)))
        rim = np.clip(ellipse_mask(wx, wy, 62 * s * zt, 62 * s * zt, 0, 5) - ellipse_mask(wx, wy, 53 * s * zt, 53 * s * zt, 0, 5), 0, 1)
        gs = []
        bl = 0.0
        for ch, (cx, cy), t0, sx in (('L', P(298, 92), beats[0], 1.0), ('V', P(296, 340), beats[2], 1.45)):
            k = appear(t, t0, 0.22)
            if k > 0:
                gs.append(glyph(ch, cx, cy + (1 - k) * 40, cap * (1.08 - 0.08 * k), sx=sx, op=k))
                bl = max(bl, (1 - k) * 7)
        a = letter_alpha(gs, bl)
        a = np.maximum(a, rim * 0.80 * k_o)
        # the E stands in the door light behind the figure walking in (rotoscoped by the person mask)
        dx0, dy0 = P(250, 370)
        dx1, dy1 = P(350, 560)
        door = np.zeros((H, W), np.float32)
        door[int(dy0):int(dy1), int(dx0):int(dx1)] = 1
        occ = person * cv2.GaussianBlur(door, (0, 0), 4)
        # the E is a shadow letter standing in the blown-out door light, like the figure walking in
        k_e = appear(t, beats[3], 0.22)
        if k_e > 0:
            ex_, ey_ = P(300, 465)
            ae = letter_alpha([glyph('E', ex_, ey_ + (1 - k_e) * 30, cap * 0.95 * (1.08 - 0.08 * k_e), sx=0.92, op=k_e)],
                              (1 - k_e) * 7)
            ae = cv2.GaussianBlur(ae, (0, 0), 1.6)            # soft edge: light wraps around it
            x = x * (1 - 0.82 * ae[..., None]) + 0.82 * ae[..., None] * np.array([0.10, 0.09, 0.08], np.float32)
        return integrate(x, a, occ=occ, top=(0.95, 0.97, 1.0), bottom=(1.0, 1.0, 1.0), light=0.60,
                         opacity=0.80, shadow=0.25, glow=0.45, shine=K.sweep(t, self.cfg['shine'], dur=0.35)), region

    # ------------------------------------------------------------ E3
    def e3(self, t):
        sc = SQ / 592.0
        x, region = self.plate(self.cfg['sid'], t, 600 / 1050, 0.5, 1.0)
        person, head = self.masks(x, region)
        # follow the glowing mask: warm bright pixels inside the head area
        b, g_, r = x[..., 0], x[..., 1], x[..., 2]
        warm = ((r > 0.42) & (r > b + 0.12)).astype(np.float32) * region
        prev = self.state.get('o', (W / 2 + (310 - 296) * sc, SQ_Y0 + 225 * sc))
        y0, y1 = int(prev[1] - 160), int(prev[1] + 160)
        x0, x1 = int(prev[0] - 200), int(prev[0] + 200)
        sub = warm[max(0, y0):y1, max(0, x0):x1]
        if sub.sum() > 40:
            yy, xx = np.nonzero(sub)
            c = (float(xx.mean()) + max(0, x0), float(yy.mean()) + max(0, y0))
            prev = (0.6 * prev[0] + 0.4 * c[0], 0.6 * prev[1] + 0.4 * c[1])
        self.state['o'] = prev
        ox, oy = prev[0], prev[1] - 30 * sc                # head centre sits a little above the mask glow
        cap = 140 * sc
        hits = self.cfg['beats']
        gs = []
        bl = 0.0
        for ch, cx, t0 in (('L', W / 2 + (100 - 296) * sc, hits[0]), ('V', W / 2 + (455 - 296) * sc, hits[2]),
                           ('E', W / 2 + (560 - 296) * sc, hits[3])):
            k = appear(t, t0, 0.10)
            if k > 0:
                gs.append(glyph(ch, cx, SQ_Y0 + 228 * sc, cap * (1.15 - 0.15 * k), op=k))
                bl = max(bl, (1 - k) * 6)
        # the O is drawn around the head: his helmet fills the counter, the visor glows inside it
        k_o = appear(t, hits[1], 0.10)
        if k_o > 0:
            go = glyph('O', ox, oy, cap * 1.10 * (1.15 - 0.15 * k_o), op=k_o)
            gs.append(go)
        a = letter_alpha(gs, bl)
        # letters behind his body (silhouette), the visor glow pulses on the hits
        x = x * (1 + (warm * 0.0)[..., None])
        glowmap = cv2.GaussianBlur(warm, (0, 0), 12)
        x = x + glowmap[..., None] * np.array([0.25, 0.45, 0.9], np.float32) * (0.4 + 0.8 * K.beat_env(t, hits, 0.18))
        return integrate(x, a, occ=person, top=(0.92, 0.98, 1.0), bottom=(0.70, 0.80, 0.84), light=0.65,
                         opacity=0.86, shadow=0.20, glow=0.50, shine=K.sweep(t, self.cfg['shine'], dur=0.40)), region

    def composite(self, t):
        """local time -> (picture with integrated letters, band region) - used by the full edit"""
        return getattr(self, self.ex.lower())(t)

    def frame(self, t, i):
        x, region = getattr(self, self.ex.lower())(t)
        d = self.cfg['dur']
        x = x * min(1.0, K.smooth(t / 0.15)) * (1 - K.smooth((t - (d - 0.25)) / 0.25))
        x *= R.VIGNETTE
        L = np.clip(x.mean(axis=2, keepdims=True), 0, 1)
        x += R.GRAIN[i % 8][..., None] * (0.022 + 0.03 * L * (1 - L))
        return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', required=True)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--ex', required=True, choices=['E1', 'E2', 'E3'])
    ap.add_argument('--out')
    ap.add_argument('--stills')
    ap.add_argument('--stilldir', default='.')
    ap.add_argument('--song')
    a = ap.parse_args()
    src = V4.Source(a.source, a.cache)
    sid = 'e' + a.ex[1]
    dur = V4.SHOTS[sid]['out'][1]
    n = int(round(dur * FPS))
    want = set()
    if a.stills:
        want = {int(round(float(s) * FPS)) for s in a.stills.split(',')}
        os.makedirs(a.stilldir, exist_ok=True)
    ex = Example(a.ex, src)
    p = None
    if a.out:
        s0, s1 = SONG[a.ex]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-ss', f'{s0}', '-t', f'{dur}', '-i', a.song,
                              '-filter_complex', f'[1:a]aresample=48000,afade=t=in:d=0.08,afade=t=out:st={dur - 0.3}:d=0.3[a]',
                              '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high',
                              '-b:v', '25M', '-maxrate', '30M', '-bufsize', '50M', '-pix_fmt', 'yuv420p',
                              '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                              '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', a.out],
                             stdin=subprocess.PIPE)
    last = max(want) if want and not a.out else n - 1
    for i in range(min(n, last + 1)):          # frames in order: trackers need every frame
        fr = ex.frame(i / FPS, i)
        if i in want:
            cv2.imwrite(os.path.join(a.stilldir, f'{a.ex}_{i / FPS:05.2f}.png'), fr)
        if p:
            p.stdin.write(fr.tobytes())
    if p:
        p.stdin.close()
        p.wait()


if __name__ == '__main__':
    main()
