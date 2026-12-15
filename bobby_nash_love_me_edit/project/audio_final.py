#!/usr/bin/env python3
"""Final mix (variant B, full edit 0-28.4 s): soundtrack (File 2, music 0-24.95 s) + the original
ENGLISH dialogue of File 1, only lines verified word for word with whisper (word timestamps):

  File 1 28.70-30.20  "You're gonna be okay, Buck."              -> edit  2.07 s
  File 1 35.05-36.25  "They're gonna need you."                  -> edit  4.35 s
  File 1 39.38-40.55  "I love you, kid."                         -> edit  5.68 s
  File 1 119.75-122.35 "Captain Nash was more than a fireman."   -> edit 25.40 s

The music is ducked under every line, reverb tail at the end, two-pass loudnorm -14 LUFS / -1.5 dBTP, 48 kHz.
Usage: audio_final.py --source FILE1 --soundtrack FILE2 --out mix.wav
"""
import argparse, json, re, subprocess

END, TOTAL = 24.95, 28.40
LINES = [(28.70, 30.20, 2.07), (35.05, 36.25, 4.35), (39.38, 40.55, 5.68), (119.75, 122.35, 25.40)]
DUCK = 0.32

ap = argparse.ArgumentParser()
ap.add_argument('--source', required=True)
ap.add_argument('--soundtrack', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

# base level automation + ducking ramps (0.15 s) around each line
def duck_expr():
    e = "1"
    for s0, s1, at in LINES:
        d = s1 - s0
        a0, a1 = at - 0.15, at + d + 0.10
        e = (f"({e})*if(between(t,{a0},{a1}),{DUCK}+(1-{DUCK})*max(0,min(1,max(({at}-t)/0.15,(t-{at+d-0.05})/0.15))),1)")
    return e
base = "if(lt(t,9.9),0.62,if(lt(t,10.2),0.62+(t-9.9)/0.3*0.38,if(lt(t,22.2),1.0,0.82)))"
vol = f"({base})*({duck_expr()})"
fc = [
    f"[1:a]aresample=48000,atrim=0:{END},asetpts=PTS-STARTPTS,volume='{vol}':eval=frame,"
    f"afade=t=in:st=0:d=0.05,afade=t=out:st={END-0.12}:d=0.12,apad=whole_dur={TOTAL}[mus]",
    f"[1:a]aresample=48000,atrim={END-0.8}:{END},asetpts=PTS-STARTPTS,"
    f"aecho=0.8:0.88:140|290|470|720|1050:0.42|0.33|0.25|0.18|0.12,"
    f"afade=t=in:st=0:d=0.6,volume=0.45,apad=whole_dur=4,"
    f"adelay={int((END-0.8)*1000)}|{int((END-0.8)*1000)},afade=t=out:st={END+0.8}:d={TOTAL-END-1.0},"
    f"apad=whole_dur={TOTAL}[tail]",
]
mix = ['[mus]', '[tail]']
for k, (s0, s1, at) in enumerate(LINES):
    d = s1 - s0
    fc.append(f"[0:a]aresample=48000,atrim={s0}:{s1},asetpts=PTS-STARTPTS,highpass=f=90,"
              f"afade=t=in:d=0.04,afade=t=out:st={d-0.06}:d=0.06,volume=2.3,"
              f"aecho=0.8:0.5:60|110:0.18|0.10,"
              f"adelay={int(at*1000)}|{int(at*1000)},apad=whole_dur={TOTAL}[d{k}]")
    mix.append(f'[d{k}]')
fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,"
          f"atrim=0:{TOTAL},afade=t=out:st={TOTAL-1.6}:d=1.6[pre]")
graph = ';'.join(fc)
base_cmd = ['ffmpeg', '-v', 'error', '-y', '-i', a.source, '-i', a.soundtrack]
r = subprocess.run([x if x != 'error' else 'info' for x in base_cmd] + ['-filter_complex',
                   graph + ';[pre]loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[o]', '-map', '[o]', '-f', 'null', '-'],
                   capture_output=True, text=True)
if r.returncode: raise SystemExit(r.stderr[-2000:])
js = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
      f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
subprocess.run(base_cmd + ['-filter_complex', graph + f';[pre]{ln},aresample=48000[o]', '-map', '[o]',
                           '-ar', '48000', '-c:a', 'pcm_s24le', a.out], check=True)
print('measured', js['input_i'], 'LUFS ->', a.out)
