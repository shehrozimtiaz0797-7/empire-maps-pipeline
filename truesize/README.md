# TRUE SIZE Shorts (Empire Maps)

Added 18 Dec 2026 (owner: "empire map par b focus karo ... mujh views sy mtlb hai"). The map formats that made the channel
(rise / fall / famous versus) are used up, so this is a new evergreen map format: drag a country across the Mercator map
and show its real size. One a day in the 12:50 MY run (04:50 UTC, goes public at once: late-Nov Shorts at ~05:00 UTC got 500-880).

- `queue/NNN_*.json`: one Short each (made in file order, skipped once its `id` is in history.json).
- `make.py spec out.mp4` (`--still ITEM KIND out.png`, `FAKE_TTS=1` for offline stills). Shapes from data/hb_world_2010.geojson.
- Moving a country keeps its real east-west size at the new latitude, so it shrinks toward the equator and grows toward the poles.
- Areas and widths in the narration are official figures written in the spec by hand. Check every new number before queueing.
- `next.py` (which spec is due), `upload.js` (upload + history). Narration: free Edge voice. Music: epic.py (synth, no copyright).
