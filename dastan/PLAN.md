# Dastan-e-Saltanat: daily episode plan and how-to

Channel: Dastan-e-Saltanat (YouTube account alias `dastan-e-saltanat`, channel UCWOjZUVmgUDPGxUzHAV0LRw).
One episode a day, **public at 8:07 PM Pakistan = 23:07 Malaysia = 15:07 UTC**. Urdu narration, 16:9, 3-4 min (~600-650 Urdu words).
Plus 2 vertical Shorts from each episode: public at 9:07 PM and 10:07 PM Pakistan (00:07 and 01:07 Malaysia, next calendar day there).
Owner: Shehroz (talk to him in Roman Urdu). Voice: Charon + dastan-go note (owner picked sample B on 12 Dec; set in workflow VOICE_STYLE=dastango).
Style model: the Facebook page Mapsnap (Ottoman series, 5-6 min episodes, big centre portrait pop-ups, sultan on the throne, siege rings of army tokens). Never use Empire Maps' upload or keys for this channel.

## Episodes (log: dastan/episodes_done.json)
Growth order (16 Dec, see "Growth notes" below): the most-searched moments first, then the story goes back in order.
1. ✅ Saltanat-e-Usmania ki shuruaat: 400 khaime se saltanat tak (Ertugrul, Usman, Bafeus 1302, Bursa 1326)
2. ✅ Orhan Ghazi: Iznik 1331, Izmit 1337, Europe mein pehla qadam (Cimpe/Gallipoli 1352-1354)
3. ✅ Sultan Mehmed Fateh: Fatah-e-Qustuntunia 1453 (21 saal ka sultan, Rumeli Hisar, khushki par kashtiyan, 29 May 1453)
4. Suleman Alishan (Qanuni): Mohacs 1526, Vienna ka muhasra 1529
5. Yavuz Selim: Chaldiran 1514, Marj Dabiq 1516, Misr 1517 (khilafat)
6. Murad I: Edirne, Yeniceri (Janissary) fauj, Kosovo ki jang 1389 (opening line: "1453 se pehle ki kahani...")
7. Bayezid Yildirim: Nicopolis 1396 aur Ankara 1402 (Timur se takkar)
8. Fetret ka daur (1402-1413): bhaiyon ki jang, Mehmed Celebi
9. Murad II: Varna 1444 (Fateh ke walid; bridge back to Ep 3)
10. Barbarossa aur Preveza 1538 (samundar ki saltanat)
11. Lepanto 1571
12. Vienna 1683: zawal ki shuruaat
13. Russia ke saath jangein aur Kucuk Kaynarca 1774
14. Tanzimat aur "Europe ka beemar aadmi"
15. Sultan Abdul Hameed II
16. Pehli jang-e-azeem aur Gallipoli 1915
17. Saltanat ka khatma 1922
Then Mughlia Saltanat (Babur, Panipat 1526 onwards). Follow this order unless the owner asks for a topic or a
Growth note below changes it. Each episode stands on its own (no "pichli qist dekhein" needed to follow it).

## Growth notes (daily growth task; newest first)
- 16 Dec 2026: Ep1 has 9 views after 4 days; a new channel gets found through search, and the early sultans
  (Usman, Orhan, Murad I) are rarely searched, while "Sultan Mehmed Fateh", "Qustuntunia ki fatah", "Suleman Alishan"
  and "Ertugrul" are what Urdu/Hindi viewers know from the dubbed Turkish dramas (Kurulus Osman, Mehmed: Fetihler
  Sultani) and already search for. So 1453 moves to Ep 3, Suleman to Ep 4, Selim to Ep 5; then back to Murad I.
  Judge on 19-20 Dec: Ep 3 views at 48 h vs Ep 1/2 at 48 h.
- Titles (from Ep 3): start with the famous name or event people type, then the hook, then the series name; keep under
  ~90 characters. Pattern: "<Famous name>: <event + year> | <short hook> | Usmani Saltanat Ep N". Example:
  "Sultan Mehmed Fateh: Qustuntunia Ki Fatah 1453 | 21 Saal Ka Sultan | Usmani Saltanat Ep 3". No claims the
  episode does not show. Put "Ottoman Empire" plus the English name (e.g. "Mehmed the Conqueror", "Fall of
  Constantinople 1453") in the tags and the first line of the description, since many viewers search in English.
- Thumbnail `thumb.lines`: 2 short lines, the first is the famous name or year ("1453", "FATEH"), the second the
  stake ("QUSTUNTUNIA KI FATAH"). Shorts titles: the most dramatic moment + the famous name, e.g. "Khushki Par
  Chalti Kashtiyan | Sultan Mehmed Fateh 1453". Keep legends marked (riwayat hai / kaha jata hai).

## How to make an episode
1. Write `dastan/stories/epNN_<slug>.json` (copy the shape of `ep01_usmani_shuruaat.json`):
   - `aspect: "16:9"`, `title`, `description` (Roman Urdu, end with the map credit line and hashtags), `tags`.
   - `region` {west, east, south, north, zoom}: must cover every camera view. Zoom 10 for ~12x9 degrees;
     use zoom 9 for bigger areas (Balkans + Anatolia). Height of a view = width_km * 9/16.
   - `lines`: Urdu script, one line per scene, ~600-650 words total (3-4 min). Line 1 is the HOOK: the most
     dramatic fact, said in the first 3 seconds (owner: "starting boring" is the worst problem).
     Write years as Urdu words. Legends must be marked ("riwayat hai", "kaha jata hai").
   - `scenes` (same count as lines): `map` (cam [[lat,lon,width_km],[lat,lon,width_km]], cam_start/cam_end,
     items: sprite/token/path with t 0..1 and optional id, territory {key:t}, territory_off, hide [ids],
     glow, title [line1,line2]) or `throne` (bg picture, tokens at stage positions, arrow, card).
     Scene 1 must show things from t=0 (sprites popping), never an empty map.
   - `territories`: {key: {year, names}} from historical-basemaps (data/world_YEAR.geojson NAME) or
     {poly: [[lat,lon],...]} hand-drawn (cut to land). Red [190,30,35] = enemy, blue [40,90,210] = Usmani.
   - `assets`: reuse names AND prompts from earlier stories when the same thing appears (cached, same look).
     New pictures: kind sprite (3D game object), portrait (head and shoulders), scene (full picture).
     Prompts: "no text, no letters" for scenes. Never a real actor's likeness.
   - `shorts`: [{"scenes": [i, j, k], "title": "Roman Urdu title"}, {...}]: two strong 3-scene moments
     (Short 1 usually the hook scenes 0-2). The workflow builds epNN_x_short1/2 from the episode by itself.
2. Commit it, then dispatch `.github/workflows/dastan-story.yml` with input `story=epNN_<slug>`.
   It takes ~25 min. Output: branch `out-epNN_x` (final.mp4, thumb.jpg, story.json, still_*.jpg, timing.json, assets/)
   (also copied to `dastan-out` = latest run). Then dispatch the same workflow with story=epNN_x_short1 and
   epNN_x_short2 (~8 min each; outputs on out-epNN_x_short1 / out-epNN_x_short2).
3. Check: fetch dastan-out (git fetch --depth 1 origin dastan-out) and look at the stills + a few frames
   (first 15 s especially). Fix and rebuild if a scene is empty, text overlaps, or a token is off screen.
4. Upload at 23:07 MY (see Upload below), then add the episode to dastan/episodes_done.json
   and tell the owner the link in Roman Urdu.

## Upload (Composio)
- Download final.mp4 from the dastan-out commit into the Composio workbench.
- YOUTUBE_MULTIPART_UPLOAD_VIDEO with account `dastan-e-saltanat`: title, description, tags from the story,
  categoryId "27", privacyStatus "public", videoFile = the workbench file (see the notes left by the first upload below).
- Never upload to any other channel. Never change privacy of already published videos. Never delete videos.

## Notes from uploads
- 12 Dec 2026, Ep1 (09zTadyawfs): worked like this in the Composio workbench:
  download final.mp4 from the out-<story> commit (GitHub git/trees + git/blobs via proxy_execute, base64),
  `d, e = upload_local_file('/tmp/x.mp4')` -> d['s3key'];
  `run_composio_tool('YOUTUBE_MULTIPART_UPLOAD_VIDEO', {title, description, tags, categoryId: '27', privacyStatus: 'public',
  videoFile: {name: 'x.mp4', mimetype: 'video/mp4', s3key: d['s3key']}}, account='dastan-e-saltanat')` -> data.video.id.
  Start the upload ~1 min before the target time (60 MB took about a minute). Thumbnail:
  `run_composio_tool('YOUTUBE_UPDATE_THUMBNAIL', {videoId, thumbnailUrl: raw.githubusercontent URL of thumb.jpg}, account='dastan-e-saltanat')`.
- 16 Dec 2026, Ep2 (j1sV8XL83GU, Shorts FmOBOE_N4ME / 5vbdC5TCFEg), scheduling notes:
  * No Composio YouTube tool can set status.publishAt: YOUTUBE_MULTIPART_UPLOAD_VIDEO silently ignores an extra
    "publishAt" (video stays plain private), YOUTUBE_UPDATE_VIDEO only has privacy_status. proxy_execute is not allowed
    (default account = another channel). vidIQ's update tool has publishAt but vidIQ is not connected.
    So: upload private in the afternoon, set the thumbnail at once (works on private videos), then send_later in the
    same session at 23:06 / 00:06 / 01:06 MY -> YOUTUBE_UPDATE_VIDEO {video_id, privacy_status: public}, account dastan-e-saltanat.
  * Final.mp4/story.json download: plain requests.get on raw.githubusercontent.com/<owner>/<repo>/<sha>/final.mp4 works
    in the workbench (no need for git blobs/base64).
  * Workflow concurrency group "dastan": only ONE run may wait. Dispatch short1 while the episode runs, and short2 only
    after short1 has started, otherwise the waiting short1 gets cancelled (that is what happened on 12 Dec).
  * git push / gh api writes are refused from the session shell; commit through Composio GITHUB_CREATE_OR_UPDATE_FILE_CONTENTS.
  * 16 Dec result: episode went public 15:06 UTC fine, but at 16:06 and 17:06 UTC the Dastan YouTube quota was
    already exhausted (quotaExceeded, even for reads), so both Shorts stayed private until the reset (08:00 UTC next day).
    The night-time send_later fallback is NOT reliable: 3 uploads + thumbnail use almost the whole daily quota.
    Better: make the Shorts public right away in the afternoon run, or ask the owner to schedule in YouTube Studio.
- 17 Dec 2026, Ep3 (A5w8ewfBS6E, Shorts WugmfjlvKJU / ex6-A8-ZZ0I):
  * Scheduling: re-checked, still no Composio YouTube tool with publishAt (YOUTUBE_UPDATE_VIDEO = title/description/tags/
    category/privacy only; YOUTUBE_MULTIPART_UPLOAD_VIDEO has no status.publishAt; vidIQ/upload-post not connected). Used the
    send_later fallback again, now with 30-min retries on quotaExceeded until the 08:00 UTC reset. Only real fix: connect vidIQ
    (VIDIQ_MCP_VIDIQ_UPDATE_VIDEO has publishAt) for the Dastan channel, or the owner schedules in YouTube Studio.
  * BASE MAP BUG (fixed in engine/tiles.py): EOX misses ~12-16% of tiles in our regions (z10 ep01/02 region 1023/1221,
    z11 528/600, same every run), and tiles.py then threw away ALL EOX tiles and used GIBS z8 (8x upscaled = blurry green
    blob; Ep1/Ep2 were probably built like that too). Now only the missing tiles are filled from GIBS ("eox+gibs" in the log).
    Check the log line "base map ... from eox+gibs" (not "from gibs"). Keep zoom 10; close-up cameras >= ~15 km wide.
  * The coastline is the coarse 2010 world polygon: narrow water (Golden Horn) is missing. Draw it as a territory
    with color [14,40,74] (navy) - it shows as water with a white edge.
  * Scene backgrounds whose prompt said "Age of Empires style" (tent_interior, byz_hall, dome_hall) came out with an
    "AGE OF EMPIRES" logo in the corner. Use tent2 / byz_hall2 / dome_hall2 (prompt without the game name, plus
    "no text, no letters, no logo, no watermark"). Never put a game/brand name into a scene prompt.
