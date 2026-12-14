#!/usr/bin/env python3
"""Audio mix: soundtrack (file 2, music only up to 24.95 s, TikTok outro sound cut off)
+ original 9-1-1 sound of the clips with a dlg level in edl.json, phase-dependent
music level, reverb tail at the end, two-pass loudness normalisation (-14 LUFS, -1.5 dBTP), 48 kHz.

Usage: audio.py --source FILE1 --soundtrack FILE2 --out mix.wav
"""
import argparse, json, os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
edl = json.load(open(os.path.join(HERE, 'edl.json')))
END = edl['music_end']
TOTAL = edl['total']

ap = argparse.ArgumentParser()
ap.add_argument('--source', required=True)
ap.add_argument('--soundtrack', required=True)
ap.add_argument('--out', required=True)
a = ap.parse_args()

# music level automation: quieter in phase 1 (dialogue audible), full from the drop at 10.2 s,
# slightly back during the funeral section
vol = ("if(lt(t,9.9),0.62,if(lt(t,10.2),0.62+(t-9.9)/0.3*0.38,"
       "if(lt(t,22.2),1.0,0.82)))")
fc = [
    f"[1:a]aresample=48000,atrim=0:{END},asetpts=PTS-STARTPTS,volume='{vol}':eval=frame,"
    f"afade=t=in:st=0:d=0.05,afade=t=out:st={END-0.12}:d=0.12,apad=whole_dur={TOTAL}[mus]",
    # reverb tail so the music rings out over the last picture instead of stopping dead
    f"[1:a]aresample=48000,atrim={END-0.8}:{END},asetpts=PTS-STARTPTS,"
    f"aecho=0.8:0.88:140|290|470|720|1050:0.42|0.33|0.25|0.18|0.12,"
    f"afade=t=in:st=0:d=0.6,volume=0.55,apad=whole_dur=4,"
    f"adelay={int((END-0.8)*1000)}|{int((END-0.8)*1000)},afade=t=out:st={END+0.8}:d={TOTAL-END-1.0},"
    f"apad=whole_dur={TOTAL}[tail]",
]
mix = ['[mus]', '[tail]']
for c in edl['clips']:
    if c.get('dlg') is None:
        continue
    o0, o1 = c['out']
    d = o1 - o0
    if c['speed'] != 1.0:   # slowed picture: use the real-time sound only for the final off-screen moment
        if c['id'] != 25:
            continue
    g = 10 ** (c['dlg'] / 20)
    lab = f"d{c['id']}"
    fd = min(0.04, d / 4)
    fc.append(f"[0:a]aresample=48000,atrim={c['src_in']}:{c['src_in']+d},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d={fd},afade=t=out:st={d-fd}:d={fd},volume={g:.3f},"
              f"adelay={int(o0*1000)}|{int(o0*1000)},apad=whole_dur={TOTAL}[{lab}]")
    mix.append(f'[{lab}]')
fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,"
          f"atrim=0:{TOTAL},afade=t=out:st={TOTAL-1.6}:d=1.6[pre]")
graph = ';'.join(fc)
base = ['ffmpeg', '-v', 'error', '-y', '-i', a.source, '-i', a.soundtrack]

# pass 1: measure
r = subprocess.run([x if x != 'error' else 'info' for x in base] + ['-filter_complex', graph + ';[pre]loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[o]',
                           '-map', '[o]', '-f', 'null', '-'], capture_output=True, text=True)
if r.returncode: raise SystemExit(r.stderr[-2000:])
js = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr, re.S).group(0))
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
      f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
subprocess.run(base + ['-filter_complex', graph + f';[pre]{ln},aresample=48000[o]', '-map', '[o]',
                       '-ar', '48000', '-c:a', 'pcm_s24le', a.out], check=True)
print('measured', js['input_i'], 'LUFS ->', a.out)
