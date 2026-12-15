#!/usr/bin/env python3
"""v4 renderer: three 9:16 (1080x1920) preview variants of the LOVE ME edit.

  A  VOLLBILD   full-bleed vertical picture, typography built into the space around Bobby
  B  KINOBAND   the whole 16:9 picture as a band inside 9:16, type behind / around the band,
                the band opens to full screen on the drop
  C  SPLIT      split screens where they carry meaning (Bobby and Buck on both sides of the
                glass, the last moments, the funeral rites), full screen in between

All variants share one cut list (synced to the soundtrack, cut so that Bobby's real lines
fall on the shots where he says them) and the same German subtitles. The subtitles are a
translation of the English original lines in File 1 (no German track exists in the material).

Usage:
  render_v4.py --variant A --source FILE1 --cache DIR --out video.mp4 [--stills t1,t2 --stilldir DIR]
"""
import argparse, hashlib, math, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['LOVEME_FORMAT'] = 'portrait'
import render as R
import kinetic as K
from render_v2 import Masker2

W, H, FPS = 1080, 1920, 60
ACT_X, ACT_W, ACT_H = 116, 1050, 592
MARGIN = 0.35
F_BLACK = 'Montserrat-Black.ttf'
F_SUB = 'Montserrat-Bold.ttf'
RED = np.array([0x3A, 0x1E, 0xC4], np.float32) / 255

SEGMENTS = [(0.0, 13.20), (22.22, 28.40)]
GAP = 0.30
BLACKS = [(0.0, 0.23), (3.88, 4.30), (9.80, 10.20)]

# ---------------------------------------------------------------- shots (song time -> File 1 time)
# id: out = edit time range, src = File-1 time at out[0], sp = speed, look = (preset, overrides)
SHOTS = {
    's1':  dict(out=[0.23, 1.40], src=4.37, sp=0.80, look=('base', dict(gain=(1.06, 0.99, 0.93), con=0.32)), ev=0.25),
    's2a': dict(out=[1.40, 3.30], src=28.03, sp=1.0, look=('base', dict(gain=(1.03, 0.99, 0.97), sat=0.85)), ev=0.32),
    's2b': dict(out=[3.30, 3.88], src=29.93, sp=1.0, look=('base', dict(gain=(1.05, 0.985, 0.95))), ev=0.22),
    's3':  dict(out=[4.30, 5.50], src=35.00, sp=1.0, look=('base', dict(gain=(1.05, 0.985, 0.95), sat=0.80)), ev=0.35),
    's4a': dict(out=[5.50, 6.83], src=39.20, sp=1.0, look=('base', dict(gain=(1.06, 0.985, 0.94), sat=0.78)), ev=0.35),
    's4b': dict(out=[6.83, 7.27], src=40.53, sp=1.0, look=('base', dict(gain=(1.04, 0.985, 0.96))), ev=0.35),
    's5':  dict(out=[7.27, 8.74], src=43.45, sp=1.0, look=('cold', dict(sat=0.80)), ev=0.42),
    's6':  dict(out=[8.74, 9.80], src=48.85, sp=1.0, look=('base', dict(gain=(1.0, 0.99, 1.0), con=0.34)), ev=0.20),
    's7':  dict(out=[10.20, 11.25], src=75.55, sp=1.0, look=('cold', dict(con=0.36, gain=(1.08, 0.99, 0.93))), ev=0.25),
    's8':  dict(out=[11.25, 11.85], src=78.75, sp=1.0, look=('base', dict(gain=(1.04, 1.0, 0.95))), ev=0.45),
    's9':  dict(out=[11.85, 12.54], src=84.00, sp=1.0, look=('base', dict(gain=(1.02, 0.99, 0.99), sat=0.76)), ev=0.10),
    's10': dict(out=[12.54, 13.20], src=88.25, sp=1.0, look=('cold', dict()), ev=0.65),
    's12': dict(out=[13.20, 14.35], src=91.25, sp=0.83, look=('cold', dict()), ev=0.25),
    's13': dict(out=[14.35, 15.05], src=95.00, sp=0.86, look=('cold', dict(sat=0.70)), ev=0.05),
    's14': dict(out=[15.05, 15.45], src=98.40, sp=1.0, look=('cold', dict()), ev=0.10),
    's15': dict(out=[15.45, 16.20], src=99.60, sp=1.0, look=('cold', dict(gain=(1.04, 0.99, 0.96))), ev=0.0),
    's16': dict(out=[16.20, 17.74], src=104.00, sp=1.0, look=('cold', dict(sat=0.72)), ev=0.55),
    's17': dict(out=[17.74, 19.25], src=109.30, sp=1.0, look=('funeral', dict(gain=(1.05, 0.99, 0.95))), ev=0.25),
    's18': dict(out=[19.25, 20.43], src=114.40, sp=1.0, look=('funeral', dict(gain=(1.05, 0.99, 0.95))), ev=0.25),
    's19': dict(out=[20.43, 21.64], src=116.50, sp=1.0, look=('funeral', dict(gain=(1.05, 0.99, 0.95))), ev=0.25),
    's20': dict(out=[21.64, 22.22], src=124.30, sp=1.0, look=('funeral', dict(sat=0.68)), ev=0.70),
    's21': dict(out=[22.22, 22.80], src=133.85, sp=1.0, look=('funeral', dict(sat=0.66)), ev=0.0),
    's22': dict(out=[22.80, 23.36], src=145.50, sp=1.0, look=('funeral', dict(gain=(1.06, 0.985, 0.94))), ev=0.08),
    's23': dict(out=[23.36, 23.92], src=154.00, sp=1.0, look=('funeral', dict(con=0.34)), ev=0.0),
    's24': dict(out=[24.47, 24.95], src=156.45, sp=0.80, look=('funeral', dict(sat=0.72)), ev=0.05),
    's25': dict(out=[24.95, 28.40], src=120.42, sp=0.60, look=('final', dict(sat=0.70)), ev=0.15),
    'f3':  dict(out=[0.00, 1.40], src=4.218, sp=0.79, look=('base', dict(gain=(1.06, 0.99, 0.93), con=0.32)), ev=0.30),
    'f2':  dict(out=[15.05, 16.20], src=98.35, sp=0.62, look=('cold', dict(sat=0.80, gain=(1.03, 0.99, 0.97))), ev=0.30),
    'f1':  dict(out=[23.36, 24.47], src=154.40, sp=0.55, look=('funeral', dict(sat=0.78, con=0.30)), ev=0.10),
    # longer takes for the split screens of variant C (same moments, held under the next shots)
    'cB':  dict(out=[1.40, 3.88], src=28.00, sp=0.78, look=('base', dict(gain=(1.03, 0.99, 0.97), sat=0.85)), ev=0.32),
    'cK':  dict(out=[1.40, 3.88], src=30.60, sp=0.90, look=('base', dict(gain=(1.05, 0.985, 0.95))), ev=0.22),
    'c8':  dict(out=[11.25, 13.20], src=78.72, sp=0.42, look=('base', dict(gain=(1.04, 1.0, 0.95))), ev=0.45),
    'c9':  dict(out=[11.85, 13.20], src=84.00, sp=1.0, look=('base', dict(gain=(1.02, 0.99, 0.99), sat=0.76)), ev=0.10),
    'c21': dict(out=[22.22, 23.92], src=133.70, sp=1.0, look=('funeral', dict(sat=0.66)), ev=0.0),
    'c22': dict(out=[22.80, 23.92], src=145.45, sp=1.0, look=('funeral', dict(gain=(1.06, 0.985, 0.94))), ev=0.08),
}
for sid, s in SHOTS.items():
    base, ov = s['look']
    s['preset'] = 'v4_' + sid
    R.PRESETS[s['preset']] = dict(R.PRESETS[base], **ov)

# German subtitles: translation of the original English lines (word times from File 1, see SCHNITTLISTE)
SUBS = [
    # (words, (start, end), highlighted word)   original line / File-1 time
    ('Dir wird es gut gehen, Buck.', (2.13, 3.49), 'Buck.'),        # "You're gonna be okay, Buck." 28.76-30.12
    ('Sie werden dich brauchen.', (4.40, 5.50), 'brauchen.'),       # "They're gonna need you." 35.10-36.20
    ('Ich hab dich lieb, Junge.', (5.74, 6.80), 'lieb,'),           # "I love you, kid." 39.44-40.44
    ('Captain Nash war mehr als ein Feuerwehrmann.', (25.40, 27.60), 'mehr'),  # 119.82-122.30 (funeral speech)
]


# ---------------------------------------------------------------- decoding / sampling
class Source:
    def __init__(self, source, cache):
        self.source, self.cache, self.mm = source, cache, {}
        os.makedirs(cache, exist_ok=True)

    def frames(self, sid):
        if sid in self.mm:
            return self.mm[sid]
        s = SHOTS[sid]
        key = hashlib.md5(repr((s['src'], s['sp'], s['out'], MARGIN)).encode()).hexdigest()[:10]
        path = os.path.join(self.cache, f'{sid}_{key}.npy')
        if not os.path.exists(path):
            sp = s['sp']
            s0 = max(0.0, s['src'] - MARGIN * sp)
            n = int(math.ceil((s['out'][1] - s['out'][0] + 2 * MARGIN) * FPS)) + 2
            dur = n / FPS * sp + 0.25
            vf = (f'crop={ACT_W}:{ACT_H}:{ACT_X}:0,'
                  f'minterpolate=fps={FPS / sp:.4f}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1')
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{s0:.4f}', '-i', self.source, '-t', f'{dur:.4f}',
                                  '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                                 capture_output=True, check=True).stdout
            fr = np.frombuffer(raw, np.uint8).reshape(-1, ACT_H, ACT_W, 3)
            if len(fr) < n:
                fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
            np.save(path, fr[:n])
            print(f'  decoded {sid}: {n} frames from {s0:.2f}s x{sp}', file=sys.stderr)
        self.mm[sid] = np.load(path, mmap_mode='r')
        return self.mm[sid]

    def raw(self, sid, t):
        fr = self.frames(sid)
        k = int(round((t - (SHOTS[sid]['out'][0] - MARGIN)) * FPS))
        return np.asarray(fr[min(max(k, 0), len(fr) - 1)])


def grade_any(img, preset, ev):
    p = R.PRESETS[preset]
    x = R.lut_for(preset, ev)[img]
    h, w = x.shape[:2]
    L = x[..., 0] * 0.0722 + x[..., 1] * 0.7152 + x[..., 2] * 0.2126
    x = L[..., None] + (x - L[..., None]) * p['sat']
    x *= np.array(p['gain'], np.float32)
    hl = np.clip(L - 0.55, 0, 1)
    sm = cv2.GaussianBlur(cv2.resize(hl, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA), (0, 0), 10)
    x += 0.55 * cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)[..., None] * np.array([0.85, 0.95, 1.0], np.float32)
    b = cv2.GaussianBlur(x, (0, 0), 1.3)
    x += 0.35 * (x - b)
    return x


def lerp_z(z, u, ease=None):
    if not isinstance(z, (list, tuple)):
        return z
    e = 1 - (1 - u) ** 3 if ease == 'out' else u
    return z[0] + (z[1] - z[0]) * e


def sample(src, view, t, w, h, zmul=1.0, dx=0.0, dy=0.0, zblur=0.0, grade=True):
    """Render a window of a shot into a w x h picture. view: dict(sid, cx, cy, z, ease, pulse, shake, zoom_end)."""
    s = SHOTS[view['sid']]
    u = min(max((t - s['out'][0]) / (s['out'][1] - s['out'][0]), 0), 1)
    z = lerp_z(view.get('z', 1.0), u, view.get('ease')) * zmul
    ze = view.get('zoom_end')
    if ze and t >= ze[0]:
        z *= 1 + (ze[1] - 1) * K.ease_in((t - ze[0]) / max(1e-3, view['t1'] - ze[0]))
    if view.get('pulse') is not None and t >= view['pulse']:
        z *= 1 + 0.07 * math.exp(-(t - view['pulse']) / 0.10)
    if view.get('shake') and t >= view['t0']:
        tt = t - view['t0']
        amp = view['shake'] * math.exp(-tt / 0.28)
        dx += amp * (math.sin(tt * 71) * 0.6 + math.sin(tt * 37 + 1.3) * 0.4)
        dy += amp * (math.sin(tt * 53 + 0.7) * 0.6 + math.sin(tt * 29 + 2.1) * 0.4)
    cx, cy = view.get('cx', 0.5), view.get('cy', 0.5)
    if isinstance(cy, (list, tuple)):
        cy = cy[0] + (cy[1] - cy[0]) * K.smooth(u)
    if isinstance(cx, (list, tuple)):
        cx = cx[0] + (cx[1] - cx[0]) * K.smooth(u)
    aspect = w / h
    if aspect > ACT_W / ACT_H:
        ws = ACT_W / z
        hs = ws / aspect
    else:
        hs = ACT_H / z
        ws = hs * aspect
    cxp = min(max(cx * ACT_W, ws / 2), ACT_W - ws / 2) if ws < ACT_W else ACT_W / 2
    cyp = min(max(cy * ACT_H, hs / 2), ACT_H - hs / 2) if hs < ACT_H else ACT_H / 2
    img = src.raw(view['sid'], t)

    def warp(zm):
        sc = w / (ws / zm)
        M = np.float32([[sc, 0, -(cxp - ws / zm / 2) * sc + dx], [0, sc, -(cyp - hs / zm / 2) * sc + dy]])
        return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)

    if zblur > 0.02:
        acc = np.zeros((h, w, 3), np.float32)
        for j in range(6):
            acc += warp(1 + j * 0.022 * zblur)
        out = (acc / 6).astype(np.uint8)
    else:
        out = warp(1.0)
    if not grade:
        return out
    return grade_any(out, s['preset'], s['ev'])


# ---------------------------------------------------------------- typography helpers
def blank():
    return np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)


def word(text, size, cx, base, tracking=0.0, font=F_BLACK):
    return K.layout(text, font, size, cx, base, tracking)


def hit(t, t0, d=0.09):
    return K.ease_out((t - t0) / d) if t >= t0 else 0.0


def slam(g, k, amount=0.35):
    g['size'] *= 1 + amount * (1 - k)


def centre_v(glyphs, cy):
    """vertically centre glyphs (laid out with baseline 0) on cy using cap height"""
    for g in glyphs:
        g['y'] += cy + K.cap_height(F_BLACK, g['size']) / 2
    return glyphs


# ---------------------------------------------------------------- subtitles
def draw_subs(x, t, base=1530, size=54):
    for text, (t0, t1), hl in SUBS:
        if not (t0 <= t < t1):
            continue
        words = text.split(' ')
        f = K.G.font(F_SUB)
        gap = size * 0.30
        widths = [f.getlength(w) * size / K.REF * (1.22 if w == hl else 1.0) for w in words]
        lines = [list(range(len(words)))]
        if sum(widths) + gap * (len(words) - 1) > W * 0.84:   # two lines for long sentences
            acc, cut = 0, 0
            half = (sum(widths) + gap * (len(words) - 1)) / 2
            for j, wd in enumerate(widths):
                acc += wd + gap
                if acc >= half:
                    cut = j + 1
                    break
            lines = [list(range(cut)), list(range(cut, len(words)))]
        out = 1 - K.smooth((t - (t1 - 0.20)) / 0.20)
        step = min(0.11, (t1 - t0) * 0.5 / len(words))
        for li, idx in enumerate(lines):
            total = sum(widths[j] for j in idx) + gap * (len(idx) - 1)
            xx = W / 2 - total / 2
            yb = base + (li - (len(lines) - 1)) * size * 1.25
            for j in idx:
                w_ = words[j]
                k = K.ease_out((t - (t0 + j * step)) / 0.10) if t >= t0 + j * step else 0.0
                if k > 0:
                    is_hl = w_ == hl
                    sz = size * (1.22 if is_hl else 1.0) * (1.10 - 0.10 * k)
                    a = np.zeros((H, W), np.float32)
                    for g in K.layout(w_, F_SUB, sz, xx + widths[j] / 2, yb):
                        g['op'] = k * out
                        K.draw(a, g)
                    sh = cv2.GaussianBlur(np.roll(a, 3, axis=0), (0, 0), 4) * 0.80
                    x[:] = x * (1 - sh[..., None])
                    col = RED if is_hl else np.ones(3, np.float32)
                    x[:] = x * (1 - a[..., None]) + col * a[..., None]
                xx += widths[j] + gap


def draw_title(x, t, text, t0, t1, cy, size=44, tracking=26):
    """small spaced title (episode title) - fades in, letter-spacing opens slowly"""
    if not (t0 <= t < t1):
        return
    k = K.smooth((t - t0) / 0.30) * (1 - K.smooth((t - (t1 - 0.25)) / 0.25))
    a = np.zeros((H, W), np.float32)
    tr = tracking + 14 * (t - t0)
    for g in K.layout(text, 'Montserrat-SemiBold.ttf', size, W / 2, cy, tr):
        g['op'] = 0.88 * k
        K.draw(a, g)
    x[:] = x * (1 - a[..., None]) + np.float32(0.92) * a[..., None]


# ================================================================ VARIANT A: full-bleed vertical
def A_intro(t, ctx):
    """full-body shot: one giant letter per intro hit behind the firefighter, then LOVE snaps together"""
    back, front = blank()
    hits = [0.23, 0.60, 0.98]
    if t < 1.20:
        n = sum(1 for h in hits if t >= h)
        if n:
            ch = 'LOV'[n - 1]
            k = hit(t, hits[n - 1], 0.10)
            g = centre_v(word(ch, 1250 * (1.25 - 0.25 * k), 700, 0), 900)[0]
            g['op'] = 0.70 * k
            K.draw(back, g)
            if n > 1:                                   # the previous letter flies off, blurred by motion
                gp = centre_v(word('LOV'[n - 2], 1250, 700 - 1100 * K.ease_in((t - hits[n - 1]) / 0.12), 0), 900)[0]
                gp['op'] = 0.5 * (1 - K.smooth((t - hits[n - 1]) / 0.12))
                K.draw(back, gp)
    else:
        k = hit(t, 1.20, 0.10)
        for i, g in enumerate(centre_v(word('LOVE', 330 * (1.3 - 0.3 * k), W / 2, 0, tracking=10), 1160)):
            g['op'] = 0.80 * k
            K.draw(back, g)
    return back, front


def A_collar(t, ctx):
    """3D LOVE lying behind Bobby's head on his collar (like the text on Doom's chest)"""
    back, front = blank()
    tr = ctx['track'] * 0.55
    u = (t - 1.40) / 1.90
    env = K.beat_env(t, [1.95, 2.53, 3.11])
    size = 380 * (1 + 0.08 * math.exp(-(t - 1.40) / 0.06)) * (1 + 0.02 * env)
    for g in word('LOVE', size, W / 2 + tr[0], 1450 + tr[1], tracking=8 + 30 * u):
        g['op'] = min(0.92, 0.62 + 0.16 * env)
        K.draw(back, g)
    return K.perspective(back, ry=-24, rx=14, rz=-4, cx=W / 2, cy=1320), front


def A_helmet(t, ctx):
    """Buck's mask: small LOVE tucked behind the top of the helmet"""
    back, front = blank()
    tr = ctx['track'] * 0.8
    k = hit(t, 3.30, 0.08)
    for g in word('LOVE', 230 * (1.2 - 0.2 * k), W / 2 + tr[0], 470 + tr[1]):
        g['op'] = 0.80 * k
        K.draw(back, g)
    return back, front


def A_column_right(t, ctx):
    """extreme close-up of Bobby's eyes: tiny L-O-V-E column at the right edge, one letter per beat"""
    back, front = blank()
    for i, t0 in enumerate([4.32, 4.62, 4.92, 5.21]):
        k = hit(t, t0, 0.10)
        if k <= 0:
            continue
        g = word('LOVE'[i], 120, 965, 420 + i * 150)[0]
        g['y'] += (1 - k) * 40
        g['op'] = 0.85 * k
        K.draw(front, g)
    return back, front


def A_stack(t, ctx):
    """'I love you, kid': on the word 'love' a full-height stacked LOVE rises behind Bobby"""
    back, front = blank()
    tr = ctx['track'] * 0.35
    for i, t0 in enumerate([6.08, 6.16, 6.24, 6.32]):
        k = hit(t, t0, 0.16)
        if k <= 0:
            continue
        g = word('LOVE'[i], 600, W / 2 - 60 + tr[0], 520 + i * 450 + tr[1])[0]
        g['y'] += (1 - k) * 260
        g['op'] = 0.74 * k
        K.draw(back, g)
    return back, front


def A_collapse(t, ctx):
    """the stacked letters fall together into one small word that rises out of frame"""
    back, front = blank()
    u = K.ease_in((t - 6.83) / 0.44)
    for i, g in enumerate(word('LOVE', 600 - 420 * u, W / 2, 0, tracking=10)):
        y_stack = 520 + i * 450
        y_word = 960 - 900 * u
        g['x'] = (W / 2 - 60) * (1 - min(1, u * 3)) + g['x'] * min(1, u * 3)
        g['y'] = y_stack * (1 - min(1, u * 2)) + y_word * min(1, u * 2) - K.cap_height(F_BLACK, g['size']) / 2
        g['op'] = 0.74 * (1 - K.smooth((u - 0.6) / 0.4))
        K.draw(back, g)
    return back, front


def A_side(t, ctx):
    """LOVE turned 90 degrees, a tall column along the free left side, drifting (parallax)"""
    back, front = blank()
    tr = ctx['track'] * 0.4
    env = K.beat_env(t, [7.89, 8.50])
    k = hit(t, 7.27, 0.10)
    drift = 90 * (t - 7.27) / 1.47
    size = 360 * (1 + 0.02 * env)
    for g in word('LOVE', size, 960 - drift, 0, tracking=26):
        g['y'] += K.cap_height(F_BLACK, size) / 2 + 250 + tr[1]
        g['op'] = (0.66 + 0.16 * env) * k
        K.draw(back, g)
    back = K.perspective(back, rz=-90, cx=960, cy=250)
    return cv2.warpAffine(back, np.float32([[1, 0, -960 + 170 + tr[0]], [0, 1, 960 - 250]]), (W, H)), front


def zoom_through(t, ctx, t_in=8.74, t_go=9.40, t_end=9.80, cy=1040, size=330):
    """LOVE in front of Buck's eyes, then the camera flies through the O into black"""
    back, front = blank()
    k = hit(t, t_in, 0.10)
    letters = word('LOVE', size, W / 2, cy)
    o = letters[1]
    z = math.exp(math.log(26) * K.ease_in((t - t_go) / (t_end - t_go)))
    for g in letters:
        g['x'] = o['x'] + (g['x'] - o['x']) * z
        g['y'] = o['y'] + (g['y'] - o['y']) * z
        g['size'] *= z
        g['op'] = 0.66 * k
        K.draw(front, g)
    return back, front


def ME_drop(t, ctx, cx=300, size=430, sy=3.0):
    """the drop: giant stretched ME, the E disappears behind Bobby's head"""
    back, front = blank()
    k = hit(t, 10.20, 0.10)
    sc = 1.8 - 0.8 * k
    env = K.beat_env(t, [10.29, 10.89])
    cap = K.cap_height(F_BLACK, size)
    for g in word('ME', size, cx, 0, tracking=-10):
        g['sy'] = sy
        g['y'] = H / 2 + (g['y'] + cap / 2) * sy
        g['x'] = cx + (g['x'] - cx) * sc
        g['y'] = H / 2 + (g['y'] - H / 2) * sc
        g['size'] *= sc * (1 + 0.025 * env)
        g['op'] = min(0.95, 0.80 * k + 0.12 * env)
        K.draw(back, g)
    return back, front


def A_scatter(t, ctx):
    """one giant letter per beat, alternating sides, in front"""
    back, front = blank()
    items = [('L', 11.25, 270, 560), ('O', 11.85, 800, 1400), ('V', 12.54, 300, 1360), ('E', 12.89, 790, 560)]
    for ch, t0, x_, y_ in items:
        age = t - t0
        if age < 0 or age > 0.62:
            continue
        k = K.ease_out(age / 0.08)
        g = word(ch, 900 * (1.25 - 0.25 * k), x_, 0)[0]
        g['y'] = y_
        g['op'] = 0.42 * k * (1 - K.smooth((age - 0.40) / 0.22))
        K.draw(front, g)
    return back, front


def A_salute(t, ctx):
    """salute: LOVE behind the rows of firefighters, wide letter-spacing that slowly closes"""
    back, front = blank()
    k = K.smooth((t - 22.80) / 0.20)
    for g in word('LOVE', 300, W / 2, 900, tracking=120 - 60 * (t - 22.80)):
        g['op'] = 0.55 * k
        K.draw(back, g)
    return back, front


def A_helmet_me(t, ctx):
    """the helmet is placed: a tall ME behind it on the right"""
    back, front = blank()
    k = K.smooth((t - 23.36) / 0.15)
    for g in word('ME', 520, 760, 1100):
        g['sy'] = 1.5
        g['op'] = 0.50 * k
        K.draw(back, g)
    return back, front


def A_athena(t, ctx):
    """Athena: small, quiet LOVE beside her head, drifting slowly upward"""
    back, front = blank()
    k = K.smooth((t - 23.92) / 0.35)
    for g in word('LOVE', 170, 330, 600 - 40 * (t - 23.92), tracking=18):
        g['op'] = 0.55 * k
        K.draw(back, g)
    return back, front


def portrait_rows(t, ctx, rows=(('LOVE', 420, 760), ('ME', 640, 1290)), cx=W / 2, op=0.66):
    """Bobby's portrait in front, giant LOVE / ME behind him, the letters rise up one by one"""
    back, front = blank()
    j = 0
    drift = 1 + 0.035 * max(0.0, t - 25.20) / 3.2
    for text, size, base in rows:
        for g in word(text, size * drift, cx, base, tracking=6):
            t0 = 25.20 + 0.07 * j
            j += 1
            if t < t0:
                continue
            p = K.ease_out((t - t0) / 0.40)
            g['y'] += (1 - p) * 320
            g['op'] = op * p
            K.draw(back, g)
    return back, front


def V(sid, **kw):
    return dict(sid=sid, **kw)


SEQ_A = [
    dict(t=[0.23, 1.40], kind='full', v=V('s1', cx=0.52, cy=0.50, z=[1.00, 1.07]), trans='flash',
         typo=A_intro, mb=lambda t: True, occ='person'),
    dict(t=[1.40, 3.30], kind='full', v=V('s2a', cx=0.67, cy=0.45, z=[1.00, 1.05]), dof=True,
         typo=A_collar, occ='head', shine=[2.53]),
    dict(t=[3.30, 3.88], kind='full', v=V('s2b', cx=0.45, cy=0.50, z=[1.05, 1.10]), typo=A_helmet, occ='head'),
    dict(t=[4.30, 5.50], kind='full', v=V('s3', cx=0.72, cy=0.40, z=[1.90, 2.05]), typo=A_column_right),
    dict(t=[5.50, 6.83], kind='full', v=V('s4a', cx=0.74, cy=0.45, z=[1.05, 1.12]), dof=True,
         typo=A_stack, occ='head', mb=lambda t: 6.08 <= t < 6.50, shine=[6.70]),
    dict(t=[6.83, 7.27], kind='full', v=V('s4b', cx=0.63, cy=0.45, z=[1.10, 1.16]), typo=A_collapse,
         occ='head', mb=lambda t: True),
    dict(t=[7.27, 8.74], kind='full', v=V('s5', cx=0.57, cy=0.50, z=[1.00, 1.06]), dof=True, trans='flash',
         typo=A_side, occ='person', shine=[8.10]),
    dict(t=[8.74, 9.80], kind='full', v=V('s6', cx=0.57, cy=0.45, z=[1.15, 1.25], zoom_end=(9.40, 1.45)),
         typo=zoom_through, mb=lambda t: t >= 9.40),
    dict(t=[10.20, 11.25], kind='full', v=V('s7', cx=0.47, cy=0.45, z=[1.20, 1.0], ease='out', shake=14),
         trans='flash_zoom', chroma=True, typo=ME_drop, occ='head', mb=lambda t: t < 10.32, shine=[10.55]),
    dict(t=[11.25, 11.85], kind='full', v=V('s8', cx=0.48, cy=0.45, z=[1.12, 1.03], ease='out', pulse=11.25),
         typo=A_scatter, mb=lambda t: True),
    dict(t=[11.85, 12.54], kind='full', v=V('s9', cx=0.49, cy=0.45, z=[1.25, 1.12], ease='out', pulse=11.85),
         typo=A_scatter, mb=lambda t: True),
    dict(t=[12.54, 13.20], kind='full', v=V('s10', cx=0.67, cy=0.40, z=[1.12, 1.03], ease='out', pulse=12.54),
         typo=A_scatter, mb=lambda t: True),
    dict(t=[22.22, 22.80], kind='full', v=V('s21', cx=0.52, cy=0.50, z=[1.06, 1.00]), trans='dark',
         title=('THE LAST ALARM', 22.22, 24.80, 300)),
    dict(t=[22.80, 23.36], kind='full', v=V('s22', cx=0.55, cy=0.45, z=[1.10, 1.04]), trans='dissolve:0.12',
         typo=A_salute, occ='head'),
    dict(t=[23.36, 23.92], kind='full', v=V('s23', cx=0.32, cy=0.50, z=[1.10, 1.04]), trans='dissolve:0.12',
         typo=A_helmet_me, occ='person'),
    dict(t=[23.92, 24.95], kind='full', v=V('s24', cx=0.30, cy=0.45, z=[1.25, 1.15]), trans='dissolve:0.12',
         dof=True, typo=A_athena, occ='head'),
    dict(t=[24.95, 28.40], kind='full', v=V('s25', cx=0.82, cy=[0.30, 0.34], z=[1.80, 1.55]), trans='dissolve:0.50',
         typo=portrait_rows, occ='person', shine=[26.5]),
]


# ================================================================ VARIANT B: 16:9 band in 9:16
BAND_H = 608


def band_rect(item, t):
    """(y0, y1) of the picture band; the band can open to full screen"""
    bh = item.get('band_h', BAND_H)
    if callable(bh):
        bh = bh(t)
    cy = item.get('band_cy', H / 2)
    if callable(cy):
        cy = cy(t)
    return int(round(cy - bh / 2)), int(round(cy + bh / 2))


def B_intro(t, ctx):
    """giant letters land above the band on the intro hits and dip into the picture behind the figure"""
    back, front = blank()
    hits = [0.23, 0.60, 0.98, 1.20]
    xs = [180, 430, 680, 915]
    for i, t0 in enumerate(hits):
        k = hit(t, t0, 0.09)
        if k <= 0:
            continue
        g = word('LOVE'[i], 470 * (1.3 - 0.3 * k), xs[i], 800)[0]
        g['op'] = 0.82 * k
        K.draw(back, g)
    return back, front


def B_persp(t, ctx):
    """LOVE in 3D perspective inside the band behind Bobby, a mirrored ghost of it under the band"""
    back, front = blank()
    tr = ctx['track'] * 0.5
    env = K.beat_env(t, [1.95, 2.53, 3.11])
    u = (t - 1.40) / 1.90
    size = 200 * (1 + 0.08 * math.exp(-(t - 1.40) / 0.06)) * (1 + 0.02 * env)
    for g in word('LOVE', size, 650 + tr[0], 1240 + tr[1], tracking=6 + 18 * u):
        g['op'] = min(0.92, 0.66 + 0.16 * env)
        K.draw(back, g)
    back = K.perspective(back, ry=-24, rx=14, rz=-4, cx=650, cy=1180)
    for g in word('LOVE', 300, W / 2, 1800, tracking=40 + 30 * u):
        g['op'] = 0.16 + 0.10 * env
        K.draw(front, g)
    return back, front


def B_wide(t, ctx):
    """Buck's mask: L  O  V  E spread over the full width above the band, small and calm"""
    back, front = blank()
    for i, x_ in enumerate([170, 410, 670, 910]):
        k = hit(t, 3.30 + 0.06 * i, 0.10)
        g = word('LOVE'[i], 150, x_, 560)[0]
        g['y'] += (1 - k) * 30
        g['op'] = 0.80 * k
        K.draw(front, g)
    return back, front


def B_row_top(t, ctx):
    """extreme close-up: letters appear one per beat in a row above the band"""
    back, front = blank()
    for i, t0 in enumerate([4.32, 4.62, 4.92, 5.21]):
        k = hit(t, t0, 0.10)
        if k <= 0:
            continue
        g = word('LOVE'[i], 250 * (1.2 - 0.2 * k), 200 + i * 230, 600)[0]
        g['op'] = 0.78 * k
        K.draw(back, g)
    return back, front


def B_through_band(t, ctx):
    """'I love you, kid': a giant stretched LOVE stands behind the band - only above and below it is visible"""
    back, front = blank()
    for i, t0 in enumerate([6.08, 6.14, 6.20, 6.26]):
        k = hit(t, t0, 0.14)
        if k <= 0:
            continue
        g = word('LOVE'[i], 300, 160 + i * 253, 0)[0]
        g['sy'] = 3.4
        g['y'] = H / 2 + (1 - k) * 200
        g['op'] = 0.80 * k
        K.draw(back, g)
    return back, front


def B_between(t, ctx):
    """Bobby between the letters: LOVE across the band behind him, parallax against the picture"""
    back, front = blank()
    tr = ctx['track'] * 0.30
    env = K.beat_env(t, [7.89, 8.50])
    k = hit(t, 7.27, 0.10)
    size = 420 * (1.06 - 0.06 * k) * (1 + 0.015 * env) * (1 + 0.03 * (t - 7.27))
    for g in word('LOVE', size, W / 2 + tr[0] - 25 * (t - 7.27), 1160 + tr[1], tracking=6):
        g['op'] = (0.66 + 0.16 * env) * k
        K.draw(back, g)
    return back, front


def B_scatter(t, ctx):
    """after the drop: one letter per beat, alternating above / below the band"""
    back, front = blank()
    items = [('L', 11.25, 300, 600), ('O', 11.85, 780, 1660), ('V', 12.54, 300, 1660), ('E', 12.89, 780, 600)]
    for ch, t0, x_, base in items:
        age = t - t0
        if age < 0:
            continue
        k = K.ease_out(age / 0.08)
        g = word(ch, 520 * (1.2 - 0.2 * k), x_, base)[0]
        g['op'] = 0.70 * k
        K.draw(back, g)
    return back, front


def B_title_ghost(t, ctx):
    back, front = blank()
    return back, front


def B_portrait(t, ctx):
    """final: LOVE above the band, ME below it, Bobby's portrait between them"""
    back, front = blank()
    j = 0
    for text, size, base, cx in (('LOVE', 330, 600, W / 2), ('ME', 300, 1820, W / 2)):
        for g in word(text, size * (1 + 0.03 * max(0.0, t - 25.2) / 3.2), cx, base, tracking=8):
            t0 = 25.20 + 0.08 * j
            j += 1
            if t < t0:
                continue
            p = K.ease_out((t - t0) / 0.40)
            g['y'] += (1 - p) * (120 if base < 1000 else -120)
            g['op'] = 0.70 * p
            K.draw(back, g)
    return back, front


def B_athena(t, ctx):
    back, front = blank()
    k = K.smooth((t - 23.92) / 0.35)
    for g in word('LOVE', 170, W / 2, 590 - 30 * (t - 23.92), tracking=30):
        g['op'] = 0.55 * k
        K.draw(back, g)
    return back, front


def B_grief_athena(t, ctx):
    """Athena in the church door: a tall, quiet LOVE fades in behind the band (only seen above / below it)"""
    back, front = blank()
    k = K.smooth((t - 15.45) / 0.6)
    for i in range(4):
        g = word('LOVE'[i], 300, 160 + i * 253, 0)[0]
        g['sy'] = 3.4
        g['y'] = H / 2 - 40 * (t - 15.45)
        g['op'] = 0.42 * k
        K.draw(back, g)
    return back, front


def B_grief_118(t, ctx):
    """the 118 and the family: one letter of LOVE per person, the word builds up under the band"""
    back, front = blank()
    for i, t0 in enumerate([17.74, 19.25, 20.43, 21.64]):
        if t < t0:
            continue
        k = K.smooth((t - t0) / 0.45)
        g = word('LOVE'[i], 250, 200 + i * 227, 1790)[0]
        g['y'] += (1 - k) * 60
        g['op'] = 0.66 * k
        K.draw(back, g)
    return back, front


def open_band(t):
    """the band opens to full screen on the drop and closes again on the next beat"""
    if t < 10.20:
        return BAND_H
    if t < 11.25:
        return H
    return BAND_H + (H - BAND_H) * (1 - K.ease_out((t - 11.25) / 0.14))


SEQ_B = [
    dict(t=[0.23, 1.40], kind='ext', ex='E3', lt0=0.0, trans='flash'),
    dict(t=[1.40, 3.30], kind='band', v=V('s2a', cx=0.60, cy=0.45, z=[1.12, 1.18]), dof=True,
         typo=B_persp, occ='head', shine=[2.53]),
    dict(t=[3.30, 3.88], kind='band', v=V('s2b', cx=0.45, cy=0.50, z=[1.05, 1.10]), typo=B_wide),
    dict(t=[4.30, 5.50], kind='band', v=V('s3', cx=0.72, cy=0.42, z=[1.90, 2.05]), typo=B_row_top, occ='band',
         band_h=lambda t: BAND_H + 90 * K.smooth((t - 4.30) / 1.2)),
    dict(t=[5.50, 6.83], kind='band', v=V('s4a', cx=0.62, cy=0.45, z=[1.08, 1.14]), dof=True,
         typo=B_through_band, occ='band', mb=lambda t: 6.08 <= t < 6.45),
    dict(t=[6.83, 7.27], kind='band', v=V('s4b', cx=0.60, cy=0.45, z=[1.10, 1.16]), typo=B_through_band, occ='band'),
    dict(t=[7.27, 8.74], kind='band', v=V('s5', cx=0.52, cy=0.50, z=[1.00, 1.06]), dof=True, trans='flash',
         typo=B_between, occ='person', shine=[8.10]),
    dict(t=[8.74, 9.80], kind='band', v=V('s6', cx=0.55, cy=0.45, z=[1.05, 1.14], zoom_end=(9.40, 1.45)),
         typo=lambda t, c: zoom_through(t, c, cy=1050, size=260), mb=lambda t: t >= 9.40,
         band_h=lambda t: BAND_H + (H - BAND_H) * K.ease_in((t - 9.40) / 0.40)),
    dict(t=[10.20, 11.25], kind='band', band_h=open_band, v=V('s7', cx=0.47, cy=0.45, z=[1.20, 1.0], ease='out', shake=14),
         trans='flash_zoom', chroma=True, typo=ME_drop, occ='head', mb=lambda t: t < 10.32, shine=[10.55]),
    dict(t=[11.25, 11.85], kind='band', band_h=open_band, v=V('s8', cx=0.48, cy=0.45, z=[1.12, 1.03], ease='out', pulse=11.25),
         typo=B_scatter, occ='band', mb=lambda t: True),
    dict(t=[11.85, 12.54], kind='band', v=V('s9', cx=0.49, cy=0.45, z=[1.25, 1.12], ease='out', pulse=11.85),
         typo=B_scatter, occ='band', mb=lambda t: True),
    dict(t=[12.54, 13.20], kind='band', v=V('s10', cx=0.62, cy=0.40, z=[1.12, 1.03], ease='out', pulse=12.54),
         typo=B_scatter, occ='band', mb=lambda t: True),
    dict(t=[13.20, 14.35], kind='band', v=V('s12', cx=0.46, cy=0.45, z=[1.18, 1.04], ease='out'), trans='zoomblur'),
    dict(t=[14.35, 15.05], kind='band', v=V('s13', cx=0.46, cy=0.45, z=[1.02, 1.10]),
         band_h=lambda t: BAND_H - 110 * K.smooth((t - 14.35) / 0.70)),
    dict(t=[15.05, 16.20], kind='ext', ex='E2', trans='dark'),
    dict(t=[16.20, 17.74], kind='band', v=V('s16', cx=0.60, cy=0.42, z=[1.10, 1.00]), trans='dissolve:0.30', dof=True,
         typo=B_grief_athena, occ='band'),
    dict(t=[17.74, 19.25], kind='band', v=V('s17', cx=0.62, cy=0.42, z=[1.10, 1.00]), trans='dissolve:0.25',
         typo=B_grief_118, occ='band'),
    dict(t=[19.25, 20.43], kind='band', v=V('s18', cx=0.50, cy=0.42, z=[1.08, 1.00]), trans='dissolve:0.25',
         typo=B_grief_118, occ='band'),
    dict(t=[20.43, 21.64], kind='band', v=V('s19', cx=0.44, cy=0.42, z=[1.08, 1.00]), trans='dissolve:0.25',
         typo=B_grief_118, occ='band'),
    dict(t=[21.64, 22.22], kind='band', v=V('s20', cx=0.55, cy=0.50, z=[1.06, 1.00]), trans='dissolve:0.20',
         typo=B_grief_118, occ='band'),
    dict(t=[22.22, 22.80], kind='band', v=V('s21', cx=0.50, cy=0.50, z=[1.06, 1.00]), trans='dark',
         title=('THE LAST ALARM', 22.22, 24.80, 560)),
    dict(t=[22.80, 23.36], kind='band', v=V('s22', cx=0.55, cy=0.45, z=[1.10, 1.04]), trans='dissolve:0.12'),
    dict(t=[23.36, 24.47], kind='ext', ex='E1', trans='dissolve:0.12'),
    dict(t=[24.47, 24.95], kind='band', v=V('s24', cx=0.40, cy=0.45, z=[1.25, 1.15]), trans='dissolve:0.12', dof=True,
         typo=B_athena, occ='band'),
    dict(t=[24.95, 28.40], kind='band', v=V('s25', cx=0.72, cy=[0.30, 0.34], z=[1.80, 1.55]), trans='dissolve:0.50',
         typo=B_portrait, occ='band', shine=[26.5]),
]


# ================================================================ VARIANT C: split screens with meaning
SEAM = 16
HALF = (H - SEAM) // 2


def C_seam(t, ctx):
    """Bobby (top) and Buck (bottom) on two sides of the glass: LOVE sits in the seam between them"""
    back, front = blank()
    env = K.beat_env(t, [1.95, 2.53, 3.11])
    k = hit(t, 1.95, 0.12)
    for g in centre_v(word('LOVE', 300 * (1 + 0.02 * env), W / 2, 0, tracking=10 + 20 * (t - 1.95)), H / 2):
        g['op'] = 0.85 * k
        K.draw(back, g)
    return back, front


def C_front_slam(t, ctx):
    """'I love you, kid': LOVE slams in front, letter by letter, on the word 'love', then drifts apart"""
    back, front = blank()
    spread = 40 * K.ease_out((t - 6.40) / 0.8)
    for i, t0 in enumerate([6.08, 6.14, 6.20, 6.26]):
        k = hit(t, t0, 0.08)
        if k <= 0:
            continue
        gs = word('LOVE', 240, W / 2, 430, tracking=spread)
        g = gs[i]
        slam(g, k, 0.6)
        g['op'] = 0.55 * k
        K.draw(front, g)
    return back, front


def C_quad(t, ctx):
    """Bobby between two rows: LO above his head, VE below it, behind him"""
    back, front = blank()
    tr = ctx['track'] * 0.35
    env = K.beat_env(t, [7.89, 8.50])
    k = hit(t, 7.27, 0.10)
    p = 40 * (t - 7.27)
    for text, base, dx in (('LO', 700, -p), ('VE', 1700, p)):
        for g in word(text, 560 * (1.05 - 0.05 * k), W / 2 + dx + tr[0], base + tr[1], tracking=8):
            g['op'] = (0.62 + 0.15 * env) * k
            K.draw(back, g)
    return back, front


def C_strips(t, ctx):
    """three strips for the last moments - one big letter for each strip"""
    back, front = blank()
    for ch, t0, x_, base in (('L', 11.25, 150, 520), ('O', 11.85, 930, 1150), ('V', 12.54, 150, 1790),
                             ('E', 12.89, 930, 1790)):
        k = hit(t, t0, 0.08)
        if k <= 0:
            continue
        g = word(ch, 520 * (1.25 - 0.25 * k), x_, base)[0]
        g['op'] = 0.55 * k
        K.draw(front, g)
    return back, front


def C_portrait(t, ctx):
    return portrait_rows(t, ctx, rows=(('LOVE', 330, 640), ('ME', 600, 1180)), op=0.68)


STRIP = (H - 2 * SEAM) // 3
SEQ_C = [
    dict(t=[0.23, 1.40], kind='full', v=V('s1', cx=0.52, cy=0.50, z=[1.00, 1.07]), trans='flash',
         typo=A_intro, mb=lambda t: True, occ='person'),
    dict(t=[1.40, 3.88], kind='split', panels=[
        dict(v=V('cB', cx=0.68, cy=0.42, z=[1.00, 1.06]), rect=(0, 0, W, HALF), t_in=1.40),
        dict(v=V('cK', cx=0.45, cy=0.48, z=[1.00, 1.05]), rect=(0, HALF + SEAM, W, HALF), t_in=1.95, slide='up')],
         typo=C_seam, occ='head', shine=[2.53]),
    dict(t=[4.30, 5.50], kind='full', v=V('s3', cx=0.72, cy=0.40, z=[1.90, 2.05]), typo=A_column_right),
    dict(t=[5.50, 6.83], kind='full', v=V('s4a', cx=0.74, cy=0.45, z=[1.05, 1.12]), dof=True,
         typo=C_front_slam, mb=lambda t: 6.08 <= t < 6.40),
    dict(t=[6.83, 7.27], kind='full', v=V('s4b', cx=0.63, cy=0.45, z=[1.10, 1.16]), typo=C_front_slam),
    dict(t=[7.27, 8.74], kind='full', v=V('s5', cx=0.55, cy=0.50, z=[1.00, 1.06]), dof=True, trans='flash',
         typo=C_quad, occ='person', shine=[8.10]),
    dict(t=[8.74, 9.80], kind='full', v=V('s6', cx=0.57, cy=0.45, z=[1.15, 1.25], zoom_end=(9.40, 1.45)),
         typo=zoom_through, mb=lambda t: t >= 9.40),
    dict(t=[10.20, 11.25], kind='full', v=V('s7', cx=0.47, cy=0.45, z=[1.20, 1.0], ease='out', shake=14),
         trans='flash_zoom', chroma=True, typo=ME_drop, occ='head', mb=lambda t: t < 10.32, shine=[10.55]),
    dict(t=[11.25, 13.20], kind='split', panels=[
        dict(v=V('c8', cx=0.48, cy=0.45, z=[1.05, 1.0]), rect=(0, 0, W, STRIP), t_in=11.25, slide='left'),
        dict(v=V('c9', cx=0.49, cy=0.45, z=[1.10, 1.02]), rect=(0, STRIP + SEAM, W, STRIP), t_in=11.85, slide='right'),
        dict(v=V('s10', cx=0.62, cy=0.40, z=[1.05, 1.0]), rect=(0, 2 * (STRIP + SEAM), W, STRIP), t_in=12.54, slide='left')],
         typo=C_strips, mb=lambda t: True),
    dict(t=[22.22, 23.92], kind='split', trans='dark', panels=[
        dict(v=V('c21', cx=0.52, cy=0.50, z=[1.04, 1.0]), rect=(0, 0, W, STRIP), t_in=22.22),
        dict(v=V('c22', cx=0.55, cy=0.45, z=[1.06, 1.0]), rect=(0, STRIP + SEAM, W, STRIP), t_in=22.80, fade=0.15),
        dict(v=V('s23', cx=0.32, cy=0.50, z=[1.06, 1.0]), rect=(0, 2 * (STRIP + SEAM), W, STRIP), t_in=23.36, fade=0.15)],
         title=('THE LAST ALARM', 22.40, 23.92, STRIP + SEAM // 2 + 16)),
    dict(t=[23.92, 24.95], kind='full', v=V('s24', cx=0.30, cy=0.45, z=[1.25, 1.15]), trans='dissolve:0.12',
         dof=True, typo=A_athena, occ='person'),
    dict(t=[24.95, 28.40], kind='full', v=V('s25', cx=0.82, cy=[0.30, 0.34], z=[1.80, 1.55]), trans='dissolve:0.50',
         typo=C_portrait, occ='person', shine=[26.5]),
]

SEQS = dict(A=SEQ_A, B=SEQ_B, C=SEQ_C)

# element compositions (letters built from the picture, see examples_v5.py) at their places in the edit
EXT_CFG = dict(
    E3=dict(sid='f3', dur=1.40, beats=[0.23, 0.60, 0.98, 1.20], shine=1.22),   # lab door, local time = edit time
    E2=dict(sid='f2', dur=1.15, beats=[0.00, 0.30, 0.58, 0.88], shine=0.92),   # church, from 15.05 s
    E1=dict(sid='f1', dur=1.11, beats=[0.00, 0.28, 0.56, 0.84], shine=0.88),   # helmet, from 23.36 s
)


# ================================================================ frame assembly
class Renderer:
    def __init__(self, variant, source, cache):
        self.seq = SEQS[variant]
        self.variant = variant
        self.src = Source(source, cache)
        self.masker = None
        self.trackers = {}
        self.exts = {}
        for j, item in enumerate(self.seq):
            if item['kind'] == 'ext':
                import examples_v5 as EX
                cfg = EXT_CFG[item['ex']]
                self.exts[j] = EX.Example(item['ex'], self.src, cfg)
                continue
            for v in self.views(item):
                v['t0'], v['t1'] = item['t']

    @staticmethod
    def views(item):
        if item['kind'] == 'ext':
            return []
        if item['kind'] == 'split':
            return [p['v'] for p in item['panels']]
        return [item['v']]

    def zblur(self, idx, t):
        item = self.seq[idx]
        a = 0.0
        if item.get('trans') in ('flash_zoom', 'zoomblur'):
            a = max(a, 1 - (t - item['t'][0]) / 0.12)
        if idx + 1 < len(self.seq) and self.seq[idx + 1].get('trans') in ('flash_zoom', 'zoomblur'):
            a = max(a, 1 - (item['t'][1] - t) / 0.08)
        return min(max(a, 0), 1)

    def plate(self, idx, t):
        """picture layer of one item -> (x, region) region = where real picture is"""
        item = self.seq[idx]
        if item['kind'] == 'ext':
            return self.exts[idx].composite(t - item.get('lt0', item['t'][0]))
        zb = self.zblur(idx, t)
        if item['kind'] == 'full':
            x = sample(self.src, item['v'], t, W, H, zblur=zb)
            return x, None
        if item['kind'] == 'band':
            y0, y1 = band_rect(item, t)
            bh = y1 - y0
            x = np.zeros((H, W, 3), np.float32)
            if bh < H - 2:                           # soft fill: the same picture, blurred and dark
                bg = sample(self.src, item['v'], t, W // 6, H // 6, zmul=1.0)
                bg = cv2.GaussianBlur(bg, (0, 0), 6)
                x[:] = cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR) * 0.28
            yy0, yy1 = max(0, y0), min(H, y1)
            pic = sample(self.src, item['v'], t, W, bh, zblur=zb)
            x[yy0:yy1] = pic[yy0 - y0:yy1 - y0]
            region = np.zeros((H, W), np.float32)
            region[yy0:yy1] = 1
            if bh < H - 2:                           # drop shadow of the band onto the fill
                sh = cv2.GaussianBlur(region, (0, 0), 18)
                x *= (1 - 0.55 * np.clip(sh - region, 0, 1))[..., None]
            return x, region
        # split
        x = np.zeros((H, W, 3), np.float32)
        region = np.zeros((H, W), np.float32)
        for p in item['panels']:
            if t < p['t_in']:
                continue
            px, py, pw, ph = p['rect']
            k = K.ease_out((t - p['t_in']) / 0.16)
            ox = oy = 0
            if p.get('slide') == 'up':
                oy = int((1 - k) * ph)
            elif p.get('slide') == 'left':
                ox = int(-(1 - k) * pw)
            elif p.get('slide') == 'right':
                ox = int((1 - k) * pw)
            pic = sample(self.src, p['v'], t, pw, ph)
            if p.get('fade'):
                pic *= K.smooth((t - p['t_in']) / p['fade'])
            xs0, xs1 = max(0, px + ox), min(W, px + ox + pw)
            ys0, ys1 = max(py, py + oy), min(py + ph, H)
            if xs1 > xs0 and ys1 > ys0:
                x[ys0:ys1, xs0:xs1] = pic[ys0 - py - oy:ys1 - py - oy, xs0 - px - ox:xs1 - px - ox]
                region[ys0:ys1, xs0:xs1] = 1
        return x, region

    def frame_at(self, t):
        if t is None:
            return np.zeros((H, W, 3), np.uint8)
        i = int(round(t * FPS))
        if any(b0 <= t < b1 for b0, b1 in BLACKS):
            return self.finish(np.zeros((H, W, 3), np.float32), t, i)
        idx = next((j for j, it in enumerate(self.seq) if it['t'][0] <= t < it['t'][1]), None)
        if idx is None:
            return self.finish(np.zeros((H, W, 3), np.float32), t, i)
        item = self.seq[idx]
        x, region = self.plate(idx, t)
        tr = item.get('trans', 'cut')
        tt = t - item['t'][0]
        if tr.startswith('dissolve') and idx > 0:
            d = float(tr.split(':')[1])
            if tt < d:
                xp, rp = self.plate(idx - 1, t)
                w_ = K.smooth(tt / d)
                x = xp * (1 - w_) + x * w_
                if region is not None or rp is not None:
                    region = np.maximum(region if region is not None else 1, rp if rp is not None else 1)

        mask = head = None
        if item.get('typo') or item.get('dof'):
            if self.masker is None:
                self.masker = Masker2()
            mask, head = self.masker.both(idx, x)
            if region is not None:
                mask *= region
                head *= region
        if item.get('dof') and mask is not None:
            m = cv2.GaussianBlur(cv2.dilate(mask, np.ones((15, 15), np.uint8)), (0, 0), 6)[..., None]
            if region is not None:
                m = np.maximum(m, (1 - region)[..., None])
            x = x * m + cv2.GaussianBlur(x, (0, 0), 7) * (1 - m)

        if tr in ('flash', 'flash_zoom') and tt >= 0:
            x = x + (1 - x) * 0.55 * math.exp(-tt / 0.07)
        if tr == 'dark':
            x *= 1 - 0.9 * max(0.0, 1 - abs(tt) / 0.12)
        if item.get('chroma') and tt >= 0:
            sh = int(round(9 * math.exp(-tt / 0.22)))
            if sh > 0:
                x[..., 2] = np.roll(x[..., 2], sh, axis=1)
                x[..., 0] = np.roll(x[..., 0], -sh, axis=1)

        if item.get('typo'):
            trk = self.trackers.setdefault(idx, K.Tracker())
            ctx = dict(track=trk.update(x, mask), region=region)
            fn = lambda tt_: item['typo'](tt_, ctx)
            mb = item.get('mb')
            back, front = K.motion_blurred(fn, t, 5) if (mb and mb(t)) else fn(t)
            src = x if region is None else x * region[..., None]
            tint = src.reshape(-1, 3).mean(axis=0) * (1 if region is None else H * W / max(1.0, region.sum())) + 0.05
            shine = None
            for s0 in item.get('shine', []):
                shine = K.sweep(t, s0)
                if shine is not None:
                    break
            occ_kind = item.get('occ')
            occ = None
            if occ_kind == 'person':
                occ = mask
            elif occ_kind == 'head':
                occ = head
            elif occ_kind == 'band':
                occ = region
            K.composite(x, back, front, occ, tint, shine=shine)
        if item.get('title'):
            txt, a, b, cy = item['title']
            draw_title(x, t, txt, a, b, cy)
        draw_subs(x, t, base=1450 if self.variant == 'B' else 1530)
        return self.finish(x, t, i)

    def finish(self, x, t, i):
        if t is not None:
            f0, f1 = 26.9, 28.4
            if t > f0:
                x *= 1 - K.smooth((t - f0) / (f1 - f0))
        x *= R.VIGNETTE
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
    ap.add_argument('--variant', required=True, choices='ABC')
    ap.add_argument('--source', required=True)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--out')
    ap.add_argument('--full', action='store_true', help='render the whole edit 0-28.4 s')
    ap.add_argument('--nosubs', action='store_true')
    ap.add_argument('--master', action='store_true', help='near-lossless intermediate (crf 6) for the 4K upscale')
    ap.add_argument('--stills')
    ap.add_argument('--stilldir', default='.')
    a = ap.parse_args()
    global SEGMENTS
    if a.nosubs:
        SUBS[:] = []
    if a.full:
        SEGMENTS = [(0.0, 28.40)]
    r = Renderer(a.variant, a.source, a.cache)
    if a.stills:
        os.makedirs(a.stilldir, exist_ok=True)
        for s in a.stills.split(','):
            cv2.imwrite(os.path.join(a.stilldir, f'{a.variant}_{float(s):06.2f}.png'), r.frame_at(float(s)))
    if a.out:
        ts = preview_times()
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high',
                              *(['-crf', '6'] if a.master else ['-b:v', '25M', '-maxrate', '30M', '-bufsize', '50M']), '-pix_fmt', 'yuv420p',
                              '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                              '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
        for n, t in enumerate(ts):
            fr = r.frame_at(t) if t is not None else np.zeros((H, W, 3), np.uint8)
            p.stdin.write(fr.tobytes())
            if n % 120 == 0:
                print(f'{a.variant} frame {n}/{len(ts)}', file=sys.stderr)
        p.stdin.close()
        p.wait()


if __name__ == '__main__':
    main()
