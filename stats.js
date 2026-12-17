'use strict';
// Writes live Empire Maps totals (subscribers, views, videos, likes) to stats.json for the keyless HTML dashboard.
// Uses the same YouTube login as the uploads; about 5 quota units per run.
const fs = require('fs');
const { accessToken } = require('./src/youtube');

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
    out.latest = j.items.map(v => ({ id: v.id, title: v.snippet.title, published: v.snippet.publishedAt, views: Number(v.statistics.viewCount || 0), likes: Number(v.statistics.likeCount || 0), scheduled: v.status.privacyStatus !== 'public' ? (v.status.publishAt || 'private') : null }))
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
  fs.mkdirSync('stats-out', { recursive: true });
  fs.writeFileSync('stats-out/stats.json', JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out));
}
main().catch((e) => { console.error(e.message); process.exit(1); });
