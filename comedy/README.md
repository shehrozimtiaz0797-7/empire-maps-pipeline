# Empire Comedy (map + stickman skit Shorts)

Owner approved a test on 17 Dec 2026 ("hn ok"): 3 a week (Tue, Thu, Sat) in the 22:50 MY slot (public 05:00 MY),
replacing that day's map Short, for 2 weeks. Compare views at 48 h with the map Shorts (~400 median) before scaling.
Owner 17 Dec: no @handle watermark in these videos.

- `queue/NNN_name.json`: one Short each, made in file order, skipped once its `id` is in history.json.
- `make.py spec out.mp4`: map scenes (historical-basemaps `world_<year>`, empires must exist by NAME) + stickman skits
  (engine/ = the stickman-comedy-skit-video engine, free Edge voices) in front of the map, joined. `--still SEG T out.png` = one frame.
- `next.py`: which spec is due in this run. `upload.js`: uploads with the channel token and appends history.json.

Spec: map {year, bbox [lon0, lon1, lat0, lat1], empires [{name, color, label, sub, at}]}, cities {Name: [lon, lat]},
segments: roads (from[] -> to, extra, focus, stamp[2]), march (path, from_city, to_city, focus, zoom, stamp[2]), skit (engine JSON).
Keep 25-35 s. Real map + real dated facts only (the joke is the skit), original jokes, no real modern people, no copyrighted music.
