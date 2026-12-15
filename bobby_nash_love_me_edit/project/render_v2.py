#!/usr/bin/env python3
"""v2 renderer: LOVE ME edit with kinetic typography (preview build).

The preview contains the opening (0.00-13.20 s of the edit: farewell + drop) and the
ending (22.22-28.40 s: funeral + portrait), separated by 0.3 s black.

Usage:
  render_v2.py --source FILE1 --out preview_video.mp4 [--stills t1,t2 --stilldir DIR]
"""
import argparse, math, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
import kinetic as K
from kinetic import W, H

FPS = 60
F_BLACK = 'Montserrat-Black.ttf'
F_SUB = 'Montserrat-ExtraBoldItalic.ttf'

SEGMENTS = [(0.0, 13.20), (22.22, 28.40)]   # parts of the edit timeline in the preview
GAP = 0.30
BLACKS = [(0.0, 0.23), (3.95, 4.30), (6.90, 7.27), (9.80, 10.20)]

# ---------------------------------------------------------------- shots
# grade: (base preset, overrides) -> every shot gets its own look
SHOTS = [
    dict(id=1,  out=[0.23, 1.40],  src_in=0.40,  speed=1.0, cx=0.62, cy=0.45, z=[1.05, 1.13], look=('base', dict(gain=(1.06, 0.99, 0.93), con=0.32)), ev=0.25, trans_in='flash'),
    dict(id=2,  out=[1.40, 3.27],  src_in=28.03, speed=1.0, cx=0.67, cy=0.45, z=[1.00, 1.05], look=('base', dict(gain=(1.03, 0.99, 0.97), sat=0.85)), ev=0.32, dof=True),
    dict(id=3,  out=[3.27, 3.95],  src_in=31.20, speed=1.0, cx=0.45, cy=0.45, z=[1.04, 1.09], look=('base', dict(gain=(1.05, 0.985, 0.95))), ev=0.22),
    dict(id=4,  out=[4.30, 5.55],  src_in=37.30, speed=1.0, cx=0.46, cy=0.45, z=[1.00, 1.06], look=('base', dict(gain=(1.02, 0.99, 0.98), con=0.34)), ev=0.20),
    dict(id=5,  out=[5.55, 6.90],  src_in=40.60, speed=1.0, cx=0.54, cy=0.45, z=[1.00, 1.04], look=('base', dict(gain=(1.05, 0.985, 0.95), sat=0.78)), ev=0.35, dof=True),
    dict(id=6,  out=[7.27, 8.74],  src_in=43.45, speed=1.0, cx=0.56, cy=0.42, z=[1.00, 1.07], look=('cold', dict(sat=0.80)), ev=0.42, dof=True),
    dict(id=7,  out=[8.74, 9.80],  src_in=48.85, speed=1.0, cx=0.57, cy=0.45, z=[1.02, 1.12], zoom_end=(9.40, 1.45), look=('base', dict(gain=(1.0, 0.99, 1.0), con=0.34)), ev=0.20),
    dict(id=8,  out=[10.20, 11.25], src_in=75.55, speed=1.0, cx=0.53, cy=0.42, z=[1.30, 1.03], zease='out', look=('cold', dict(con=0.36, gain=(1.08, 0.99, 0.93))), ev=0.25, trans_in='flash_zoom', shake=16, chroma=True),
    dict(id=9,  out=[11.25, 11.85], src_in=78.75, speed=1.0, cx=0.48, cy=0.40, z=[1.10, 1.02], zease='out', look=('base', dict(gain=(1.04, 1.0, 0.95))), ev=0.45, trans_in='pulse'),
    dict(id=10, out=[11.85, 12.54], src_in=84.00, speed=1.0, cx=0.49, cy=0.45, z=[1.10, 1.02], zease='out', look=('base', dict(gain=(1.02, 0.99, 0.99), sat=0.76)), ev=0.10, trans_in='pulse'),
    dict(id=11, out=[12.54, 13.20], src_in=88.25, speed=1.0, cx=0.67, cy=0.40, z=[1.10, 1.02], zease='out', look=('cold', dict()), ev=0.65, trans_in='pulse'),
    dict(id=21, out=[22.22, 22.80], src_in=133.85, speed=1.0, cx=0.52, cy=0.50, z=[1.06, 1.00], look=('funeral', dict(sat=0.66)), ev=0.0, trans_in='dark'),
    dict(id=22, out=[22.80, 23.36], src_in=145.50, speed=1.0, cx=0.55, cy=0.45, z=[1.05, 1.00], look=('funeral', dict(gain=(1.06, 0.985, 0.94))), ev=0.08, trans_in='dissolve:0.12'),
    dict(id=23, out=[23.36, 23.92], src_in=154.00, speed=1.0, cx=0.33, cy=0.45, z=[1.05, 1.00], look=('funeral', dict(con=0.34)), ev=0.0, trans_in='dissolve:0.12'),
    dict(id=24, out=[23.92, 24.95], src_in=156.40, speed=0.80, cx=0.32, cy=0.42, z=[1.08, 1.00], look=('funeral', dict(sat=0.72)), ev=0.05, trans_in='dissolve:0.12', dof=True),
    dict(id=25, out=[24.95, 28.40], src_in=120.42, speed=0.60, cx=0.82, cy=[0.36, 0.44], z=[1.38, 1.14], look=('final', dict(sat=0.70)), ev=0.15, trans_in='dissolve:0.50'),
]
for s in SHOTS:
    base, ov = s.pop('look')
    name = f"shot{s['id']}"
    R.PRESETS[name] = dict(R.PRESETS[base], **ov)
    s['grade'] = name

# ---------------------------------------------------------------- typography scenes
def word_ext(text, font, size, cx, base, tracking=0.0):
    return K.layout(text, font, size, cx, base, tracking)


def blank():
    return np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)


def sc_intro(t, ctx):
    """0.23-1.40  LOVE letter by letter, one giant letter per hit, word pans, then snaps together."""
    hits = [0.23, 0.60, 0.98, 1.20]
    n = sum(1 for h in hits if t >= h)
    back, front = blank()
    if n == 0:
        return back, front
    u_fit = K.ease_out((t - 1.20) / 0.20)
    size = 1250 + (470 - 1250) * u_fit
    letters = word_ext('LOVE', F_BLACK, size, 0, 0)
    # pan so that the newest letter sits in the middle; at the end the whole word is centred
    idx = n - 1
    prev_idx = max(0, idx - 1)
    pu = K.ease_out((t - hits[idx]) / 0.12)
    target = letters[prev_idx]['x'] + (letters[idx]['x'] - letters[prev_idx]['x']) * pu
    shift = (W / 2 - target) * (1 - u_fit) + (W / 2) * u_fit
    cap = K.cap_height(F_BLACK, size)
    for i, g in enumerate(letters[:n]):
        g['x'] += shift
        g['y'] += H / 2 + cap / 2
        age = t - hits[i]
        k = K.ease_out(age / 0.09)
        sc = 1.35 - 0.35 * k
        g['size'] *= sc
        g['x'] = W / 2 + (g['x'] - W / 2) * 1.0
        g['op'] = 0.62 * k + 0.25 * math.exp(-age / 0.12)
        K.draw(back, g)
    return back, front


def sc_love3d(t, ctx):
    """1.40-3.27  Variant A: giant LOVE in 3D perspective behind Bobby, bigger than him, tracked."""
    back, front = blank()
    tr = ctx['track'] * 0.55
    u = (t - 1.40) / 1.87
    pop = 1 + 0.08 * math.exp(-(t - 1.40) / 0.06)
    env = K.beat_env(t, [1.95, 2.53, 3.11])
    size = 430 * pop * (1 + 0.02 * env)
    letters = word_ext('LOVE', F_BLACK, size, W / 2 + tr[0], 1760 + tr[1], tracking=8 + 30 * u)
    for g in letters:
        g['op'] = min(0.92, 0.62 + 0.16 * env)
        K.draw(back, g)
    back = K.perspective(back, ry=-24, rx=14, rz=-4, cx=W / 2, cy=1600)
    return back, front


def sc_behind_head(t, ctx):
    """3.27-3.95  Variant D: small LOVE right behind the head (Buck's helmet)."""
    back, front = blank()
    tr = ctx['track'] * 0.8
    k = K.ease_out((t - 3.27) / 0.08)
    for g in word_ext('LOVE', F_BLACK, 300 * (1.2 - 0.2 * k), W / 2 + tr[0], 560 + tr[1]):
        g['op'] = 0.75 * k
        K.draw(back, g)
    return back, front


def sc_spread(t, ctx):
    """4.30-5.55  text in front of the person, the letters burst apart on the beat."""
    back, front = blank()
    u = K.ease_out((t - 4.92) / 0.22)
    tracking = -15 + 95 * u + 12 * (t - 4.30)
    k = K.ease_out((t - 4.30) / 0.10)
    for g in word_ext('LOVE', F_BLACK, 250, W / 2, 1640, tracking=tracking):
        g['op'] = 0.52 * k + 0.25 * K.beat_env(t, [4.92, 5.50], 0.12)
        K.draw(front, g)
    return back, front


def sc_stack(t, ctx):
    """5.55-6.90  Bobby on the right, LOVE stacked on the free left side, letters revealed by masks."""
    back, front = blank()
    times = [5.55, 5.85, 6.08, 6.38]
    for i, (ch, t0) in enumerate(zip('LOVE', times)):
        if t < t0:
            continue
        p = K.ease_out((t - t0) / 0.18)
        size = 360
        base = 560 + i * 330
        g = word_ext(ch, F_BLACK, size, 250, base)[0]
        h = K.cap_height(F_BLACK, size)
        top, bottom = base - h - 6, base + 6
        g['y'] += (1 - p) * (h + 10)                  # slides up out of an invisible slot
        g['op'] = 0.80
        tmp = np.zeros((H, W), np.float32)
        K.draw(tmp, g)
        tmp[:max(0, int(top))] = 0
        tmp[int(bottom):] = 0
        np.maximum(front, tmp, out=front)
    return back, front


def sc_split(t, ctx):
    """7.27-8.74  LOVE turned 90 degrees as a tall column along the free left edge, behind Bobby."""
    back, front = blank()
    tr = ctx['track'] * 0.4
    env = K.beat_env(t, [7.89, 8.50])
    k = K.ease_out((t - 7.27) / 0.10)
    drift = 60 * (t - 7.27) / 1.47
    size = 330 * (1 + 0.02 * env)
    for g in word_ext('LOVE', F_BLACK, size, 960 - drift, 0, tracking=26):
        g['y'] += 0 + K.cap_height(F_BLACK, size) / 2 + 250 + tr[1]
        g['op'] = (0.66 + 0.16 * env) * k
        K.draw(back, g)
    back = K.perspective(back, rz=-90, cx=960, cy=250)
    M = np.float32([[1, 0, -960 + 150 + tr[0]], [0, 1, 960 - 250]])
    back = cv2.warpAffine(back, M, (W, H))
    return back, front


def sc_zoomthrough(t, ctx):
    """8.74-9.80  LOVE in front of Buck, then the camera flies through the O into black."""
    back, front = blank()
    k = K.ease_out((t - 8.74) / 0.10)
    letters = word_ext('LOVE', F_BLACK, 320, W / 2, 1080)
    o = letters[1]
    z = math.exp(math.log(26) * K.ease_in((t - 9.40) / 0.40))
    for g in letters:
        g['x'] = o['x'] + (g['x'] - o['x']) * z
        g['y'] = o['y'] + (g['y'] - o['y']) * z
        g['size'] *= z
        g['op'] = 0.62 * k
        K.draw(front, g)
    return back, front


def sc_me(t, ctx):
    """10.20-11.25  the drop: giant stretched ME on the free left side, E disappears behind Bobby."""
    back, front = blank()
    age = t - 10.20
    k = K.ease_out(age / 0.10)
    sc = 1.8 - 0.8 * k
    env = K.beat_env(t, [10.29, 10.89])
    letters = word_ext('ME', F_BLACK, 620, 360, 0, tracking=-10)
    cap = K.cap_height(F_BLACK, 620)
    sy = 2.3
    for g in letters:
        g['sy'] = sy
        g['y'] = 960 + (g['y'] + cap / 2) * sy           # stretched around the frame centre
        g['x'] = 360 + (g['x'] - 360) * sc
        g['y'] = 960 + (g['y'] - 960) * sc
        g['size'] *= sc * (1 + 0.025 * env)
        g['op'] = min(0.95, 0.80 * k + 0.12 * env)
        K.draw(back, g)
    return back, front


def sc_scatter(t, ctx):
    """11.25-13.20  single giant letters spread over the screen, one per beat."""
    back, front = blank()
    items = [('L', 11.25, 270, 560), ('O', 11.85, 800, 1480), ('V', 12.54, 300, 1430), ('E', 12.89, 790, 520)]
    for ch, t0, x, y in items:
        age = t - t0
        if age < 0 or age > 0.62:
            continue
        k = K.ease_out(age / 0.08)
        g = word_ext(ch, F_BLACK, 900 * (1.25 - 0.25 * k), x, 0)[0]
        g['y'] = y
        g['op'] = 0.42 * k * (1 - K.smooth((age - 0.40) / 0.22))
        K.draw(front, g)
    return back, front


def sc_portrait(t, ctx):
    """25.20-28.40  Bobby's portrait in front, giant LOVE / ME behind him, letters rise up."""
    back, front = blank()
    rows = [('LOVE', 420, 760), ('ME', 640, 1290)]
    j = 0
    drift = 1 + 0.035 * max(0.0, t - 25.20) / 3.2
    for text, size, base in rows:
        for g in word_ext(text, F_BLACK, size * drift, W / 2, base, tracking=6):
            t0 = 25.20 + 0.07 * j
            j += 1
            p = K.ease_out((t - t0) / 0.40)
            if t < t0:
                continue
            g['y'] += (1 - p) * 320
            g['op'] = 0.66 * p
            K.draw(back, g)
    return back, front


SCENES = [
    dict(t=[0.23, 1.40], fn=sc_intro, mb=lambda t: any(0 <= t - h < 0.12 for h in [0.23, 0.60, 0.98, 1.20]) or 1.20 <= t < 1.40),
    dict(t=[1.40, 3.27], fn=sc_love3d, mb=lambda t: t < 1.48, shine=[2.53], occ='head'),
    dict(t=[3.27, 3.95], fn=sc_behind_head, occ='head'),
    dict(t=[4.30, 5.55], fn=sc_spread, mb=lambda t: 4.92 <= t < 5.16),
    dict(t=[5.55, 6.90], fn=sc_stack, mb=lambda t: True, shine=[6.55]),
    dict(t=[7.27, 8.74], fn=sc_split, shine=[8.10]),
    dict(t=[8.74, 9.80], fn=sc_zoomthrough, mb=lambda t: t >= 9.40),
    dict(t=[10.20, 11.25], fn=sc_me, mb=lambda t: t < 10.32, shine=[10.55], occ='head'),
    dict(t=[11.25, 13.20], fn=sc_scatter, mb=lambda t: True),
    dict(t=[25.20, 28.40], fn=sc_portrait, mb=lambda t: t < 26.0, shine=[26.5]),
]

SUBS = [  # (words with highlight flag, start times, end) - no dialogue: see notes
    ([('THE', 22.22, False), ('LAST', 22.80, False), ('ALARM', 23.36, True)], 24.80),
    ([('CAPTAIN', 26.10, False), ('BOBBY', 26.35, False), ('NASH', 26.60, True)], 28.40),
]


def draw_subs(x, t):
    for words, end in SUBS:
        if not (words[0][1] <= t < end):
            continue
        size, base, gap = 66, 1500, 22
        f = K.G.font(F_SUB)
        widths = [f.getlength(w) * size / K.REF for w, _, _ in words]
        total = sum(widths) + gap * (len(words) - 1)
        xx = W / 2 - total / 2
        out = 1 - K.smooth((t - (end - 0.22)) / 0.22)
        for (w, t0, hl), wd in zip(words, widths):
            if t >= t0:
                k = K.ease_out((t - t0) / 0.07)
                a = np.zeros((H, W), np.float32)
                for g in K.layout(w, F_SUB, size * (1.18 - 0.18 * k), xx + wd / 2, base):
                    g['op'] = k * out
                    K.draw(a, g)
                sh = cv2.GaussianBlur(np.roll(a, 4, axis=0), (0, 0), 5) * 0.85
                x[:] = x * (1 - sh[..., None])
                col = np.array([0x3A, 0x1E, 0xC4], np.float32) / 255 if hl else np.ones(3, np.float32)
                x[:] = x * (1 - a[..., None]) + col * a[..., None]
            xx += wd + gap


# ---------------------------------------------------------------- masks
class Masker2(R.Masker):
    """person mask + head mask (face skin + hair) from the multi-class model"""

    def both(self, cid, x):
        sm = np.clip(cv2.resize(np.clip(x, 0, 1), (270, 480), interpolation=cv2.INTER_AREA), 0, 1) ** 0.5
        rgb = np.ascontiguousarray((sm[..., ::-1] * 255).astype(np.uint8))
        im = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        a = np.squeeze(self.single.segment(im).confidence_masks[0].numpy_view()).astype(np.float32)
        cm = self.multi.segment(im).confidence_masks
        b = 1 - np.squeeze(cm[0].numpy_view()).astype(np.float32)
        hd = np.maximum(np.squeeze(cm[1].numpy_view()), np.squeeze(cm[3].numpy_view())).astype(np.float32)
        res = []
        for k, m in (('p', np.maximum(a, b)), ('h', hd)):
            m = cv2.resize(m, (270, 480))
            m = np.clip((m - 0.30) / 0.35, 0, 1)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
            prev = self.state.get((cid, k))
            if prev is not None:
                m = 0.55 * m + 0.45 * prev
            self.state[(cid, k)] = m
            m = cv2.GaussianBlur(m, (0, 0), 1.6)
            res.append(cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR))
        return res


# ---------------------------------------------------------------- frame assembly
class V2(R.Renderer):
    def __init__(self, source, cache):
        R.CLIPS[:] = SHOTS
        R.edl['blacks'] = BLACKS
        super().__init__(source, cache)
        self.trackers = {}
        self.mask_state = {}

    def warp(self, c, t, zmul=1.0, extra=(0.0, 0.0)):
        ze = c.get('zoom_end')
        if ze and t >= ze[0]:
            zmul *= 1 + (ze[1] - 1) * K.ease_in((t - ze[0]) / (c['out'][1] - ze[0]))
        return super().warp(c, t, zmul, extra)

    def frame_at(self, t):
        i = int(round(t * FPS))
        for b0, b1 in BLACKS:
            if b0 <= t < b1:
                return self.finish(np.zeros((H, W, 3), np.float32), t, i)
        parts = []
        for j, c in enumerate(SHOTS):
            if c['t0'] <= t < c['t1']:
                kind, d = R.trans(c)
                wgt = K.smooth((t - c['t0']) / d) if kind == 'dissolve' and t < c['out'][0] + d / 2 else 1.0
                if j + 1 < len(SHOTS):
                    k2, d2 = R.trans(SHOTS[j + 1])
                    if k2 == 'dissolve' and t >= SHOTS[j + 1]['t0']:
                        wgt = 1 - K.smooth((t - SHOTS[j + 1]['t0']) / d2)
                parts.append((c, wgt))
        if not parts:
            return self.finish(np.zeros((H, W, 3), np.float32), t, i)
        main = max(parts, key=lambda p: p[1])[0]
        x = np.zeros((H, W, 3), np.float32)
        tw = sum(p[1] for p in parts)
        for c, wgt in parts:
            x += self.shot(c, t) * (wgt / tw)

        scene = next((s for s in SCENES if s['t'][0] <= t < s['t'][1]), None)
        mask = None
        if scene is not None or main.get('dof'):
            if self.masker is None:
                self.masker = Masker2()
            mask, head = self.masker.both(main['id'], x)
        if main.get('dof') and mask is not None:       # cinematic background blur, person stays sharp
            m = cv2.GaussianBlur(cv2.dilate(mask, np.ones((15, 15), np.uint8)), (0, 0), 6)[..., None]
            x = x * m + cv2.GaussianBlur(x, (0, 0), 7) * (1 - m)

        # transitions
        tt = t - main['out'][0]
        tr = main.get('trans_in')
        if tr in ('flash', 'flash_zoom') and tt >= 0:
            x = x + (1 - x) * 0.55 * math.exp(-tt / 0.07)
        if tr == 'dark':
            x *= 1 - 0.9 * max(0.0, 1 - abs(tt) / 0.12)
        if main.get('chroma') and tt >= 0:
            sh = int(round(9 * math.exp(-tt / 0.22)))
            if sh > 0:
                x[..., 2] = np.roll(x[..., 2], sh, axis=1)
                x[..., 0] = np.roll(x[..., 0], -sh, axis=1)

        if scene is not None:
            trk = self.trackers.setdefault(main['id'], K.Tracker())
            ctx = dict(track=trk.update(x, mask))
            fn = lambda tt_: scene['fn'](tt_, ctx)
            mb = scene.get('mb')
            back, front = K.motion_blurred(fn, t, 5) if (mb and mb(t)) else fn(t)
            tint = x.reshape(-1, 3).mean(axis=0) + 0.05
            shine = None
            for s0 in scene.get('shine', []):
                shine = K.sweep(t, s0)
                if shine is not None:
                    break
            occ = head if scene.get('occ') == 'head' else mask
            K.composite(x, back, front, occ, tint, shine=shine)
        draw_subs(x, t)
        return self.finish(x, t, i)

    def finish(self, x, t, i):
        f0, f1 = 26.9, 28.4
        if t > f0:
            x *= 1 - K.smooth((t - f0) / (f1 - f0))
        if t < 0.23:
            x[:] = 0
        L = np.clip(x.mean(axis=2, keepdims=True), 0, 1)
        x += R.GRAIN[i % 8][..., None] * (0.022 + 0.03 * L * (1 - L))
        return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def preview_times():
    ts = []
    for a, b in SEGMENTS:
        n = int(round((b - a) * FPS))
        ts += [a + k / FPS for k in range(n)]
        if (a, b) != SEGMENTS[-1]:
            ts += [None] * int(round(GAP * FPS))
    return ts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', required=True)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--out')
    ap.add_argument('--stills')
    ap.add_argument('--stilldir', default='.')
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    r = V2(a.source, a.cache)
    if a.stills:
        os.makedirs(a.stilldir, exist_ok=True)
        for s in a.stills.split(','):
            cv2.imwrite(os.path.join(a.stilldir, f'v2_{float(s):06.2f}.png'), r.frame_at(float(s)))
        return
    enc = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
         '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-level', '5.1',
         '-b:v', '25M', '-maxrate', '30M', '-bufsize', '50M', '-pix_fmt', 'yuv420p',
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
         '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', a.out],
        stdin=subprocess.PIPE)
    ts = preview_times()
    black = np.zeros((H, W, 3), np.uint8)
    for k, t in enumerate(ts):
        enc.stdin.write((black if t is None else r.frame_at(t)).tobytes())
        if k % 120 == 0:
            print(f'frame {k}/{len(ts)}', file=sys.stderr, flush=True)
    enc.stdin.close()
    enc.wait()


if __name__ == '__main__':
    main()
