'use strict';
// How many people watch the Empire Maps live right now -> now-out/now.json (branch "now"), read by the dashboard every 20 seconds.
// 28 Dec 2026, owner: "dashboard ma watching now viewer realtime ni dekh rah". Runs about once a minute between two stats.js rounds
// (live-stats.yml). One YouTube quota unit per call, none when no live is on. Never reads stream keys.
const fs = require('fs');
const { accessToken } = require('./src/youtube');

async function main() {
  const live = JSON.parse(fs.readFileSync('stats-out/stats.json', 'utf8')).live || {}, on = (live.streams || []).filter(x => !x.end).slice(0, 3);
  let old = {}; try { old = JSON.parse(fs.readFileSync('now-out/now.json', 'utf8')); } catch (_) {}
  const out = { at: new Date().toISOString(), streams: {} };
  if (on.length) {
    const r = await fetch('https://www.googleapis.com/youtube/v3/videos?part=liveStreamingDetails,statistics&id=' + on.map(x => x.id).join(','), { headers: { Authorization: `Bearer ${await accessToken()}` } });
    const j = await r.json(); if (!r.ok) throw new Error(JSON.stringify(j).slice(0, 200));
    for (const v of j.items) {
      const d = v.liveStreamingDetails || {}, w = d.actualEndTime ? 0 : Number(d.concurrentViewers || 0), o = (old.streams || {})[v.id] || {};
      out.streams[v.id] = { now: w, peak: Math.max(w, o.peak || 0), ended: !!d.actualEndTime, views: Number(v.statistics.viewCount || 0), likes: Number(v.statistics.likeCount || 0) };
    }
  }
  fs.mkdirSync('now-out', { recursive: true }); fs.writeFileSync('now-out/now.json', JSON.stringify(out)); console.log('now', JSON.stringify(out.streams));
}
main().catch(e => { console.error('now failed: ' + e.message.slice(0, 200)); process.exit(1); });
