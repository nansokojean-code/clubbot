# Vorschau v2 – Kinetic Typography (zur Freigabe)

Datei: `export/VORSCHAU_v2_kinetic_typography.mp4` – 1080×1920, 60 fps, H.264 ~25 Mbit/s, AAC 48 kHz, 19,7 s.
Inhalt: Anfang des Edits (0,00–13,20 s: Abschied + Drop), 0,3 s Schwarz, Ende (22,22–28,40 s: Beerdigung + Porträt).
Ton: nur Soundtrack (Datei 2). **Keine Dialoge**, weil Datei 1 nur eine englische Tonspur hat (Spracherkennung: Englisch, 98,7 %).

## Prinzipien aus der Referenz (Datei 3, Bild für Bild)
- Schrift setzt hart auf dem Beat ein (kein langsamer Fade), danach Puls auf jedem Schlag.
- Schrift ist an die Figur geheftet und bewegt sich mit (hier: Optical-Flow-Tracking).
- Schriftzug liegt in Perspektive im Raum, eingefärbt im Licht der Szene.
- Figur verdeckt Teile der Buchstaben; Text steht auf der freien Bildseite.

## Kompositionen in der Vorschau
| Zeit | Einstellung | Typografie-Idee | Ebene |
|---|---|---|---|
| 0,23–1,40 | Feuerwehrmann mit Maske (Helm 118) | L-O-V-E Buchstabe für Buchstabe, je ein riesiger Buchstabe pro Intro-Schlag, Wort schwenkt mit, schnappt am Ende zusammen | hinter der Person |
| 1,40–3,27 | Bobby hinter der Scheibe (Abschied) | LOVE in 3D-Perspektive auf Kragenhöhe, hinter Kopf/Gesicht, vor der Jacke (wie LOVE auf Dooms Brust), Licht-Reflex bei 2,53 | Kopfmaske |
| 3,27–3,95 | Maske (vermutl. Buck) | kleines LOVE direkt hinter dem Kopf | hinter dem Kopf |
| 4,30–5,55 | Maske nah | LOVE vor der Person, Buchstaben springen auf dem Beat auseinander | vorne |
| 5,55–6,90 | Bobby rechts im Bild | L/O/V/E gestapelt auf der freien linken Seite, jeder Buchstabe per Masken-Reveal aus einem Schlitz | vorne |
| 7,27–8,74 | Bobby allein | LOVE um 90° gedreht als Säule an der linken Kante, das E verschwindet hinter seinem Kopf | hinter der Person |
| 8,74–9,80 | Augen hinter der Maske | LOVE vorne, dann Kameraflug durch das „O“ ins Schwarz | vorne |
| 10,20–11,25 | Bobby im Licht (Drop) | riesiges, gestrecktes ME auf der freien Seite, E verschwindet hinter seinem Gesicht; Flash, Shake, Chromatic Aberration | Kopfmaske |
| 11,25–13,20 | NASH-Jacke, Schutzanzug, Zusammenbruch | einzelne Riesenbuchstaben über den Bildschirm verteilt, je einer pro Beat | vorne |
| 22,22–24,95 | Sarg, Salut, Helm, Athena | Untertitel THE LAST ALARM Wort für Wort (fett-kursiv, ALARM rot) | – |
| 24,95–28,40 | Bobbys Porträt | Bobby vor riesigem LOVE / ME, Buchstaben steigen gestaffelt auf, Licht-Reflex, Abblende; CAPTAIN BOBBY NASH | hinter der Person |

Zusätzlich je Einstellung: eigenes Grading, Tiefenunschärfe (Hintergrund weich, Person scharf) bei Nahaufnahmen,
echte Bewegungsunschärfe der Schrift (5 Zwischenbilder), Glow, Korn.

Code: `project/kinetic.py` (Typo-Engine), `project/render_v2.py` (Vorschau), `project/audio_preview.sh` (Ton).
