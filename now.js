'use strict';
// The dashboard's fast numbers -> now-out/now.json (branch "now"), read by docs/live.html of khufia-ghar every 20 seconds.
// 28 Dec 2026, owner: "dashboard ma watching now viewer realtime ni dekh rah", "real time sab show hona chaye". Runs about once a minute
// between two stats.js rounds (live-stats.yml): people watching the live, views and subscribers of all 5 channels, views of the newest videos.
// 1-2 YouTube quota units per call (public numbers only, read by id). Never reads stream keys.
const fs = require('fs');
const { accessToken } = require('./src/youtube');
const CH = { empire: 'UCVdXw8lLp-Ap4OQR_S2LmRA', nobody: 'UCMhJcTmQZvKaAXWhWbsWduQ', stick: 'UCs1lPyPxwIF3Kk9BGd4ShmA', blocky: 'UC95WlWMspzSHq_1D3vmsnHg', wys: 'UCgXyut6f66tIalVXFvF7Tqg' };
const other = f => fetch('https://raw.githubusercontent.com/shehrozimtiaz0797-7/blocky-nightmares/stats/' + f + '?t=' + Date.now(), { signal: AbortSignal.timeout(8000) }).then(r => (r.ok ? r.json() : {})).catch(() => ({}));

// Viewers who type an empire in the live chat: only their name and the empire go to now-out/chat.json (for the board between two wars, live/card.py), for 45 minutes.
// The chat itself is not stored. Read every third round and only while somebody watches (5 quota units a time).
const WORD = [['rome', /\b(rome|roma|roman|romans|rom)\b|🏛/], ['ottoman', /\b(ottomans?|osmanl[iı]|turks?|turkey|t[uü]rk(iye)?|usmani)\b|🇹🇷/], ['mongol', /\b(mongols?|mongolia|genghis)\b|🇲🇳/], ['egypt', /\b(egypt|egyptian|egipto|misr|masr|pharaoh)\b|🇪🇬/], ['persia', /\b(persians?|persia|iran|faris)\b|🇮🇷/],
  ['viking', /\b(vikings?|norse|norway|sweden|denmark)\b|🇳🇴|🇸🇪|🇩🇰/], ['byzantine', /\b(byzantium|byzantines?|bizans|greece)\b|🇬🇷/], ['frank', /\b(franks?|frankish|france|french)\b|🇫🇷/], ['carthage', /\b(carthage|carthago|tunisia|hannibal)\b|🇹🇳/], ['caliphate', /\b(caliphate|caliph|khilafat|arabs?|arabia|islamic)\b|🇸🇦/],
  ['poland', /\b(poland|polska|polish)\b|🇵🇱/], ['russia', /\b(russia|russian|rossiya)\b|🇷🇺/]];
const BAD = /fuck|shit|bitch|cunt|nigg|fag|rape|porn|sex|nazi|hitler|kill|dick|cock|puss|slut|whore|isis|terror/i;
async function chat(get, id, chatId, out) {
  const F = 'now-out/chat.json', S = 'chat-state.json', read = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (_) { return {}; } };
  let c = read(F), st = read(S); if (c.video !== id) { c = { video: id, people: [] }; st = {}; }
  c.hello = c.hello || [];
  st.n = (st.n || 0) + 1; if (out.now > 0 || (st.views !== undefined && out.views > st.views)) st.seen = Date.now(); st.views = out.views;   // YouTube often says 0 watching while somebody is there
  if (st.n % 3 === 1 && Date.now() - (st.seen || 0) < 6 * 60000) {
    const r = await get('liveChat/messages?part=snippet,authorDetails&maxResults=200&liveChatId=' + encodeURIComponent(chatId) + (st.page ? '&pageToken=' + st.page : ''), true); st.page = r.nextPageToken || st.page;
    for (const m of r.items || []) {
      const t = String((m.snippet || {}).displayMessage || '').toLowerCase().slice(0, 200), n = String((m.authorDetails || {}).displayName || '').replace(/[^A-Za-z0-9_.@ -]/g, '').trim().slice(0, 22), e = (WORD.find(w => w[1].test(t)) || [])[0];
      if (n.replace(/[^A-Za-z0-9]/g, '').length < 2 || BAD.test(n) || (m.authorDetails || {}).isChatOwner && !e) continue;
      if (!e) { if (!BAD.test(t) && !c.people.some(p => p.n === n)) { c.hello = c.hello.filter(p => p.n !== n); c.hello.unshift({ n, t: Date.parse(m.snippet.publishedAt) }); } continue; }   // wrote, but no empire: the board says hello to the name
      c.hello = c.hello.filter(p => p.n !== n);
      c.people = c.people.filter(p => p.n !== n); c.people.unshift({ n, e, t: Date.parse(m.snippet.publishedAt) });
    }
  }
  c.hello = c.hello.filter(p => Date.now() - p.t < 15 * 60000).slice(0, 5);
  c.people = c.people.filter(p => Date.now() - p.t < 45 * 60000).slice(0, 80); c.at = new Date().toISOString(); fs.writeFileSync(F, JSON.stringify(c)); fs.writeFileSync(S, JSON.stringify(st)); console.log('chat', c.people.length, 'fighters');
}

async function main() {
  const st = JSON.parse(fs.readFileSync('stats-out/stats.json', 'utf8')), on = ((st.live || {}).streams || []).filter(x => !x.end).slice(0, 3).map(x => x.id);
  let old = {}; try { old = JSON.parse(fs.readFileSync('now-out/now.json', 'utf8')); } catch (_) {}
  const [b, w] = await Promise.all([other('stats.json'), other('stats-wys.json')]), token = await accessToken();
  const get = async (p, whole) => { const r = await fetch('https://www.googleapis.com/youtube/v3/' + p, { headers: { Authorization: `Bearer ${token}` } }), j = await r.json(); if (!r.ok) throw new Error(JSON.stringify(j).slice(0, 200)); return whole ? j : j.items || []; };
  const ids = [...new Set([...on, ...[st, st.nobody, st.stick, b, w].flatMap(d => ((d && d.latest) || []).filter(v => !v.scheduled || Date.parse(v.scheduled) <= Date.now()).slice(0, 9).map(v => v.id))])].slice(0, 50);
  const out = { at: new Date().toISOString(), streams: {}, ch: {}, vid: {} };
  let live = null;
  for (const v of await get('videos?part=liveStreamingDetails,statistics&id=' + ids.join(','))) {
    const s = v.statistics || {}, d = v.liveStreamingDetails || {}; out.vid[v.id] = [Number(s.viewCount || 0), Number(s.likeCount || 0)];
    if (!on.includes(v.id)) continue;
    if (d.activeLiveChatId && !live) live = [v.id, d.activeLiveChatId];
    const n = d.actualEndTime ? 0 : Number(d.concurrentViewers || 0), o = (old.streams || {})[v.id] || {};
    out.streams[v.id] = { now: n, peak: Math.max(n, o.peak || 0), ended: !!d.actualEndTime, views: out.vid[v.id][0], likes: out.vid[v.id][1] };
  }
  let round = 0; try { round = JSON.parse(fs.readFileSync('chat-state.json', 'utf8')).n || 0; } catch (_) {}
  const key = Object.fromEntries(Object.entries(CH).map(([k, i]) => [i, k]));
  if (round % 4 && old.ch && old.ch.empire) out.ch = old.ch;   // channel totals change slowly: every 4th round
  else for (const c of await get('channels?part=statistics&id=' + Object.values(CH).join(','))) out.ch[key[c.id]] = { views: Number(c.statistics.viewCount || 0), subscribers: Number(c.statistics.subscriberCount || 0), videos: Number(c.statistics.videoCount || 0) };
  fs.mkdirSync('now-out', { recursive: true }); fs.writeFileSync('now-out/now.json', JSON.stringify(out)); console.log('now', JSON.stringify(out.streams), JSON.stringify(out.ch));
  if (live) await chat(get, live[0], live[1], out.streams[live[0]]).catch(e => console.error('chat: ' + e.message.slice(0, 200)));
}
main().catch(e => { console.error('now failed: ' + e.message.slice(0, 200)); process.exit(1); });
