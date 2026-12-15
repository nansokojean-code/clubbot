#!/usr/bin/env python3
"""v6: final edit, variant B layout, built on the song structure

  song sings "love me"  ->  the song PAUSES  ->  the speaker's original line (picture of the speaker,
  real time, lip sync)  ->  the song goes on with the next "love me"

  - LOVE ME only appears while the song sings "love me" (word times measured with whisper on File 2):
    LOVE on "love", ME on "me", fades out with the phrase
  - the letters sit INSIDE the picture (clipped to the picture band), behind the people
    (person mask, stabilised so the letters never jump in front), semi-transparent, fixed in place
  - no subtitles, no title over the fill, no beat-shake / zoom pulses (smoother)
  - the three element compositions (E3 lab door, E2 church, E1 helmet) stay, more transparent

Usage: render_v6.py --source FILE1 --cache DIR [--out master.mp4 --master] [--stills t1,t2 --stilldir DIR]
       (times for --stills are OUTPUT times of the final video)
"""
import argparse, copy, math, os, subprocess, sys
import numpy as np, cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_v4 as V4
from render_v4 import R, K, W, H, FPS, V, BAND_H
import examples_v5 as EX

EX.OPACITY_MUL = 0.62
V4.SUBS[:] = []
F = V4.F_BLACK

# ---------------------------------------------------------------- song structure (File 2, seconds)
# sung phrases: (love onset, me onset, phrase end, layout)
PHRASES = [
    (1.10, 1.64, 2.40, 'line'),     # "I want you to love me"
    (4.08, 4.64, 5.30, 'stack'),    # "Love me"
    (6.78, 7.52, 8.78, 'line'),     # "love me"
    (9.70, 10.54, 11.72, 'stack'),  # "love me"  (drop at 10.20)
    (11.72, 12.36, 12.78, 'line'),  # "Love me"
    (12.78, 13.54, 14.56, 'stack'),
    (14.62, 15.22, 16.04, 'line'),
    (16.06, 16.60, 18.80, 'stack'),
    (18.80, 19.54, 20.22, 'line'),  # "Love me" (then "yeah yeah")
    (25.20, 25.70, 99.0, 'stack'),  # the last LOVE ME over the portrait
]
# pauses: song time where the music stops, and the original line shown/heard in the pause
#   (File-1 window shown in real time, File-1 time of the spoken words, verified with whisper)
PAUSES = [
    dict(at=2.53, src=28.50, dur=1.95, dip=True),    # Bobby: "You're gonna be okay, Buck."  28.76-30.12
    dict(at=5.50, src=34.91, dur=1.65, dip=False),   # Bobby: "They're gonna need you."      35.10-36.20
    dict(at=9.08, src=39.20, dur=1.32, dip=True),    # Bobby: "I love you, kid."             39.44-40.44
    dict(at=20.43, src=119.55, dur=3.10, dip=True),  # funeral: "Captain Nash was more than a fireman." 119.82-122.30
]
SONG_END = 28.40
OP = 0.40                      # opacity of LOVE ME
OCCLUSION = 0.62               # people hide the letters only partly: the letters still shine faintly through a head


def timeline():
    """[(kind, out0, out1, ref)] kind 'song' -> ref = song time at out0, 'gap' -> ref = pause index"""
    segs, out, s = [], 0.0, 0.0
    for k, p in enumerate(PAUSES):
        segs.append(('song', out, out + p['at'] - s, s))
        out += p['at'] - s
        segs.append(('gap', out, out + p['dur'], k))
        out += p['dur']
        s = p['at']
    segs.append(('song', out, out + SONG_END - s, s))
    return segs


TL = timeline()
TOTAL = TL[-1][2]

# ---------------------------------------------------------------- shots
SH = V4.SHOTS
look_b = ('base', dict(gain=(1.04, 0.99, 0.96), sat=0.84))
SH['g1'] = dict(out=[1.40, 2.53], src=26.82, sp=1.0, look=look_b, ev=0.30)    # Buck behind the mask
SH['g2'] = dict(out=[2.53, 3.88], src=30.55, sp=1.0, look=look_b, ev=0.30)    # Buck after "okay, Buck"
SH['g3'] = dict(out=[4.30, 5.50], src=33.95, sp=0.80, look=look_b, ev=0.34)   # Bobby before "need you"
SH['g4'] = dict(out=[5.50, 6.34], src=36.56, sp=0.73, look=look_b, ev=0.34)   # Bobby after it
SH['g5'] = dict(out=[6.34, 7.89], src=37.20, sp=0.72, look=look_b, ev=0.30)   # Buck listening
SH['g6'] = dict(out=[7.89, 9.08], src=38.32, sp=0.72, look=look_b, ev=0.30)   # Buck, closer
SH['s6'] = dict(SH['s6'], out=[9.08, 9.80], src=49.19)
SH['s19'] = dict(SH['s19'], src=122.70)                                       # after the speech, chronological
for k, p in enumerate(PAUSES):
    o0 = -100.0 + 10 * k
    look = ('funeral', dict(sat=0.72)) if p['src'] > 100 else look_b
    SH[f'd{k}'] = dict(out=[o0, o0 + p['dur']], src=p['src'], sp=1.0, look=look, ev=0.30 if p['src'] < 100 else 0.10)
for sid in [f'g{i}' for i in range(1, 7)] + ['s6', 's19'] + [f'd{k}' for k in range(len(PAUSES))]:
    base, ov = SH[sid]['look']
    SH[sid]['preset'] = 'v6_' + sid
    R.PRESETS[SH[sid]['preset']] = dict(R.PRESETS[base], **ov)


# ---------------------------------------------------------------- LOVE ME in the picture
def region_box(region):
    if region is None:
        return 0, H
    col = region[:, W // 2]
    ys = np.where(col > 0.5)[0]
    if len(ys) == 0:
        return 0, H
    return int(ys[0]), int(ys[-1]) + 1


def text_width(text, size):
    gs = K.layout(text, F, size, 0, 0)
    if not gs:
        return 0
    l = min(g['x'] - K.G.get(g['ch'], F)[0].shape[1] * size / K.REF / 2 for g in gs)
    r = max(g['x'] + K.G.get(g['ch'], F)[0].shape[1] * size / K.REF / 2 for g in gs)
    return r - l


CAP1 = K.cap_height(F, 100) / 100
WL1 = {w: text_width(w, 100) / 100 for w in ('LOVE ME', 'LOVE', 'ME')}


def phrase_window(l, e):
    """(fade start, fade end) of a phrase: it is gone before the next phrase's LOVE comes in
    (back-to-back phrases cross over quickly instead of two LOVE MEs standing on top of each other)"""
    fe = e + phrase_fade_end(e)
    later = [p[0] for p in PHRASES if p[0] > l + 1e-6]
    if later and later[0] - 0.04 < fe:
        fe = later[0] - 0.04
        return min(e, fe - 0.12), fe
    return e, fe


def phrase_fade_end(end):
    nxt = [p['at'] for p in PAUSES if p['at'] >= end - 1e-6]
    return min(0.40, (nxt[0] - end) if nxt else 0.40)


def place(layout, y0, y1):
    """-> [(word, size, base_y)] inside the picture rows y0..y1"""
    bh = y1 - y0
    cy = (y0 + y1) / 2
    if layout == 'line':
        size = min(0.90 * W / WL1['LOVE ME'], 0.42 * bh / CAP1)
        return [('LOVE ME', size, cy + CAP1 * size / 2)]
    gap = 0.07 * bh
    cap = min(0.33 * bh, 0.86 * W / WL1['LOVE'] * CAP1)
    size = cap / CAP1
    top = cy - (2 * cap + gap) / 2
    return [('LOVE', size, top + cap), ('ME', size * 1.10, top + 2 * cap + gap + 0.10 * cap)]


def sung(t, ctx):
    back = np.zeros((H, W), np.float32)
    front = np.zeros((H, W), np.float32)
    y0, y1 = region_box(ctx['region'])
    for (l, m, e, lay) in PHRASES:
        fs, fe = phrase_window(l, e)
        if t < l - 0.08 or t > fe:
            continue
        out = 1 - K.smooth((t - fs) / max(fe - fs, 1e-3)) if t > fs else 1.0
        u = (t - l) / max(0.5, fe - l)
        drift = 1 + 0.03 * K.smooth(u)                     # very slow settle, no jumps
        rows = place(lay, y0, y1)
        if lay == 'line':
            # one line: LOVE on "love", ME on "me" (each letter group fades in place)
            word_, size, base = rows[0]
            gs = K.layout(word_, F, size * drift, W / 2, base + (drift - 1) * 0.5 * CAP1 * size)
            for j, g in enumerate(gs):
                on = l if j < 4 else m
                k = K.smooth((t - on + 0.06) / 0.24)
                g['op'] = OP * k * out
                K.draw(back, g)
        else:
            for (word_, size, base), on in zip(rows, (l, m)):
                k = K.smooth((t - on + 0.06) / 0.24)
                for g in K.layout(word_, F, size * drift, W / 2, base, tracking=8):
                    g['op'] = OP * k * out
                    K.draw(back, g)
    if ctx['region'] is not None:
        back *= ctx['region']
    return back, front


# stable occlusion: dilated, softened, held for a few frames so a mask drop-out never puts letters in front
_orig_composite = K.composite
_occ = {'prev': None}


def stable_composite(x, back, front, mask, tint, **kw):
    if mask is not None:
        m = cv2.dilate(mask, np.ones((9, 9), np.uint8))
        m = cv2.GaussianBlur(m, (0, 0), 3)
        p = _occ['prev']
        if p is not None and p.shape == m.shape:
            m = np.maximum(m, p * 0.72)
        _occ['prev'] = m
        mask = m
    kw.setdefault('glow', 0.28)
    kw.setdefault('occlusion', OCCLUSION)
    return _orig_composite(x, back, front, mask, tint, **kw)


K.composite = stable_composite


# ---------------------------------------------------------------- sequence
def build_seq():
    head = [
        dict(t=[0.23, 1.40], kind='ext', ex='E3', lt0=0.0, trans='flash'),
        dict(t=[1.40, 2.53], kind='band', v=V('g1', cx=0.50, cy=0.45, z=[1.04, 1.10])),
        dict(t=[2.53, 3.88], kind='band', v=V('g2', cx=0.50, cy=0.45, z=[1.12, 1.05])),
        dict(t=[4.30, 5.50], kind='band', v=V('g3', cx=0.62, cy=0.42, z=[1.06, 1.14])),
        dict(t=[5.50, 6.34], kind='band', v=V('g4', cx=0.62, cy=0.42, z=[1.14, 1.18])),
        dict(t=[6.34, 7.89], kind='band', v=V('g5', cx=0.50, cy=0.45, z=[1.00, 1.08]), trans='dissolve:0.20'),
        dict(t=[7.89, 9.08], kind='band', v=V('g6', cx=0.45, cy=0.42, z=[1.35, 1.45]), trans='dissolve:0.20'),
        dict(t=[9.08, 9.80], kind='band', v=V('s6', cx=0.55, cy=0.45, z=[1.05, 1.10], zoom_end=(9.40, 1.22)),
             band_h=lambda t: BAND_H + (H - BAND_H) * K.ease_in((t - 9.40) / 0.40)),
    ]
    rest = [copy.copy(it) for it in V4.SEQ_B if it['t'][0] >= 10.20]
    for it in rest:
        it.pop('title', None)
        it.pop('mb', None)
        if 'v' in it:
            v = dict(it['v'])
            v.pop('pulse', None)
            if v.get('shake'):
                v['shake'] = 4
            it['v'] = v
        if it['kind'] != 'ext':
            it['typo'] = sung
            it['occ'] = 'person'
    for it in head[1:]:
        it['typo'] = sung
        it['occ'] = 'person'
    return head + rest


NOTEXT = '--notext' in sys.argv
EXT_SHOT = dict(E3=V('f3', cx=0.52, cy=0.50, z=[1.00, 1.06]), E2=V('f2', cx=0.50, cy=0.45, z=[1.00, 1.05]),
                E1=V('f1', cx=0.40, cy=0.50, z=[1.06, 1.00]))


def strip_text(seq):
    """the same edit without any LOVE ME lettering: no typography, element compositions as plain shots"""
    out = []
    for it in seq:
        it = dict(it)
        if it['kind'] == 'ext':
            it = dict(t=it['t'], kind='band', v=EXT_SHOT[it['ex']], trans=it.get('trans', 'cut'))
        for k in ('typo', 'occ', 'shine'):
            it.pop(k, None)
        out.append(it)
    return out


V4.SEQS['F'] = strip_text(build_seq()) if NOTEXT else build_seq()
V4.SEQS['D'] = [dict(t=list(SH[f'd{k}']['out']), kind='band',
                     v=V(f'd{k}', cx=0.62 if p['src'] < 100 else 0.5, cy=0.42,
                         z=[1.08, 1.14] if p['src'] < 100 else [1.0, 1.05]))
                for k, p in enumerate(PAUSES)]


class Final:
    def __init__(self, source, cache):
        self.song = V4.Renderer('F', source, cache)
        self.dlg = V4.Renderer('D', source, cache)

    def frame(self, T):
        for kind, o0, o1, ref in TL:
            if o0 - 1e-9 <= T < o1 or (kind == 'song' and o1 == TOTAL and T >= o0):
                if kind == 'song':
                    return self.song.frame_at(ref + (T - o0))
                p = PAUSES[ref]
                tl = T - o0
                fr = self.dlg.frame_at(SH[f'd{ref}']['out'][0] + tl).astype(np.float32)
                a = K.smooth((p['dur'] - tl) / 0.10)
                if p['dip']:
                    a = min(a, K.smooth(tl / 0.12))
                return (fr * a + 0.5).astype(np.uint8)
        return np.zeros((H, W, 3), np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', required=True)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--out')
    ap.add_argument('--master', action='store_true')
    ap.add_argument('--notext', action='store_true', help='no LOVE ME lettering at all')
    ap.add_argument('--stills')
    ap.add_argument('--stilldir', default='.')
    a = ap.parse_args()
    f = Final(a.source, a.cache)
    print('timeline', [(k, round(o0, 2), round(o1, 2), r) for k, o0, o1, r in TL], 'total', round(TOTAL, 2),
          file=sys.stderr)
    if a.stills:
        os.makedirs(a.stilldir, exist_ok=True)
        for s in a.stills.split(','):
            cv2.imwrite(os.path.join(a.stilldir, f'F_{float(s):06.2f}.png'), f.frame(float(s)))
    if a.out:
        n = int(round(TOTAL * FPS))
        enc = ['-crf', '6'] if a.master else ['-b:v', '25M', '-maxrate', '30M', '-bufsize', '50M']
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-profile:v', 'high',
                              *enc, '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                              '-colorspace', 'bt709', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(f.frame(i / FPS).tobytes())
            if i % 120 == 0:
                print(f'frame {i}/{n}', file=sys.stderr, flush=True)
        p.stdin.close()
        p.wait()


if __name__ == '__main__':
    main()
