#!/usr/bin/env python3
"""Sound for render_v6: the song (File 2) PAUSES after a sung "love me", the original English line of
File 1 plays in the pause (the same File-1 window the picture shows, real time = lip sync), then the song
goes on exactly where it stopped. A short reverb tail of the music rings into each pause.
Two-pass loudnorm -14 LUFS / -1.5 dBTP, 48 kHz.

Usage: audio_v6.py --source FILE1 --soundtrack FILE2 --out mix.wav
"""
import argparse, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_v6 import PAUSES, TL, TOTAL

MUSIC_END = 24.95
ap = argparse.ArgumentParser()
ap.add_argument('--source', required=True)
ap.add_argument('--soundtrack', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--nomusic', action='store_true', help='only the original lines, no song')
a = ap.parse_args()


def mvol(s0):
    """music level as a function of song time (t = segment-local)"""
    return (f"if(lt(t+{s0},9.9),0.70,if(lt(t+{s0},10.2),0.70+(t+{s0}-9.9)/0.3*0.30,"
            f"if(lt(t+{s0},22.2),1.0,0.85)))")


LUFS = -16 if a.nomusic else -14
fc, mix = [], []
for n, (kind, o0, o1, ref) in enumerate(TL):
    ms = int(round(o0 * 1000))
    if kind == 'song' and not a.nomusic:
        s0 = ref
        s1 = min(MUSIC_END, ref + (o1 - o0))
        if s1 <= s0:
            continue
        d = s1 - s0
        fin = 0.015 if s0 > 0 else 0.05
        fc.append(f"[1:a]aresample=48000,atrim={s0}:{s1},asetpts=PTS-STARTPTS,volume='{mvol(s0)}':eval=frame,"
                  f"afade=t=in:d={fin},afade=t=out:st={d - 0.06}:d=0.06,adelay={ms}|{ms},apad=whole_dur={TOTAL}[m{n}]")
        mix.append(f'[m{n}]')
        # reverb tail of the last moment before a pause (or the end of the music)
        tail_len = 0.35
        echo = "aecho=0.8:0.85:120|260|430|650:0.40|0.30|0.22|0.15"
        ts = int(round((o0 + d - tail_len) * 1000))
        fc.append(f"[1:a]aresample=48000,atrim={s1 - tail_len}:{s1},asetpts=PTS-STARTPTS,{echo},"
                  f"volume=0.42,apad=whole_dur=3,afade=t=in:d=0.25,afade=t=out:st=0.4:d=1.6,"
                  f"adelay={ts}|{ts},apad=whole_dur={TOTAL}[r{n}]")
        mix.append(f'[r{n}]')
    elif kind == 'gap':
        p = PAUSES[ref]
        d = p['dur']
        fc.append(f"[0:a]aresample=48000,atrim={p['src']}:{p['src'] + d},asetpts=PTS-STARTPTS,highpass=f=80,"
                  f"volume=1.7,afade=t=in:d=0.06,afade=t=out:st={d - 0.10}:d=0.10,"
                  f"adelay={ms}|{ms},apad=whole_dur={TOTAL}[d{n}]")
        mix.append(f'[d{n}]')
fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,atrim=0:{TOTAL},"
          f"afade=t=out:st={TOTAL - 1.6}:d=1.6[pre]")
graph = ';'.join(fc)
base = ['ffmpeg', '-v', 'error', '-y', '-i', a.source, '-i', a.soundtrack]
r = subprocess.run([x if x != 'error' else 'info' for x in base] + ['-filter_complex',
                   graph + f';[pre]loudnorm=I={LUFS}:TP=-1.5:LRA=11:print_format=json[o]', '-map', '[o]', '-f', 'null', '-'],
                   capture_output=True, text=True)
if r.returncode:
    raise SystemExit(r.stderr[-2000:])
js = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
ln = (f"loudnorm=I={LUFS}:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
      f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
subprocess.run(base + ['-filter_complex', graph + f';[pre]{ln},aresample=48000[o]', '-map', '[o]',
                       '-ar', '48000', '-c:a', 'pcm_s24le', a.out], check=True)
print('measured', js['input_i'], 'LUFS, total', round(TOTAL, 2), 's ->', a.out)
