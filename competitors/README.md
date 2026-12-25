# Competitor watcher
Owner, 26 Dec 2026: "competitor watcher b skill add karo nazar rakha karo".
- `channels.json`: who is watched, and for which of our channels. Keep 5-9 active channels for each. Remove one that has not posted for 45 days or changed its subject.
- `watch.py`: reads the public feeds 4 times a day (workflow competitors.yml) and writes branch **competitors**: `report.md` (hits per channel) and `data.json`.
- `ideas.md` (main): what we learn from it, written once a day by the scheduled task "Competitor watcher". The writers of all channels read it.
- A hit is measured against the usual views of its own channel, not raw views: a big channel gets millions for everything.
- Learn the topic, the question, the first second and the length. Never copy words, pictures, characters, music or a whole idea one to one. Check every fact again.
- Always look at WHAT the hit is. Example of 26 Dec: "Empires in Motion Maps" got 126 million views, but with an animal video, not with maps. So it is not on the list.
