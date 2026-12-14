# 9-1-1 – Bobby Nash | LOVE ME Cinematic Edit – Schnittliste & Projektdoku

Finales Video: `export/bobby_nash_love_me_edit.mp4` (1080×1920, 9:16, 60 fps, H.264 High, 25 Mbit/s, Rec.709, AAC 48 kHz, 28,4 s)

## 1. Zuordnung der drei Dateien

| Datei | Inhalt (geprüft) | Funktion im Edit |
|---|---|---|
| 1 – `df4f14b3-copy_…mp4` | 2:50,9 min, 1280×592 (aktive Fläche 1050×592, seitlich schwarze Balken), 30 fps. 0:00–1:37 Labor-Einsatz (Atemschutz, Bobby hinter der Scheibe, Schutzanzug, Jacke „NASH“), 1:38–2:50 Beerdigung | **einzige Bildquelle** |
| 2 – `c958d969-v1204…mp4` | 29,0 s; selbst ein LOVE-Edit (Michael Jackson) mit TikTok-Endkarte. Musik bis 24,95 s, danach Klick + TikTok-Outro-Ton | **nur Tonspur**, 0–24,95 s; Outro-Ton abgeschnitten, kein Bild verwendet |
| 3 – `db222a55-v2402…mp4` | 32,9 s, 1024×576 (16:9), Avengers: Doomsday / Doctor Doom LOVE-ME-Edit | **nur Stilreferenz**, kein Bild/Ton verwendet |

## 2. Analyse der Referenz (Datei 3) und Umsetzung

| Merkmal in der Referenz | Umsetzung im Bobby-Edit |
|---|---|
| „LOVE“ riesig, sehr fette, breite Groteskschrift, Verlauf kühles Weiß → Türkisgrau, ca. 65–80 % deckend, leichter Glow, keine Kontur | Montserrat Black (freie Entsprechung, Arial Black ist nicht frei verfügbar), Verlauf #F2F8FA → #96BAC4, Deckkraft 70 % (Transparenz 30 %), Glow |
| LOVE liegt **hinter** der Figur (Doom verdeckt das „O“) | Personenmaske pro Frame (MediaPipe-Segmentierung), LOVE liegt hinter Bobby/Buck, 12 % scheinen durch |
| LOVE unterhalb der Bildmitte, mittig, wird von Einblendung zu Einblendung größer | y = 60 % / 58 % / 60 %, Breite 84 % → 94 % → 102 % der Bildbreite (darf leicht anschneiden, verschwindet nie) |
| Drei LOVE-Einblendungen, getrennt durch harte Schwarzbilder auf den Phrasengrenzen | Schwarz bei 3,95–4,30 / 6,90–7,27 / 9,80–10,20 s |
| „ME“ als vertikal gestreckter Riesenschriftzug genau auf dem Drop | „ME“ 1,9× vertikal gestreckt bei 10,20 s mit Flash, Zoom-Punch, Shake, Chromatic Aberration |
| Text blendet mit Unschärfe + leichtem Zoom ein, pulsiert auf Beats | 0,4 s Fade-in, Blur 10 px → 0, Zoom 112 % → 100 %, auf jedem Beat +22 % Deckkraft und +2 % Größe, dann zurück |
| Kleine Texte: weiß, fett, Wort für Wort aufbauend, weicher Schatten | Wort-für-Wort-Aufbau mit Pop-in; **Position laut deiner Vorgabe 78 % Bildhöhe** (Referenz: Bildmitte), 54 px, Hervorhebung 66 px in #C41E3A |
| Look: gedrückte Schwarztöne, warme Spitzlichter, kühle Schatten, Glow, Korn | Grundlook nach deinen Werten (s. u.), Glow nur aus Lichtern, Korn über alles inkl. Text |
| Schnitte auf Beats, Flash-Übergänge, Schwarzbilder | Alle Schnitte auf Beats/Phrasen des Soundtracks (Beat-Raster s. Abschnitt 4) |

## 3. Abgleich mit dem gewünschten Ablauf – was im Material **fehlt** bzw. unsicher ist

- **Rückblenden** (Bobby & Athena, Bobby mit Familie, glückliche Momente) sind in Datei 1 **nicht enthalten** → Phase 3 besteht aus der Trauer der Familie und der 118 bei der Beerdigung. Daher wurde auch kein wärmerer Rückblenden-Look verwendet.
- **Athena vor der Beerdigung** (Krankenhaus/Tod) ist **nicht enthalten**; Athena erscheint erst ab 1:39 (Kirche).
- **Bobbys Tod selbst** ist nicht eindeutig im Material. Der Mann, der bei 1:28 zusammenbricht, ist im Bild nicht sicher identifizierbar (wird nicht als Bobby behauptet).
- **Gemeinsames Bild Bobby + Buck**: Es gibt nur Gegenschnitte durch die Scheibe; ein 9:16-Ausschnitt mit beiden im Bild ist nicht möglich (Abstand im Bild zu groß). Phase 1 arbeitet deshalb mit Schuss/Gegenschuss.
- **Buck hinter der Atemschutzmaske**: Im Material ist die Person mit Maske nicht eindeutig zu erkennen; als „vermutlich Buck“ gekennzeichnet.
- **Folgen-Zuordnung**: Das Material ist eine durchgehende Datei ohne Folgenangabe. Inhaltlich passt 0:00–1:37 zum Labor-Einsatz (S8E15 „Lab Rats“) und 1:38–2:50 zur Beerdigung (S8E16 „The Last Alarm“). Diese Zuordnung stammt nicht aus der Datei selbst; die Zeitangaben unten beziehen sich daher immer auf **Datei 1**.
- **Dialog-Untertitel**: Eine wortgetreue Transkription war hier nicht möglich (Whisper-Modell nicht ladbar, lokale Erkennung unbrauchbar). Damit nichts erfunden wird, gibt es **keine Dialog-Untertitel**. Der Originalton ist an den wichtigen Stellen hörbar. Die zwei kleinen Texte sind keine Zitate: „THE LAST ALARM“ (Folgentitel) und „CAPTAIN BOBBY NASH“.

## 4. Musik & Beat-Synchronisation (Datei 2)

Tempo ≈ 103 BPM (Beat ≈ 0,59 s), Akzente/Phrasen alle ~3 s: **0,23 · 1,40 · 4,30 · 7,27 · 10,20 (Drop) · 13,20 · 16,20 · 19,25 · 22,22**, Musikende 24,95 s.

| Abschnitt | Musik | Bild |
|---|---|---|
| 0,00–10,20 Phase 1 Abschied | Intro-Schläge, ruhig; Musik −4 dB, Originalton von Bobby/Buck hörbar (−3 bis −8 dB) | LOVE ×3, Schwarzbilder auf Phrasengrenzen |
| 10,20–15,05 Phase 2 Höhepunkt | Drop, volle Lautstärke, kein Dialog | ME, Beat-Cuts alle ~0,6 s, Shake, Zoom-Pulse, Zeitlupen |
| 15,05–22,22 Übergang + Phase 3 Trauer | voll, ruhig getragen | Light Flash in Athenas Silhouette, längere Einstellungen, Zoom-outs, Cross Dissolves; Originalton leise (−12 dB) |
| 22,22–24,95 Phase 4 Beerdigung | Musik −1,7 dB zurückgenommen | Schnitte auf jedem Beat, THE LAST ALARM |
| 24,95–28,40 Ende | Musik endet, Hall klingt 2,5 s aus, Originalton −14 dB, Fade-out | Porträt von Bobby, Zoom-out, Abdunkeln, LOVE ME, CAPTAIN BOBBY NASH |

Gesamtpegel: −14 LUFS (TikTok-Norm), True Peak −1,5 dBTP, keine abrupten Sprünge (Rampe 9,9–10,2 s).

## 5. Farbkorrektur (Ausgangswerte umgesetzt, pro Clip feinjustiert)

Grundlook: Exposure −0,15, Contrast +28 (Pivot tief, da Material sehr dunkel), Saturation −18, Highlights −35 (Roll-off), Shadows −18, kühle Temperatur (B +3,5 %, R −3,5 %), Tint leicht magenta (G −1,2 %), Sharpen +20 (Unsharp), Fade +5 (Schwarz auf 3 %), Vignette +22, Grain +15 (luminanzabhängig), Glow aus Lichtern.
Varianten: *kühl/dunkel* (Bobbys letzte Szenen), *Beerdigung*, *Finale* (am kühlsten). „EV“ in der Tabelle = Ausgleich pro Clip, damit Gesichter erkennbar bleiben.

## 6. Schnittliste Clip für Clip

Ausschnitt x/y = Bildmittelpunkt des 9:16-Fensters als Anteil der aktiven Bildfläche von Datei 1. Zoom 1,00 = volle Bildhöhe. Alle Clips werden per Bewegungsinterpolation auf echte 60 fps gebracht.

| # | Phase | Edit (s) | Dauer | Quelle Datei 1 (Ein–Aus) | Szene | Ausschnitt / Zoom | Speed | Look | Effekte / Übergang rein | Text | Originalton |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0.23–1.40 | 1.17 s | 0:00.40–0:01.57 | Einsatz im Labor: Feuerwehrmann mit Atemschutz, Helm 118 (Person hinter Maske nicht eindeutig) | x=0.62, y=0.45; Zoom 1.10→1.18 | 1× | Grundlook, EV +0.25 | Light Flash (weißer Blitz, 0,1 s) | – | -8 dB |
| 2 | 1 | 1.40–3.27 | 1.87 s | 0:28.03–0:29.90 | Bobby ohne Maske hinter der Scheibe, spricht (Abschied) | x=0.67, y=0.45; Zoom 1.00→1.07 | 1× | Grundlook, EV +0.30 | harter Beat-Schnitt | LOVE (hinter der Person (Maske), Beat-Pulse 1.95, 2.53, 3.11, 3.72) | -3 dB |
| 3 | 1 | 3.27–3.95 | 0.68 s | 0:31.20–0:31.88 | Gegenueber mit Atemschutzmaske (vermutlich Buck) - Reaktion | x=0.45, y=0.45; Zoom 1.04→1.09 | 1× | Grundlook, EV +0.20 | harter Beat-Schnitt | LOVE (hinter der Person (Maske), Beat-Pulse 1.95, 2.53, 3.11, 3.72) | -6 dB |
| 4 | 1 | 4.30–5.55 | 1.25 s | 0:37.30–0:38.55 | Maske nah (vermutlich Buck), Licht im Visier | x=0.46, y=0.45; Zoom 1.00→1.06 | 1× | Grundlook, EV +0.20 | harter Beat-Schnitt | LOVE (hinter der Person (Maske), Beat-Pulse 4.92, 5.50, 6.08, 6.69) | -6 dB |
| 5 | 1 | 5.55–6.90 | 1.35 s | 0:40.60–0:41.95 | Bobby nah, Lichtreflexe der Maske in der Scheibe | x=0.62, y=0.45; Zoom 1.02→1.08 | 1× | Grundlook, EV +0.30 | harter Beat-Schnitt | LOVE (hinter der Person (Maske), Beat-Pulse 4.92, 5.50, 6.08, 6.69) | -4 dB |
| 6 | 1 | 7.27–8.74 | 1.47 s | 0:43.45–0:44.92 | Bobby noch einmal allein | x=0.56, y=0.45; Zoom 1.00→1.06 | 1× | Grundlook, EV +0.35 | harter Beat-Schnitt | LOVE (hinter der Person (Maske), Beat-Pulse 7.89, 8.50, 9.08, 9.68) | -4 dB |
| 7 | 1 | 8.74–9.80 | 1.06 s | 0:48.85–0:49.91 | Augen hinter der Maske (vermutlich Buck) | x=0.57, y=0.45; Zoom 1.02→1.10 | 1× | Grundlook, EV +0.20 | harter Beat-Schnitt | LOVE (hinter der Person (Maske), Beat-Pulse 7.89, 8.50, 9.08, 9.68) | -6 dB |
| 8 | 2 | 10.20–11.25 | 1.05 s | 1:15.55–1:16.60 | Bobby, Gesicht im Licht - letzte Entscheidung (ME) | x=0.62, y=0.42; Zoom 1.30→1.04 | 1× | Grundlook, EV +0.20 | Light Flash + schneller Zoom-in mit Motion Blur; Camera Shake 16 px (abklingend); Chromatic Aberration (Höhepunkt) | ME (vor dem Bild, Beat-Pulse 10.29, 10.89) | -10 dB |
| 9 | 2 | 11.25–11.85 | 0.60 s | 1:18.75–1:19.35 | Einsatzjacke mit Schriftzug NASH | x=0.48, y=0.4; Zoom 1.10→1.02 | 1× | Grundlook, EV +0.45 | Beat-Cut mit Zoom-Puls (+7 %) | – | stumm |
| 10 | 2 | 11.85–12.54 | 0.69 s | 1:24.00–1:24.69 | Person im Schutzanzug, Reaktion | x=0.49, y=0.45; Zoom 1.10→1.02 | 1× | Grundlook, EV +0.10 | Beat-Cut mit Zoom-Puls (+7 %) | – | stumm |
| 11 | 2 | 12.54–13.20 | 0.66 s | 1:28.25–1:28.91 | Mann bricht im Labor zusammen (Identitaet im Material nicht eindeutig) | x=0.67, y=0.4; Zoom 1.10→1.02 | 1× | kühl/dunkel, EV +0.65 | Beat-Cut mit Zoom-Puls (+7 %) | – | stumm |
| 12 | 2 | 13.20–14.35 | 1.15 s | 1:31.25–1:32.20 | Funkenflug, Feuerwehrmann kauert (Zeitlupe) | x=0.46, y=0.45; Zoom 1.18→1.04 | 0.83× | kühl/dunkel, EV +0.25 | Motion-Blur-Zoom-Übergang; Camera Shake 8 px (abklingend); Zeitlupe mit Bewegungsinterpolation | – | stumm |
| 13 | 2 | 14.35–15.05 | 0.70 s | 1:35.00–1:35.60 | Person im Schutzanzug schliesst die Augen (Zeitlupe) | x=0.46, y=0.45; Zoom 1.02→1.10 | 0.86× | kühl/dunkel, EV +0.05 | harter Beat-Schnitt; Zeitlupe mit Bewegungsinterpolation | – | stumm |
| 14 | 4 | 15.05–15.45 | 0.40 s | 1:38.40–1:38.80 | Kirche, Tuer oeffnet sich (Beerdigung, Ankunft) | x=0.50, y=0.5; Zoom 1.00→1.04 | 1× | kühl/dunkel, EV +0.10 | kurzer dunkler Übergang (0,24 s) | – | stumm |
| 15 | 4 | 15.45–16.20 | 0.75 s | 1:39.60–1:40.35 | Athena als Silhouette im hellen Kirchenportal | x=0.52, y=0.5; Zoom 1.08→1.02 | 1× | kühl/dunkel, EV +0.00 | Light Flash (weißer Blitz, 0,1 s) | – | stumm |
| 16 | 3 | 16.20–17.74 | 1.54 s | 1:44.00–1:45.54 | Athena mit Sonnenbrille - Trauer | x=0.60, y=0.42; Zoom 1.10→1.00 | 1× | kühl/dunkel, EV +0.55 | Cross Dissolve 0.30 s | – | -12 dB |
| 17 | 3 | 17.74–19.25 | 1.51 s | 1:49.30–1:50.81 | Buck in Uniform | x=0.62, y=0.42; Zoom 1.10→1.00 | 1× | kühl/dunkel, EV +0.10 | Cross Dissolve 0.25 s | – | -12 dB |
| 18 | 3 | 19.25–20.43 | 1.18 s | 1:54.40–1:55.58 | Eddie (Kollege der 118) | x=0.50, y=0.42; Zoom 1.08→1.00 | 1× | kühl/dunkel, EV +0.10 | Cross Dissolve 0.25 s | – | -12 dB |
| 19 | 3 | 20.43–21.64 | 1.21 s | 1:56.50–1:57.71 | Chimney | x=0.44, y=0.42; Zoom 1.08→1.00 | 1× | kühl/dunkel, EV +0.10 | Cross Dissolve 0.25 s | – | -12 dB |
| 20 | 3 | 21.64–22.22 | 0.58 s | 2:04.30–2:04.88 | Familie in der ersten Reihe: Athena, May, Harry | x=0.55, y=0.5; Zoom 1.06→1.00 | 1× | kühl/dunkel, EV +0.70 | Cross Dissolve 0.20 s | – | stumm |
| 21 | 4 | 22.22–22.80 | 0.58 s | 2:13.85–2:14.43 | Sarg wird die Treppe heruntergetragen | x=0.52, y=0.5; Zoom 1.04→1.00 | 1× | Beerdigung: kühl, entsättigt, EV +0.00 | kurzer dunkler Übergang (0,24 s) | Untertitel „THE“ ab 22.22s, y=78 % | stumm |
| 22 | 4 | 22.80–23.36 | 0.56 s | 2:25.50–2:26.06 | Die 118 salutiert | x=0.55, y=0.45; Zoom 1.04→1.00 | 1× | Beerdigung: kühl, entsättigt, EV +0.05 | Cross Dissolve 0.12 s | Untertitel „LAST“ ab 22.80s, y=78 % | stumm |
| 23 | 4 | 23.36–23.92 | 0.56 s | 2:34.00–2:34.56 | Bobbys Captain-Helm (118) wird abgelegt | x=0.33, y=0.45; Zoom 1.04→1.00 | 1× | Beerdigung: kühl, entsättigt, EV +0.00 | Cross Dissolve 0.12 s | Untertitel „ALARM“ (rot #C41E3A) ab 23.36s, y=78 % | stumm |
| 24 | 4 | 23.92–24.95 | 1.03 s | 2:36.40–2:37.22 | Athena bei der Beerdigung, nah (Zeitlupe) | x=0.32, y=0.42; Zoom 1.08→1.00 | 0.8× | Beerdigung: kühl, entsättigt, EV +0.00 | Cross Dissolve 0.12 s; Zeitlupe mit Bewegungsinterpolation | – | stumm |
| 25 | 4 | 24.95–28.40 | 3.45 s | 2:00.42–2:02.49 | Letztes Bild: Portraet von Bobby in Uniform am Altar (langsamer Zoom-out, Abblende) | x=0.82, y=0.36→0.44; Zoom 1.38→1.12 | 0.6× | Finale: am kühlsten/dunkelsten, EV +0.10 | Cross Dissolve 0.50 s; Zeitlupe mit Bewegungsinterpolation | LOVE ME (vor dem Bild, Beat-Pulse –)<br>Untertitel „CAPTAIN“ ab 26.00s, y=78 %<br>Untertitel „BOBBY“ ab 26.30s, y=78 %<br>Untertitel „NASH“ (rot #C41E3A) ab 26.60s, y=78 % | -14 dB |

Schwarzbilder (Referenz-Stil): 0,00–0,23 · 3,95–4,30 · 6,90–7,27 · 9,80–10,20 s.

## 7. Projektdateien

```
bobby_nash_love_me_edit/
├── export/bobby_nash_love_me_edit.mp4   finales Video
├── project/edl.json                     Schnittliste (maschinenlesbar, steuert Render + Audio)
├── project/render.py                    Bild: Crop, 60 fps, Grade, Zooms, Übergänge, Texte, Maske
├── project/audio.py                     Ton: Soundtrack-Schnitt, Originalton, Pegel, Loudness
├── project/SCHNITTLISTE.md              diese Doku
└── assets/                              Schriften (Montserrat, OFL) + Segmentierungsmodelle
```

Neu rendern (Originaldateien werden nur gelesen):
```
python3 project/render.py --source DATEI1.mp4 --cache /tmp/cache --out video_only.mp4
python3 project/audio.py  --source DATEI1.mp4 --soundtrack DATEI2.mp4 --out mix.wav
ffmpeg -i video_only.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -movflags +faststart export/bobby_nash_love_me_edit.mp4
```
Benötigt: ffmpeg, Python mit numpy, opencv-python-headless, pillow, mediapipe.
