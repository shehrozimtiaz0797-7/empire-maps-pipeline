'use strict';
// The dashboard's fast numbers -> now-out/now.json (branch "now"), read by docs/live.html of khufia-ghar every 20 seconds.
// 28 Dec 2026, owner: "dashboard ma watching now viewer realtime ni dekh rah", "real time sab show hona chaye". Runs about once a minute
// between two stats.js rounds (live-stats.yml): people watching the live, views and subscribers of all 5 channels, views of the newest videos.
// 2 YouTube quota units per call (public numbers only, read by id). Never reads stream keys.
const fs = require('fs');
const { accessToken } = require('./src/youtube');
const CH = { empire: 'UCVdXw8lLp-Ap4OQR_S2LmRA', nobody: 'UCMhJcTmQZvKaAXWhWbsWduQ', stick: 'UCs1lPyPxwIF3Kk9BGd4ShmA', blocky: 'UC95WlWMspzSHq_1D3vmsnHg', wys: 'UCgXyut6f66tIalVXFvF7Tqg' };
const other = f => fetch('https://raw.githubusercontent.com/shehrozimtiaz0797-7/blocky-nightmares/stats/' + f + '?t=' + Date.now(), { signal: AbortSignal.timeout(8000) }).then(r => (r.ok ? r.json() : {})).catch(() => ({}));

async function main() {
  const st = JSON.parse(fs.readFileSync('stats-out/stats.json', 'utf8')), on = ((st.live || {}).streams || []).filter(x => !x.end).slice(0, 3).map(x => x.id);
  let old = {}; try { old = JSON.parse(fs.readFileSync('now-out/now.json', 'utf8')); } catch (_) {}
  const [b, w] = await Promise.all([other('stats.json'), other('stats-wys.json')]), token = await accessToken();
  const get = async p => { const r = await fetch('https://www.googleapis.com/youtube/v3/' + p, { headers: { Authorization: `Bearer ${token}` } }), j = await r.json(); if (!r.ok) throw new Error(JSON.stringify(j).slice(0, 200)); return j.items || []; };
  const ids = [...new Set([...on, ...[st, st.nobody, st.stick, b, w].flatMap(d => ((d && d.latest) || []).filter(v => !v.scheduled || Date.parse(v.scheduled) <= Date.now()).slice(0, 9).map(v => v.id))])].slice(0, 50);
  const out = { at: new Date().toISOString(), streams: {}, ch: {}, vid: {} };
  for (const v of await get('videos?part=liveStreamingDetails,statistics&id=' + ids.join(','))) {
    const s = v.statistics || {}, d = v.liveStreamingDetails || {}; out.vid[v.id] = [Number(s.viewCount || 0), Number(s.likeCount || 0)];
    if (!on.includes(v.id)) continue;
    const n = d.actualEndTime ? 0 : Number(d.concurrentViewers || 0), o = (old.streams || {})[v.id] || {};
    out.streams[v.id] = { now: n, peak: Math.max(n, o.peak || 0), ended: !!d.actualEndTime, views: out.vid[v.id][0], likes: out.vid[v.id][1] };
  }
  const key = Object.fromEntries(Object.entries(CH).map(([k, i]) => [i, k]));
  for (const c of await get('channels?part=statistics&id=' + Object.values(CH).join(','))) out.ch[key[c.id]] = { views: Number(c.statistics.viewCount || 0), subscribers: Number(c.statistics.subscriberCount || 0), videos: Number(c.statistics.videoCount || 0) };
  fs.mkdirSync('now-out', { recursive: true }); fs.writeFileSync('now-out/now.json', JSON.stringify(out)); console.log('now', JSON.stringify(out.streams), JSON.stringify(out.ch));
}
main().catch(e => { console.error('now failed: ' + e.message.slice(0, 200)); process.exit(1); });
