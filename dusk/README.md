# Welcome to Duskville (YouTube @WelcomeToDuskville, id UCFkdD-_fozLVEzZ8ik7bzKw)
Started 2 Jan 2027. The owner approved the sample "The Midnight Call" ("perfect, this is how I want it") and asked for 4 videos a day: 7, 9, 11 AM, 9 PM Malaysia (23, 01, 03, 13 UTC).

One small town, always the same four people and the same house: **eli** (18, tells the story, yellow hoodie, plaster on his nose), **ruby** (his sister), **dad**, **mom** (smiles too much; something is wrong with her), and **man** (any neighbour: hat, moustache, grey suit). Every story is one strange RULE of the town, told by Eli in 40-55 seconds, and ends on a twist or an open, chilling last sentence.

## How a film is made
1. `stories/NNN-name.json` (see below) -> workflow **dusk-make.yml** (input story): voices, about 1,000 pictures in 16 jobs (Blender, 12 samples), sound, captions. Result: release `duskville-films`, NAME.mp4 and NAME.jpg (one picture per shot).
2. Somebody LOOKS at NAME.jpg and adds the name to `"ok"` in `state.json`. Nothing is uploaded without that.
3. **dusk-daily.yml** (3 times a day) uploads ok films as private with a publish time and starts the next film that is missing. `"start"` in state.json is the first publish time; without it nothing is uploaded.
4. TikTok: dusk-tiktok.yml in blocky-nightmares (Buffer). Facebook and Instagram: `xpost.py`, run in the Composio workbench.
About 300 runner minutes per film: never more than 9 lanes; one film at a time (the workflow queues).

## Story file
- `title` under 90 characters, one emoji, ends with ` #shorts`; `hook` one or two sentences for the description; `tags`.
- `lines`: `{"s": speaker, "t": text}`. Speakers: n (Eli tells), eli, ruby, dad, mom, man, call (Eli on the phone), behind (Ruby through a door), far (Walter, far away). 14-18 lines, 95-125 words, short simple English; the first line is the rule itself ("In this town, ...", "Every house here ..."). Words are counted from 0, split at spaces.
- `tension`: the line where the music turns dark. `sfx`: `[sound, line, word]`, word -1 = just before the line. Sounds: ring chime pick tick heart boom sting creak knock steps static wind click paper bell rise.
- `shots`: 21-26, each begins at a word: `"at": [line, word]` (optional `lead` seconds earlier). 1 to 3 seconds each.
  - `set`: living (opt color pink/green/gold/blue, fairy), bedroom, kitchen (opt plates: N or list = dinner table in front, chairs [[x, turn]], spot 0.7-1 = light when nobody is in the picture), hall (opt door true/"opens", glow, table false), clock, town (opt booth, dark, time [h, m]), booth, yard (opt lit [0,1]), road (opt sign "ROAD|CLOSED"), forest, basement (opt dark), classroom (opt board "text|text"), school. Or instead of set `thing`: photo {"who": "file.jpg"}, note "line|line", key, phone, calendar {month, days, ring, cross}, plates N or a list of 1 (food) / 0 (empty) with 1, 3, 4 or 5 plates, book "TITLE" (`lens` = zoom, 34-60).
  - `who`: list of `{"c": name, "at": [x, y], "turn": degrees, "face", "look", "pose", "hold", "do", "to": [x, y]}`; the first one is in focus (or `focus`). They look to the camera at y = -4; turn 180 = back to the camera. Two people need about 1.2 between them; someone behind another: y 1.5-2.4 and x -1.
    - face: neutral smile happy worried scared shock sad cry angry sly creepy serious think; a change: `"worried>scared@0.6"` (at 60 % of the shot). look: c l r u d, also with changes.
    - pose: stand phone front hips mouth point wave reach knock cheer hide (wave + `"mirror": true` = right hand). hold: ["cake","18"] ["photo",{"who":"file.jpg"}] ["note","text|text"] ["torch"] ["key"] ["box"] ["book","TITLE"]. do: nod no tremble bounce tilt down up lean turnhead turnback run.
  - `cam`: wide full medium close ecu with `angle`, `off`, `move` (in out left right still, snap + `snap` 0-1), or `{"p", "p2", "to", "to2", "lens", "f", "fo"}`. `light`: soft warm cool candle dark red (red only for the worst moments). `exposure`, `flicker`, `fx: "tremble"`, `phone: [x, y]` + `ring`.
- Photographs: add a shot with `file` and `text` to `pics/src.json` and run dusk-photo.yml.

## Look before you render
`pip install bpy==5.3.1`; `python3 fake.py stories/X.json /tmp/x.json`; `bash stills.sh stories/X.json /tmp/x.json out 270 6 0 1 2 ...` draws one small still per shot (about 20 s each). Open them: faces inside the picture, nobody inside a wall or another person, doors and signs readable, no empty dark picture, the picture shows what the words say.

## Rules
- Original stories, people and pictures only. Nobody else's story, voice or characters, no game or brand names (never "Roblox"), no known horror figures. Not "made for kids".
- No blood, weapons, dead bodies, self-harm, suicide, sex, romance with minors, real people, religion or politics. Nobody is hurt on screen; the fear comes from the idea.
- Every story another rule and another twist; list the old ones first. Mom's secret grows slowly: do not solve it.
- Never upload a film that nobody looked at. Never delete or change published videos.
