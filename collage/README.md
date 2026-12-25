# COLLAGE Shorts (cut paper on an old map)

Owner approved this style on 26 Dec 2026 ("ye style and music aj sy upload hony chaye"). One a day in the 08:50 MY run (public 11 AM MY). A true story told on an engraved paper map: letter tiles, torn cards, halftone cutouts, red marker, wet paint spreading over a country. 38-55 seconds. If it fails, a normal map Short takes the slot.

- Slots (`next.py`): 7 AM = `world/` (a surprising question about today's world: "Which countries have no river?"), 11 AM = `queue/` (true map stories), 12 AM without comedy = whichever folder has 4 or more left.
- `queue/NNN_name.json`: one story each. `next.py` picks the first one whose id is not in `history.json`.
- `make.py`: voice, timing, camera, pictures, sound. `FAKE_TTS=1 python collage/make.py collage/queue/NNN.json /tmp/x/final.mp4 --stills` writes only `/tmp/x/sheet.jpg` (one picture per sentence). ALWAYS look at it before queueing. `--stills 6,12.5` = pictures at these seconds.
- `maps.py`: paints the paper maps. `cutouts.py`: the pictures. `../music/tunes.py`: 8 own tunes, a different one in every video (automatic).
- Needs: ffmpeg, fonts Abril Fatface, Anton, Special Elite, IM Fell English, Rye, Alfa Slab One; pip cairocffi opencv-python-headless scipy shapely edge-tts mido; apt fluidsynth fluid-soundfont-gm.

## A story file (copy 001-003)
`id` (collage_...), `title` (under 60 letters + emoji + #shorts), `description` (with sources), `tags`, `years`, `sheets`, `beats`.

**sheets**: `{name: {ext: [west, south, east, north], labels: [[lon, lat, text, size, letter gap, turn]], states: [{fills: [...], labels: [...]}, ...]}}`. States are the same map with other colours (before / after). fill = `{src: year on the historical map | "now" | "shape:file/key", names: [...], clip: [w, s, e, n], color: yellow|red|blue|green|purple|grey|dark}`. A wrong name stops with the list of names of that year. Options: `mountains`, `bold_rivers`, `rivers`, `dots` (tiny islands), `scale`, `center`, `par`. At most 3 sheets.

**beats** (10-13, 95-130 words in all, short plain sentences): `say`, `sheet` (a new sheet slides in when it changes; `cut: true` = slide in again), `state`, `cam: [{at, dur, to: [lon, lat, zoom]}]` (the point sits a bit above the middle of the screen; zoom 0.35 = continent, 1.2 = region; a new sheet needs one), `paint: {at, to: state, from: [lon, lat], dur, reach}`, `items`, `gap`.
`paint` can be a list, and a sheet can be painted again in later beats: 0 -> 1 -> 2 -> 3, so countries light up one after the other (see `world/`). Outside the sheet you see the desk: a whole-world sheet needs zoom about .18, a continent .25-.35, one country .4-.8 (always look). `line` with `blue: true` = water.
Mark one beat `drop: word` (big moment, music gets loud), sad beats `quiet: true`, the last beat `hit: word`.

**items**: `at` / `until` = a word of that sentence ("word#2" = second time), seconds, "start" or "end"; `hold: n` = stays n sentences longer. Place: `x, y` on the screen (1080x1920) or `ll: [lon, lat]` with `dx, dy`.
- `tiles` text, size, style dark|yellow: big numbers and 1-2 words. `card` text, size, style paper|yellow|black|red.
- `pic` + pic: hat ship fly bank treaty coins crown swords cannon castle helmet snow train gold nutmeg palace watch island skyline tap burger car; `s` size, `rot`, `move` sail|buzz|shake; treaty: `words`, `sign: word`; bank: `word`; coins: `coin`.
- `pin`, `ring` r, `cross` r, `line` pts, `arrow` pts bend, `names` list [[text, lon, lat]], `boom: true` = explosion sound.
Keep things between y 200 and 1300: captions sit at 1470. Something new every 2-3 seconds. In the first beat items with `at: 0` are there from the first frame.

## Rules
Every date, number and claim checked with 2 good sources. Say "about" when sources differ. No current wars or politics, no gore; deaths are told quietly. Never copy another channel's story, script or pictures; no photos of people, no logos. New picture needed: add a function to `cutouts.py` and look at it.
