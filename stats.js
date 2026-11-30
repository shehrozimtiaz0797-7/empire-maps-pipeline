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
  fs.mkdirSync('stats-out', { recursive: true });
  fs.writeFileSync('stats-out/stats.json', JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out));
}
main().catch((e) => { console.error(e.message); process.exit(1); });
