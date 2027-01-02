'use strict';
// Writes live Empire Maps totals (subscribers, views, videos, likes) to stats.json for the keyless HTML dashboard.
// Uses the same YouTube login as the uploads; about 5 quota units per run.
const fs = require('fs');
const { accessToken } = require('./src/youtube');

// 27 Dec 2026 (owner: "dashboard empire map ka live ka b add karo ... sepaete section banao"): numbers of the live quiz (live/README.md).
// The state is kept inside stats.json itself. minutes = our own estimate: people watching at each check x time since the check before
// (YouTube's own live watch time comes 2-3 days later, from the hourly task in empire-maps-social).
let PREV = null;
async function liveNumbers(get) {
  try { PREV = JSON.parse(fs.readFileSync('stats-out/stats.json', 'utf8')).live || null; }
  catch (_) {
    const r = await fetch('https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/stats/stats.json?t=' + Date.now());
    if (r.ok) PREV = (await r.json()).live || null; else if (r.status !== 404) throw new Error('old live numbers not readable ' + r.status);
  }
  const old = Object.fromEntries(((PREV && PREV.streams) || []).map(x => [x.id, x])), now = Date.now();
  const mine = (await get('liveBroadcasts?part=id&mine=true&broadcastType=all&maxResults=10')).items.map(x => x.id);
  const ids = [...new Set([...mine, ...Object.keys(old).slice(0, 20)])].slice(0, 40);
  const found = new Set();
  if (ids.length) for (const v of (await get('videos?part=snippet,statistics,liveStreamingDetails,status&id=' + ids.join(','))).items) {
    found.add(v.id);
    const d = v.liveStreamingDetails || {}; if (!d.actualStartTime) continue;                      // not started yet
    const o = old[v.id] || { id: v.id, peak: 0, minutes: 0 }, on = !d.actualEndTime, w = on ? Number(d.concurrentViewers || 0) : 0;
    if (on) { const gap = o.seen ? Math.min(15, (now - o.seen) / 60000) : 0; o.minutes = Math.round((o.minutes + gap * ((o.now || 0) + w) / 2) * 10) / 10; o.seen = now; }
    old[v.id] = Object.assign(o, { title: v.snippet.title, start: d.actualStartTime, end: d.actualEndTime || null, now: w, peak: Math.max(o.peak, w),
      views: Number(v.statistics.viewCount || 0), likes: Number(v.statistics.likeCount || 0), comments: Number(v.statistics.commentCount || 0), public: v.status.privacyStatus === 'public' });
  }
  // 29 Dec: a live that was deleted on YouTube comes back with no answer at all and stayed "LIVE NOW" for ever: it ended when we last saw it
  if (found.size) for (const id of ids) if (old[id] && !old[id].end && !found.has(id)) Object.assign(old[id], { end: new Date(old[id].seen || now).toISOString(), now: 0, public: false, gone: true });
  try {   // the highest number the once-a-minute check (now.js) saw since the last round
    const q = JSON.parse(fs.readFileSync('now-out/now.json', 'utf8')).streams || {}; for (const k in q) if (old[k]) old[k].peak = Math.max(old[k].peak || 0, q[k].peak || 0);
  } catch (_) {}
  let health = null;   // YouTube's own check of the signal (part=status only: never read "cdn", it holds the stream key)
  if (Object.values(old).some(x => !x.end)) try {
    const st = (await get('liveStreams?part=status&mine=true')).items.map(x => x.status).filter(x => x.streamStatus === 'active')[0];
    health = st ? { status: st.healthStatus.status, issues: (st.healthStatus.configurationIssues || []).map(i => i.type).slice(0, 5), at: new Date(now).toISOString() } : { status: 'noData', issues: [], at: new Date(now).toISOString() };
  } catch (e) { console.error('live health: ' + e.message.slice(0, 150)); }
  const log = ((PREV && PREV.log) || []).slice(-150); if (health) log.push([Math.round(now / 1000), health.status]);
  return { health, log, streams: Object.values(old).sort((x, y) => Date.parse(y.start) - Date.parse(x.start)).slice(0, 60) };
}

async function main() {
  const token = await accessToken();
  const get = async (path) => {
    const r = await fetch('https://www.googleapis.com/youtube/v3/' + path, { headers: { Authorization: `Bearer ${token}` } });
    const j = await r.json();
    if (!r.ok) throw new Error(JSON.stringify(j).slice(0, 300));
    return j;
  };
  const ch = await get('channels?part=statistics,contentDetails&mine=true');
  const c = ch.items[0];
  const uploads = c.contentDetails.relatedPlaylists.uploads;
  const ids = [];
  let page = '';
  do {
    const j = await get(`playlistItems?part=contentDetails&maxResults=50&playlistId=${uploads}${page ? '&pageToken=' + page : ''}`);
    for (const it of j.items) ids.push(it.contentDetails.videoId);
    page = j.nextPageToken || '';
  } while (page && ids.length < 1000);
  let likes = 0, comments = 0;
  for (let k = 0; k < ids.length; k += 50) {
    const j = await get('videos?part=statistics&id=' + ids.slice(k, k + 50).join(','));
    for (const v of j.items) { likes += Number(v.statistics.likeCount || 0); comments += Number(v.statistics.commentCount || 0); }
  }
  const s = c.statistics;
  const out = { channel: 'Empire Maps', updated: new Date().toISOString(), subscribers: Number(s.subscriberCount), views: Number(s.viewCount), videos: Number(s.videoCount), likes, comments };
  // Empire latest Shorts (newest first from the uploads playlist)
  try {
    const j = await get('videos?part=statistics,snippet,status&id=' + ids.slice(0, 15).join(','));
    out.latest = j.items.filter(v => v.status.privacyStatus === 'public' || v.status.publishAt).map(v => ({ id: v.id, title: v.snippet.title, published: v.snippet.publishedAt, views: Number(v.statistics.viewCount || 0), likes: Number(v.statistics.likeCount || 0), scheduled: v.status.privacyStatus !== 'public' ? (v.status.publishAt || 'private') : null }))
      .sort((x, y) => Date.parse(y.published) - Date.parse(x.published));
  } catch (e) { console.error('empire latest: ' + e.message.slice(0, 200)); }
  // Other channels of the owner (public numbers, read by channel id with the same login)
  async function other(id, name) {
    const dc = (await get('channels?part=statistics,contentDetails&id=' + id)).items[0];
    let dids = [];
    try { dids = (await get('playlistItems?part=contentDetails&maxResults=50&playlistId=' + dc.contentDetails.relatedPlaylists.uploads)).items.map(x => x.contentDetails.videoId); } catch (_) { /* no public videos yet */ }
    let dl = 0, dcm = 0; const latest = [];
    if (dids.length) {
      const j = await get('videos?part=statistics,snippet,contentDetails,status&id=' + dids.join(','));
      for (const v of j.items) {
        const st = v.statistics;
        dl += Number(st.likeCount || 0); dcm += Number(st.commentCount || 0);
        const m = /PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/.exec(v.contentDetails.duration || '') || [];
        const secs = (+m[1] || 0) * 3600 + (+m[2] || 0) * 60 + (+m[3] || 0);
        latest.push({ id: v.id, title: v.snippet.title, published: v.snippet.publishedAt, views: Number(st.viewCount || 0), likes: Number(st.likeCount || 0), short: secs <= 180 });
      }
      latest.sort((x, y) => Date.parse(y.published) - Date.parse(x.published));
    }
    const ds = dc.statistics;
    return { channel: name, subscribers: Number(ds.subscriberCount), views: Number(ds.viewCount), videos: Number(ds.videoCount), likes: dl, comments: dcm, latest: latest.slice(0, 15) };
  }
  // Dastan-e-Saltanat stopped by the owner on 17 Dec 2026
  try { out.nobody = await other('UCMhJcTmQZvKaAXWhWbsWduQ', 'Nobody Leaves'); } catch (e) { console.error('nobody stats: ' + e.message.slice(0, 200)); }
  try { out.stick = await other('UCs1lPyPxwIF3Kk9BGd4ShmA', 'Stick Happens'); } catch (e) { console.error('stick stats: ' + e.message.slice(0, 200)); }
  try { out.dusk = await other('UCFkdD-_fozLVEzZ8ik7bzKw', 'Welcome to Duskville'); } catch (e) { console.error('dusk stats: ' + e.message.slice(0, 200)); }   // 2 Jan 2027: also alone in dusk.json, which the client page reads
  try { out.zikr = await other('UC-IBtw-YbeG_u8P9tfw_Uhg', 'Zikr Minute'); } catch (e) { console.error('zikr stats: ' + e.message.slice(0, 200)); }   // 30 Dec 2026
  try { out.live = await liveNumbers(get); } catch (e) { console.error('live stats: ' + e.message.slice(0, 200)); if (PREV) out.live = PREV; }
  fs.mkdirSync('stats-out', { recursive: true });
  fs.writeFileSync('stats-out/stats.json', JSON.stringify(out, null, 1));
  if (out.dusk) fs.writeFileSync('stats-out/dusk.json', JSON.stringify({ updated: out.updated || new Date().toISOString(), ...out.dusk }, null, 1));
  console.log(JSON.stringify(out));
}
main().catch((e) => { console.error(e.message); process.exit(1); });
