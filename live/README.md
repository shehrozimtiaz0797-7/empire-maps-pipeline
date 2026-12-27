# Live quiz "Which empire is this?" (27 Dec 2026)
Owner: "hn start karo daily 12 ghanty hum live b kary gy sath". Runs on the owner's Windows computer, 11 h 45 min a day (YouTube may not save a stream over 12 h, and only saved streams count as watch hours).
- `empires.py` curated empires, right years, facts, years to skip because the border files are wrong there. `quiz.py` makes one 51.2 s clip per question (list / make / still).
- `.github/workflows/live-clips.yml` renders all clips and puts zips on the release `live-v1` + `packs.txt`. `live.ps1` (started by Start-Empire-Live.bat) downloads them, asks the stream key once on the owner's computer and plays them in a new random order.
- The clips are recorded: never add fake viewers, chat or scores. Never put the stream key in files, logs or chat.
- New clips: add empires, facts or a new question type, run the workflow with a new zip name and add it to packs.txt.
