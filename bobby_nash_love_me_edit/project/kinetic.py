"""Kinetic typography engine for the LOVE ME edit (v2).

Glyph-based: every letter is its own layer with position, size, stretch, opacity,
depth (behind / in front of the person) and optional sub-frame motion blur.
Layers can be put into 3D perspective, tinted with the light of the scene,
get a moving light reflection and a glow, and are occluded by the person mask.
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H = (1920, 1080) if os.environ.get('LOVEME_FORMAT', 'portrait') == 'landscape' else (1080, 1920)
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, '..', 'assets', 'fonts')
REF = 1000  # reference font size for the glyph cache


class Glyphs:
    def __init__(self):
        self.cache, self.fonts = {}, {}

    def font(self, name):
        if name not in self.fonts:
            self.fonts[name] = ImageFont.truetype(os.path.join(FONTS, name), REF)
        return self.fonts[name]

    def get(self, ch, name):
        k = (ch, name)
        if k not in self.cache:
            f = self.font(name)
            l, t, r, b = f.getbbox(ch, anchor='ls')
            im = Image.new('L', (r - l + 4, b - t + 4), 0)
            ImageDraw.Draw(im).text((2 - l, 2 - t), ch, font=f, fill=255, anchor='ls')
            self.cache[k] = (np.asarray(im, np.float32) / 255.0, l - 2, t - 2, f.getlength(ch))
        return self.cache[k]


G = Glyphs()


def layout(text, font, size, cx, base_y, tracking=0.0):
    """Letters of a word centred on cx with baseline base_y. Returns list of glyph dicts."""
    s = size / REF
    f = G.font(font)
    adv = [f.getlength(c) * s for c in text]
    total = sum(adv) + tracking * (len(text) - 1)
    x = cx - total / 2
    out = []
    for c, a in zip(text, adv):
        if c != ' ':
            img, l, t, _ = G.get(c, font)
            gw, gh = img.shape[1] * s, img.shape[0] * s
            out.append(dict(ch=c, font=font, size=size, x=x + l * s + gw / 2, y=base_y + t * s + gh / 2,
                            sx=1.0, sy=1.0, op=1.0))
        x += a + tracking
    return out


def cap_height(font, size):
    img, l, t, _ = G.get('E', font)
    return -t * size / REF


def draw(canvas, g):
    """Paste one glyph (centre x,y) into an alpha canvas with max-blend."""
    if g['op'] <= 0.003:
        return
    img = G.get(g['ch'], g['font'])[0]
    s = g['size'] / REF
    w, h = max(1, int(img.shape[1] * s * g['sx'])), max(1, int(img.shape[0] * s * g['sy']))
    if w > 6000 or h > 6000:      # zoom-through: crop the visible part only
        return _draw_big(canvas, g, img, s)
    gi = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA if w < img.shape[1] else cv2.INTER_LINEAR)
    x0, y0 = int(round(g['x'] - w / 2)), int(round(g['y'] - h / 2))
    _blit(canvas, gi * g['op'], x0, y0)


def _draw_big(canvas, g, img, s):
    sx, sy = s * g['sx'], s * g['sy']
    M = np.float32([[sx, 0, g['x'] - img.shape[1] * sx / 2], [0, sy, g['y'] - img.shape[0] * sy / 2]])
    gi = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)
    np.maximum(canvas, gi * g['op'], out=canvas)


def _blit(canvas, gi, x0, y0):
    h, w = gi.shape
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if ax1 <= ax0 or ay1 <= ay0:
        return
    sub = gi[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]
    np.maximum(canvas[ay0:ay1, ax0:ax1], sub, out=canvas[ay0:ay1, ax0:ax1])


def perspective(canvas, ry=0.0, rx=0.0, rz=0.0, cx=W / 2, cy=H / 2, f=1600.0):
    """Rotate the text plane in 3D around (cx, cy) and project it back (like a 3D text layer)."""
    if abs(ry) < 0.01 and abs(rx) < 0.01 and abs(rz) < 0.01:
        return canvas
    a, b, c = math.radians(rx), math.radians(ry), math.radians(rz)
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    dst = []
    for x, y in src:
        p = R @ np.array([x - cx, y - cy, 0.0])
        z = f + p[2]
        dst.append([cx + p[0] * f / z, cy + p[1] * f / z])
    Mh = cv2.getPerspectiveTransform(src, np.float32(dst))
    return cv2.warpPerspective(canvas, Mh, (W, H), flags=cv2.INTER_LINEAR)


def sweep(t, t0, dur=0.45, width=140.0, angle=25.0):
    """A diagonal light reflection travelling over the letters, returns a full-frame map or None."""
    u = (t - t0) / dur
    if u < 0 or u > 1:
        return None
    yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    d = xx * math.cos(math.radians(angle)) + yy * math.sin(math.radians(angle))
    pos = -300 + u * (W + H * 0.6 + 600)
    m = np.exp(-((d - pos) / width) ** 2) * math.sin(math.pi * u)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)


GRAD = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]


def composite(x, back, front, mask, tint, occlusion=1.0, glow=0.5, shine=None, dof_back=1.6):
    """Put the text layers into the frame.

    back  : alpha canvas behind the person (occluded by mask)
    front : alpha canvas in front of the person
    tint  : BGR light colour of the scene (0..1)
    """
    top = np.array([0.97, 0.98, 1.0], np.float32)
    bot = np.array([0.78, 0.80, 0.80], np.float32)
    base = top * (1 - GRAD) + bot * GRAD
    tint = np.asarray(tint, np.float32)
    tint = tint / max(1e-3, tint.max())
    col = base * 0.72 + tint[None, None, :] * 0.28 * base
    for a, is_back in ((back, True), (front, False)):
        if a is None or a.max() <= 0.003:
            continue
        if is_back and dof_back > 0:
            a = cv2.GaussianBlur(a, (0, 0), dof_back)       # slight depth of field on the layer behind
        g = cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 7)
        g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        if is_back and mask is not None:
            occ = 1 - occlusion * mask
            a = a * occ
            g = g * occ
        a3 = a[..., None]
        c = col
        if shine is not None:
            c = col + shine[..., None] * 0.55
        x[:] = x * (1 - a3) + c * a3
        x += g[..., None] * glow * 0.35 * (0.6 + 0.4 * tint[None, None, :])
    return x


def motion_blurred(fn, t, n=4, span=1 / 60):
    """Average n sub-frame evaluations of fn(t) -> (back, front) canvases (real motion blur)."""
    acc_b = acc_f = None
    for k in range(n):
        b, f = fn(t - span * k / n)
        acc_b = b if acc_b is None else acc_b + b
        acc_f = f if acc_f is None else acc_f + f
    return acc_b / n, acc_f / n


def ease_out(u):
    u = min(max(u, 0.0), 1.0)
    return 1 - (1 - u) ** 3


def ease_in(u):
    u = min(max(u, 0.0), 1.0)
    return u ** 3


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def beat_env(t, beats, decay=0.14):
    return sum(math.exp(-(t - b) / decay) for b in beats if t >= b)


class Tracker:
    """Follows the person between frames (optical flow on features inside the mask)."""

    def __init__(self):
        self.prev = None
        self.pts = None
        self.off = np.zeros(2, np.float32)
        self.sm = np.zeros(2, np.float32)

    def update(self, x, mask):
        g = cv2.cvtColor((np.clip(x, 0, 1) * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, (W // 2, H // 2))
        m = None if mask is None else (cv2.resize(mask, (W // 2, H // 2)) > 0.5).astype(np.uint8) * 255
        if self.prev is not None and self.pts is not None and len(self.pts) >= 6:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(self.prev, g, self.pts, None, winSize=(21, 21), maxLevel=3)
            good = st.ravel() == 1
            if good.sum() >= 6:
                d = np.median((nxt[good] - self.pts[good]).reshape(-1, 2), axis=0) * 2
                self.off += np.clip(d, -40, 40)
        self.pts = cv2.goodFeaturesToTrack(g, 80, 0.01, 8, mask=m)
        self.prev = g
        self.sm = 0.25 * self.sm + 0.75 * self.off
        return self.sm.copy()
