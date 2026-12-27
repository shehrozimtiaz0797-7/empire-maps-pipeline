# Empire Maps

Animated history-map YouTube Shorts, made and uploaded automatically every day.

- Script: Gemini writes one narration line per map year, then a second Gemini call fact-checks it.
- Map: borders from [historical-basemaps](https://github.com/aourednik/historical-basemaps) by André Ourednik (GPL-3.0), drawn with Pillow (`src/render.py`).
- Voice: Gemini TTS. Music: made by code (`src/music.py`).
- Upload: YouTube Data API (`src/youtube.js`).

Setup steps: see `START-HERE.txt`. Empires and years: `topics.json`.


## Empire War live (since 28 Dec 2026, replaces the quiz and paper styles)
- `live/war.py` + `live/war.c` make the wars (a simulation, 4-5 minutes each); `war-clips.yml` renders them and puts them on release `live-v3`. The commentary lines are in `live/war-voice.zip`.
- `live/war_live.py` runs on the server as service `empirewar` (set up by `live/server2.sh`). It sends only inside the slots of `live/plan.json`: 710 minutes, then a 10-minute break. `"stop": true` ends the live within about 7 minutes.
- The YouTube broadcast must exist before its slot starts and must use a stream key that is not being sent to at that time. Keys rotate a, b, c and exist only on the server.
- Since 28 Dec evening the server plays release `live-v4`: the same wars in the picture settings of the server's ffmpeg, and `card.zip` for the 12-second board after every war (`live/card.py`): who won, and the viewers who typed an empire in the chat (`now.js` writes `chat.json` on branch `now`, names and empire only, 45 minutes). Only real names. After new wars always run `war-boards.yml`. A new `program` number in `plan.json` restarts the server with the newest program (about 20 seconds off the air).
- New wars: run `war-clips.yml` with a higher `first` number. The server mixes them in while the live runs.
