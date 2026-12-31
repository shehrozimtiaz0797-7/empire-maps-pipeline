# Zikr Minute (@ZikrMinute, started 30 December 2026)

Four Shorts a day, Pakistan time 7 AM, 1 PM, 6 PM, 10 PM (UTC 02, 08, 13, 17). Each film: one zikr or dua, its source, "Mere saath parhiye", the meaning in Urdu.

- `items/*.txt`: the films, used once each, in order. `state.json`: which film went to which time. `skip` in state.json: names never to use.
- `check.py`: every Arabic line must stand letter by letter in the source it names. Run it after every change of the items; nothing is made from an item that fails.
- `voice.py`: Gemini voice Charon; Gemini listens to every line afterwards. No checked Arabic, no film.
- `examine.py` (31 Dec 2026, the owner wants not even a small mistake): the finished film is heard a second time, strictly, with a trap among the texts; no clear yes, no upload. Workflow "Zikr care": job `exam` (all films or named ones), `comments` (YouTube comments), `reply`, `hide` (a film with a PROVEN mistake becomes private; the owner allowed this on 31 Dec 2026, never deleted).
- `make.py`: the film. `scenes.py` + workflow "Zikr plates": the 3D scenes, rendered once (branch zikr-plates).
- `daily.py` + workflow "Zikr daily": fills the next 38 hours, private with a publish time. Small copies of the last films: branch zikr-see.

## Rules for new items
1. Only Quran, Sahih al-Bukhari, Sahih Muslim, or a hadith that the scholars listed in hadith-api grade sahih or hasan. Never a reward or number that the source does not state. No rulings, no disputes between groups, no politics.
2. Copy the Arabic from the source with all vowel marks; write Allah with the small alif as in batch-01. Lines of at most 36 letters. One or two lines: `times: 3`. Three or more: `times: 1`, the viewer repeats after each line.
3. `verify`: collection and running number of hadith-api (for Muslim that is not the printed number; the printed one goes into `source` and `hawala`), or `quran 2:201`.
4. Urdu that everybody understands, 2 to 5 intro lines, 1 to 4 meaning lines. Every film another topic and another hook. Comment word: something good to say (Ameen, SubhanAllah), never "write it or something bad happens".
5. Scenes: arch, arch-dawn, sea, palm, desert, lamps, mihrab, scale (second place only), beads in five colours (third place). Not the same set twice in a row.
6. Keep at least 20 unused items.
7. Easy ones only (owner, 31 Dec 2026: no film that cannot be read, no difficult words): well-known short zikr, tasbeeh, Darood Shareef, short duas; one or two short Arabic lines with words that ordinary people know (four only when each is a very short well-known kalima). Long or difficult duas stay in `skip`. Every vowel mark must be clearly readable on every screen; a film where it is not does not go up.
