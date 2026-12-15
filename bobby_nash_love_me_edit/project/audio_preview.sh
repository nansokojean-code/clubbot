#!/bin/sh
# Preview sound: soundtrack only (file 2), 0-13.2 s + 0.3 s silence + 22.22-24.95 s with reverb tail.
# No dialogue: file 1 only has an English track and English dialogue must not be used as a replacement.
SND="$1"; OUT="$2"
ffmpeg -v error -y -i "$SND" -filter_complex "\
[0:a]aresample=48000,atrim=0:13.2,asetpts=PTS-STARTPTS,volume='if(lt(t,9.9),0.62,if(lt(t,10.2),0.62+(t-9.9)/0.3*0.38,1))':eval=frame,afade=t=in:d=0.05,afade=t=out:st=13.0:d=0.2[a];\
anullsrc=r=48000:cl=stereo,atrim=0:0.3[g];\
[0:a]aresample=48000,atrim=22.22:24.95,asetpts=PTS-STARTPTS,volume=0.82,afade=t=in:d=0.03,afade=t=out:st=2.61:d=0.12,apad=whole_dur=6.18[b0];\
[0:a]aresample=48000,atrim=24.15:24.95,asetpts=PTS-STARTPTS,aecho=0.8:0.88:140|290|470|720|1050:0.42|0.33|0.25|0.18|0.12,afade=t=in:d=0.6,volume=0.5,apad=whole_dur=4,adelay=1930|1930,afade=t=out:st=3.5:d=2.4,apad=whole_dur=6.18,atrim=0:6.18[t];\
[b0][t]amix=inputs=2:normalize=0,atrim=0:6.18[b];\
[a][g][b]concat=n=3:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o]" -map "[o]" -c:a pcm_s24le "$OUT"
