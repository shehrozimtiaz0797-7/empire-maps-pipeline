# ENGRAVING Shorts (Empire Maps)

Owner Shehroz, 25 Dec 2026, after the Poland sample: "perfect yar ye bhot achi hai ye use karo ab sy aj sy he".
An old copperplate map engraves itself; borders are cut with a burin and washes of colour bloom when land changes hands.
One a day in the 12:50 MY run (public 7 PM MY); it replaced TRUE SIZE there. If it fails, the slot falls back to the old formats.
No keys needed: free Edge voice, music and sounds made in code, borders from historical-basemaps (GPL-3.0, credit in every description).

- `queue/NNN_*.json`: one Short each, made in file order, skipped once its `id` is in history.json.
- `python make.py spec.json out.mp4` makes it. `--stills 1,5,9 folder` draws check pictures. `FAKE_TTS=1` works without internet voice.
- `geo.py` map shapes, `engine.html` the drawing, `render.mjs` frames to video, `common.py` voice, captions and sound, `next.py` which spec is due, `upload.js` upload + history.
- `films/poland/` is the first, hand-made film (its own page). New Shorts only need a queue spec.

## Spec
Copy queue/002_*.json. Fields:
- `id` "engraving_<name>", `title` (under 70 characters, ends " #shorts"), `description` (facts, border credit, "Narration: AI voice.", hashtags), `tags`.
- `hero`: `label` (short, capitals) and `names` (exact NAME values in the map files; topics.json has checked names and years).
- `hook`: "erase" (the state is rubbed out in the first seconds: for lost states) or "grow" (it floods the map: for rising ones). `hook_map`: the map year shown in the hook (usually the peak).
- `beats`: 7-9 lines. Beat 1 is the hook (no `map`), beat 2 must have the first `map`, the last beat is a question. 85-115 words in all, 30-50 s.
  - `say`: one short sentence (max 18 words). Write numbers as digits.
  - `map`: map year (only years that exist in historical-basemaps). `hit`: the spoken word on which the map changes. `year` and `sub`: the box at the top (sub in capitals, max 26 letters).
  - `year` is the real year of the event; it may differ from `map` only when the map file is the closest one after the event.
  - `cities`: [{n, lon, lat, word}]; `notes`: [{text, lon, lat, word}] handwritten word on the map; `sheet`: {title, date} a sealed document; `spin`: [from, to] running years; `erase`: word on which the state is rubbed out; `strike`: word on which its name is crossed out; `mood`: "tense" | "quiet" | "major".
- `hero.labels` {"1920": "AUSTRIA"} renames the hero on one map; `zoom_max` (1.0-2.3) keeps the view wide when the state shrinks.
- `names_show`: {"exact map name": "SHORT LABEL"} for 3-6 neighbours. `center` [lon, lat] and `width_km` only when the automatic view is bad. `clip` [lon0, lat0, lon1, lat1] for overseas empires. `note`: small line near the end when an outline is approximate.

## Rules
Every date and claim checked with 2 sources. No current conflicts or politics, no tragedies as bait, no misleading titles, no stamps of real brands. Look at stills before queueing.
