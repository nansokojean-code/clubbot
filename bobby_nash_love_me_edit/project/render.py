#!/usr/bin/env python3
"""Renderer for the 9-1-1 Bobby Nash | LOVE ME edit.

Reads edl.json, pulls the clips from the source (file 1) with motion-interpolated
60 fps, crops them to 9:16, grades them, adds zooms / shake / flashes / dissolves,
the LOVE / ME titles (with person mask so the title sits behind the person, as in
the reference) and the lower subtitles, then pipes 1080x1920@60 frames to ffmpeg.

Usage:
  render.py --source SRC --out video_only.mp4            full render
  render.py --source SRC --stills 2.0,5.1 --stilldir DIR  single frames for checks
"""
import argparse, json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
FONTS = os.path.join(ASSETS, 'fonts')
LANDSCAPE = os.environ.get('LOVEME_FORMAT', 'portrait') == 'landscape'
W, H, FPS = (1920, 1080, 60) if LANDSCAPE else (1080, 1920, 60)
ACT_X, ACT_W, ACT_H = 116, 1050, 592          # active picture inside the pillarboxed source
CROP_W = min(ACT_W, ACT_H * W / H)             # widest window with the output aspect (9:16: 333 px, 16:9: 1050 px)
BAND = ACT_W if LANDSCAPE else 440             # pre-cropped band decoded per clip

edl = json.load(open(os.path.join(HERE, 'edl.json')))
CLIPS = edl['clips']
TOTAL = edl['total']


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def trans(c):
    t = c.get('trans_in', 'cut')
    if t.startswith('dissolve'):
        return 'dissolve', float(t.split(':')[1])
    return t, 0.0


# ----------------------------------------------------------------- clip decoding
def prepare(cache):
    for i, c in enumerate(CLIPS):
        kind, d = trans(c)
        pre = d / 2 if kind == 'dissolve' else 0.0
        post = 0.0
        if i + 1 < len(CLIPS):
            k2, d2 = trans(CLIPS[i + 1])
            if k2 == 'dissolve':
                post = d2 / 2
        c['t0'] = c['out'][0] - pre
        c['t1'] = c['out'][1] + post
        c['bx0'] = int(min(max(round(c['cx'] * ACT_W - BAND / 2), 0), ACT_W - BAND)) + ACT_X
        c['cache'] = os.path.join(cache, f"clip{c['id']:02d}.npy")


def decode(c, source):
    if os.path.exists(c['cache']):
        return np.load(c['cache'], mmap_mode='r')
    sp = c['speed']
    s0 = c['src_in'] + (c['t0'] - c['out'][0]) * sp
    n = int(math.ceil((c['t1'] - c['t0']) * FPS)) + 2
    dur = n / FPS * sp + 0.25
    vf = (f"crop={BAND}:{ACT_H}:{c['bx0']}:0,"
          f"minterpolate=fps={FPS / sp:.4f}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    cmd = ['ffmpeg', '-v', 'error', '-ss', f'{s0:.4f}', '-i', source, '-t', f'{dur:.4f}',
           '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, ACT_H, BAND, 3)
    if len(fr) < n:
        fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
    np.save(c['cache'], fr[:n])
    print(f"  decoded clip {c['id']:2d}: {n} frames from {s0:.2f}s x{sp}", file=sys.stderr)
    return np.load(c['cache'], mmap_mode='r')


# ----------------------------------------------------------------- grading
PRESETS = {  # exposure, contrast, saturation, highlights, shadows, fade, BGR gains
    'base':    dict(exp=-0.15, con=0.28, sat=0.82, hl=0.35, sh=0.18, fade=0.05, gain=(1.035, 0.988, 0.965)),
    'cold':    dict(exp=-0.22, con=0.30, sat=0.74, hl=0.38, sh=0.20, fade=0.05, gain=(1.060, 0.985, 0.940)),
    'funeral': dict(exp=-0.30, con=0.30, sat=0.70, hl=0.40, sh=0.20, fade=0.05, gain=(1.050, 0.985, 0.950)),
    'final':   dict(exp=-0.32, con=0.30, sat=0.66, hl=0.40, sh=0.22, fade=0.05, gain=(1.060, 0.985, 0.940)),
}
_lut_cache = {}


def lut_for(preset, ev):
    key = (preset, round(ev, 3))
    if key in _lut_cache:
        return _lut_cache[key]
    p = PRESETS[preset]
    x = np.arange(256, dtype=np.float32) / 255.0
    x = x * 2 ** (p['exp'] + ev)
    m = x > 0.6                                             # highlight roll-off
    x[m] = 0.6 + (x[m] - 0.6) / (1 + p['hl'] * 3 * (x[m] - 0.6))
    piv = 0.32                                              # contrast around a low pivot (dark source)
    x = piv + (x - piv) * (1 + p['con'])
    x = np.clip(x, 0, 1)
    sm = np.clip(x / 0.4, 0, 1)
    x = x * (1 - p['sh'] * 0.5 * (1 - sm * sm * (3 - 2 * sm)))  # shadows down
    x = p['fade'] * 0.6 + x * (1 - p['fade'] * 0.6)           # slight black lift (fade)
    _lut_cache[key] = x.astype(np.float32)
    return _lut_cache[key]


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIGNETTE = (1 - 0.22 * 1.6 * np.clip(_r - 0.45, 0, 1) ** 1.4).astype(np.float32)[..., None]
del yy, xx, _r
rng = np.random.default_rng(118)
GRAIN = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.75) * 1.6 for _ in range(8)]


def grade(img, c):
    p = PRESETS[c['grade']]
    x = lut_for(c['grade'], c.get('ev', 0.0))[img]
    L = x[..., 0] * 0.0722 + x[..., 1] * 0.7152 + x[..., 2] * 0.2126
    x = L[..., None] + (x - L[..., None]) * p['sat']
    x *= np.array(p['gain'], np.float32)
    # glow from highlights
    hl = np.clip(L - 0.55, 0, 1)
    sm = cv2.resize(hl, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), 10)
    hl = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)
    x += 0.55 * hl[..., None] * np.array([0.85, 0.95, 1.0], np.float32)
    # sharpen (+20)
    b = cv2.GaussianBlur(x, (0, 0), 1.3)
    x += 0.35 * (x - b)
    return x


# ----------------------------------------------------------------- person mask
class Masker:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        self.mp = mp
        mk = lambda f: vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(ASSETS, f)), output_confidence_masks=True))
        self.single = mk('selfie.tflite')
        self.multi = mk('selfie_multiclass.tflite')
        self.state = {}

    def __call__(self, cid, x):
        sm = cv2.resize(np.clip(x, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        sm = np.clip(sm, 0, 1) ** 0.5
        rgb = np.ascontiguousarray((sm[..., ::-1] * 255).astype(np.uint8))
        im = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
        a = np.squeeze(self.single.segment(im).confidence_masks[0].numpy_view()).astype(np.float32)
        b = 1 - np.squeeze(self.multi.segment(im).confidence_masks[0].numpy_view()).astype(np.float32)
        m = cv2.resize(np.maximum(a, b), (W // 4, H // 4))
        m = np.clip((m - 0.35) / 0.4, 0, 1)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        prev = self.state.get(cid)
        if prev is not None:
            m = 0.55 * m + 0.45 * prev
        self.state[cid] = m
        m = cv2.GaussianBlur(m, (0, 0), 2.0)
        return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)


# ----------------------------------------------------------------- titles
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def title_layer(text, width_frac, stretch=1.0, fontname='Montserrat-Black.ttf'):
    """Big gradient title (cool white -> teal-grey, like the reference) as premultiplied BGR + alpha."""
    target = width_frac * W
    f0 = font(fontname, 400)
    bb = f0.getbbox(text)
    size = int(400 * target / (bb[2] - bb[0]))
    f = font(fontname, size)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad = 80
    a = Image.new('L', (tw + 2 * pad, th + 2 * pad), 0)
    ImageDraw.Draw(a).text((pad - bb[0], pad - bb[1]), text, font=f, fill=255)
    if stretch != 1.0:
        a = a.resize((a.width, int(a.height * stretch)), Image.LANCZOS)
    alpha = np.asarray(a, np.float32) / 255.0
    hh = alpha.shape[0]
    g = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    top = np.array([250, 248, 242], np.float32) / 255   # BGR
    bot = np.array([196, 186, 150], np.float32) / 255
    col = top[None, None, :] * (1 - g[..., None]) + bot[None, None, :] * g[..., None]
    col = np.broadcast_to(col, alpha.shape + (3,)).copy()
    glow = cv2.GaussianBlur(alpha, (0, 0), 16) * 0.35
    return dict(col=col, alpha=alpha, glow=glow)


def sub_word(word, hl):
    """One subtitle word, baseline-aligned, with soft black shadow."""
    f = font('Montserrat-Bold.ttf' if hl else 'Montserrat-SemiBold.ttf', 66 if hl else 54)
    cw, ch, base = 900, 150, 110
    a = Image.new('L', (cw, ch), 0)
    d = ImageDraw.Draw(a)
    d.text((20, base), word, font=f, fill=255, anchor='ls')
    bbox = a.getbbox()
    a = a.crop((0, 0, bbox[2] + 20, ch))
    alpha = np.asarray(a, np.float32) / 255
    sh = cv2.GaussianBlur(np.roll(alpha, 3, axis=0), (0, 0), 4) * 0.8
    color = np.array([0x3A, 0x1E, 0xC4], np.float32) / 255 if hl else np.ones(3, np.float32)
    return dict(alpha=alpha, shadow=sh, color=color, w=alpha.shape[1] - 20)


def paste(x, layer, cx, cy, scale, opacity, blur=0.0, mask=None, glow=True):
    col, al = layer['col'], layer['alpha']
    gl = layer.get('glow')
    if scale != 1.0:
        sz = (max(1, int(al.shape[1] * scale)), max(1, int(al.shape[0] * scale)))
        col = cv2.resize(col, sz, interpolation=cv2.INTER_LINEAR)
        al = cv2.resize(al, sz, interpolation=cv2.INTER_LINEAR)
        if gl is not None:
            gl = cv2.resize(gl, sz, interpolation=cv2.INTER_LINEAR)
    if blur > 0.4:
        al = cv2.GaussianBlur(al, (0, 0), blur)
        if gl is not None:
            gl = cv2.GaussianBlur(gl, (0, 0), blur)
    h, w = al.shape
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + w), min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sl = (slice(dy0, dy1), slice(dx0, dx1))
    ss = (slice(sy0, sy0 + dy1 - dy0), slice(sx0, sx0 + dx1 - dx0))
    a = al[ss] * opacity
    if mask is not None:
        occ = 1 - 0.88 * mask[sl]
        a = a * occ
    a3 = a[..., None]
    x[sl] = x[sl] * (1 - a3) + col[ss] * a3
    if glow and gl is not None:
        g = gl[ss] * opacity
        if mask is not None:
            g = g * occ
        x[sl] += g[..., None] * np.array([0.95, 0.97, 1.0], np.float32) * 0.6


class Titles:
    def __init__(self):
        self.items = []
        for t in edl['texts']:
            if t['kind'] in ('love', 'me', 'final'):
                stretch = 1.9 if t['kind'] == 'me' else 1.0
                t['layer'] = title_layer(t['text'], t['width'], stretch)
                if t['kind'] == 'me':  # ME: limit width after stretch
                    pass
            else:
                t['layers'] = [(sub_word(wd, hl), ts) for wd, ts, hl in t['words']]
            self.items.append(t)

    def draw_titles(self, x, t, mask):
        for it in self.items:
            if it['kind'] == 'sub':
                continue
            t0, t1 = it['t']
            if not (t0 <= t < t1):
                continue
            tau = t - t0
            fin = smooth(tau / (0.20 if it['kind'] == 'me' else 0.40))
            base = {'love': 0.70, 'me': 0.80, 'final': 0.72}[it['kind']]
            boost = sum(0.22 * math.exp(-(t - b) / 0.15) for b in it['beats'] if t >= b)
            op = min(0.95, base * fin + boost)
            if it['kind'] == 'me':
                scale = 1.0 + 0.30 * (1 - fin) + 0.03 * tau
                op *= 1 - smooth((t - (t1 - 0.12)) / 0.12)
            else:
                scale = 1.0 + 0.12 * (1 - fin) + 0.035 * tau / max(t1 - t0, 1e-3)
            scale *= 1 + sum(0.02 * math.exp(-(t - b) / 0.15) for b in it['beats'] if t >= b)
            blur = 10 * (1 - fin)
            paste(x, it['layer'], W / 2, it['y'] * H, scale, op, blur,
                  mask if it.get('mask') else None)

    def draw_subs(self, x, t):
        for it in self.items:
            if it['kind'] != 'sub':
                continue
            start, end = it['layers'][0][1], it['end']
            if not (start <= t < end):
                continue
            gap = 18
            total = sum(l['w'] for l, _ in it['layers']) + gap * (len(it['layers']) - 1)
            cx = W / 2 - total / 2
            out = 1 - smooth((t - (end - 0.25)) / 0.25)
            y = 0.78 * H
            for l, ts in it['layers']:
                if t >= ts:
                    k = smooth((t - ts) / 0.14)
                    sc = 1.0 + 0.15 * (1 - k)
                    op = k * out
                    wc = cx + l['w'] / 2
                    # shadow then text
                    paste(x, dict(col=np.zeros(l['shadow'].shape + (3,), np.float32), alpha=l['shadow']),
                          wc + 10, y, sc, op * 0.9, glow=False)
                    paste(x, dict(col=np.broadcast_to(l['color'], l['alpha'].shape + (3,)).copy(),
                                  alpha=l['alpha']), wc + 10, y, sc, op, glow=False)
                cx += l['w'] + gap


# ----------------------------------------------------------------- frame assembly
class Renderer:
    def __init__(self, source, cache):
        self.source = source
        prepare(cache)
        self.frames = {}
        self.masker = None
        self.titles = Titles()

    def clip_frames(self, c):
        if c['id'] not in self.frames:
            self.frames[c['id']] = decode(c, self.source)
            for k in list(self.frames):  # keep memory small
                if k < c['id'] - 2:
                    del self.frames[k]
        return self.frames[c['id']]

    def warp(self, c, t, zmul=1.0, extra=(0.0, 0.0)):
        fr = self.clip_frames(c)
        k = int(round((t - c['t0']) * FPS))
        k = min(max(k, 0), len(fr) - 1)
        src = np.asarray(fr[k])
        u = min(max((t - c['out'][0]) / (c['out'][1] - c['out'][0]), 0), 1)
        e = 1 - (1 - u) ** 3 if c.get('zease') == 'out' else u
        z = (c['z'][0] + (c['z'][1] - c['z'][0]) * e) * zmul
        if c.get('trans_in') == 'pulse' and t >= c['out'][0]:
            z *= 1 + 0.07 * math.exp(-(t - c['out'][0]) / 0.10)
        cy = c['cy']
        if isinstance(cy, list):
            cy = cy[0] + (cy[1] - cy[0]) * smooth(u)
        w = CROP_W / z
        h = w * H / W
        cxp = c['cx'] * ACT_W + ACT_X - c['bx0']
        cxp = min(max(cxp, w / 2), BAND - w / 2)
        cyp = min(max(cy * ACT_H, h / 2), ACT_H - h / 2)
        s = W / w
        dx, dy = extra
        if c.get('shake') and t >= c['out'][0]:
            tt = t - c['out'][0]
            amp = c['shake'] * math.exp(-tt / 0.28)
            dx += amp * (math.sin(tt * 71) * 0.6 + math.sin(tt * 37 + 1.3) * 0.4)
            dy += amp * (math.sin(tt * 53 + 0.7) * 0.6 + math.sin(tt * 29 + 2.1) * 0.4)
        M = np.float32([[s, 0, -(cxp - w / 2) * s + dx], [0, s, -(cyp - h / 2) * s + dy]])
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)

    def blur_amount(self, c, t):
        """radial zoom blur strength for motion-blur transitions"""
        a = 0.0
        if c.get('trans_in') in ('zoomblur', 'flash_zoom'):
            a = max(a, 1 - (t - c['out'][0]) / 0.12)
        i = CLIPS.index(c)
        if i + 1 < len(CLIPS) and CLIPS[i + 1].get('trans_in') in ('zoomblur', 'flash_zoom'):
            a = max(a, 1 - (c['out'][1] - t) / 0.08)
        return min(max(a, 0), 1)

    def shot(self, c, t):
        b = self.blur_amount(c, t)
        if b > 0.02:
            acc = np.zeros((H, W, 3), np.float32)
            n = 6
            for j in range(n):
                acc += self.warp(c, t, 1 + j * 0.022 * b).astype(np.float32)
            img = (acc / n).astype(np.uint8)
        else:
            img = self.warp(c, t)
        x = grade(img, c)
        x *= VIGNETTE
        return x

    def frame(self, i):
        t = i / FPS
        for b0, b1 in edl['blacks']:
            if b0 <= t < b1:
                x = np.zeros((H, W, 3), np.float32)
                x += GRAIN[i % 8][..., None] * 0.012
                return self.finish(x, t, i)
        # which clips contribute
        parts = []
        for j, c in enumerate(CLIPS):
            if c['t0'] <= t < c['t1']:
                kind, d = trans(c)
                if kind == 'dissolve' and t < c['out'][0] + d / 2:
                    wgt = smooth((t - c['t0']) / d)
                else:
                    wgt = 1.0
                if j + 1 < len(CLIPS):
                    k2, d2 = trans(CLIPS[j + 1])
                    if k2 == 'dissolve' and t >= CLIPS[j + 1]['t0']:
                        wgt = 1 - smooth((t - CLIPS[j + 1]['t0']) / d2)
                parts.append((c, wgt))
        if not parts:
            return self.finish(np.zeros((H, W, 3), np.float32), t, i)
        main = max(parts, key=lambda p: p[1])[0]
        x = np.zeros((H, W, 3), np.float32)
        tw = sum(p[1] for p in parts)
        for c, wgt in parts:
            x += self.shot(c, t) * (wgt / tw)

        # transitions on the main clip
        tt = t - main['out'][0]
        tr = main.get('trans_in')
        if tr in ('flash', 'flash_zoom') and tt >= 0:
            a = 0.85 * math.exp(-tt / 0.10)
            x = x + (1 - x) * a
        if tr == 'dark':
            x *= 1 - 0.9 * max(0.0, 1 - abs(tt) / 0.12)
        i_main = CLIPS.index(main)
        if i_main + 1 < len(CLIPS) and CLIPS[i_main + 1].get('trans_in') == 'dark':
            x *= 1 - 0.9 * max(0.0, 1 - (CLIPS[i_main + 1]['out'][0] - t) / 0.12)
        if main.get('chroma') and tt >= 0:
            sh = int(round(9 * math.exp(-tt / 0.22)))
            if sh > 0:
                x[..., 2] = np.roll(x[..., 2], sh, axis=1)
                x[..., 0] = np.roll(x[..., 0], -sh, axis=1)

        mask = None
        if main.get('mask') and any(it['t'][0] <= t < it['t'][1] and it.get('mask')
                                    for it in self.titles.items if it['kind'] != 'sub'):
            if self.masker is None:
                self.masker = Masker()
            mask = self.masker(main['id'], x)
        self.titles.draw_titles(x, t, mask)
        return self.finish(x, t, i)

    def finish(self, x, t, i):
        self.titles.draw_subs(x, t)
        # final fade to black
        f0, f1 = TOTAL - 1.5, TOTAL
        if t > f0:
            x *= 1 - smooth((t - f0) / (f1 - f0))
        L = np.clip(x.mean(axis=2, keepdims=True), 0, 1)
        x += GRAIN[i % 8][..., None] * (0.022 + 0.03 * L * (1 - L))
        return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', required=True)
    ap.add_argument('--cache', default=os.path.join(HERE, '..', 'cache'))
    ap.add_argument('--out')
    ap.add_argument('--stills')
    ap.add_argument('--stilldir', default='.')
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    r = Renderer(a.source, a.cache)
    n = int(round(TOTAL * FPS))
    if a.stills:
        os.makedirs(a.stilldir, exist_ok=True)
        for s in a.stills.split(','):
            i = int(round(float(s) * FPS))
            cv2.imwrite(os.path.join(a.stilldir, f'still_{float(s):06.2f}.png'), r.frame(i))
        return
    enc = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS),
         '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high', '-level', '5.1',
         '-b:v', '25M', '-maxrate', '30M', '-bufsize', '50M', '-pix_fmt', 'yuv420p',
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
         '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', a.out],
        stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(r.frame(i).tobytes())
        if i % 120 == 0:
            print(f'frame {i}/{n}', file=sys.stderr, flush=True)
    enc.stdin.close()
    enc.wait()


if __name__ == '__main__':
    main()
