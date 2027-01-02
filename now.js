'use strict';
// The dashboard's fast numbers -> now-out/now.json (branch "now"), read by docs/live.html of khufia-ghar every 20 seconds.
// 28 Dec 2026, owner: "dashboard ma watching now viewer realtime ni dekh rah", "real time sab show hona chaye". Runs about once a minute
// between two stats.js rounds (live-stats.yml): people watching the live, views and subscribers of all 5 channels, views of the newest videos.
// 1-2 YouTube quota units per call (public numbers only, read by id). Never reads stream keys.
const fs = require('fs');
const { accessToken } = require('./src/youtube');
const CH = { empire: 'UCVdXw8lLp-Ap4OQR_S2LmRA', nobody: 'UCMhJcTmQZvKaAXWhWbsWduQ', stick: 'UCs1lPyPxwIF3Kk9BGd4ShmA', blocky: 'UC95WlWMspzSHq_1D3vmsnHg', wys: 'UCgXyut6f66tIalVXFvF7Tqg', zikr: 'UC-IBtw-YbeG_u8P9tfw_Uhg', dusk: 'UCFkdD-_fozLVEzZ8ik7bzKw' };
const other = f => fetch('https://raw.githubusercontent.com/shehrozimtiaz0797-7/blocky-nightmares/stats/' + f + '?t=' + Date.now(), { signal: AbortSignal.timeout(8000) }).then(r => (r.ok ? r.json() : {})).catch(() => ({}));

// Viewers who type an empire in the live chat: only their name and the empire go to now-out/chat.json (for the board between two wars, live/card.py), for 45 minutes.
// The chat itself is not stored. Read every third round and only while somebody watches (5 quota units a time).
const WORD = [['rome', /\b(rome|roma|roman|romans|rom)\b|🏛/], ['ottoman', /\b(ottomans?|osmanl[iı]|turks?|turkey|t[uü]rk(iye)?|usmani)\b|🇹🇷/], ['mongol', /\b(mongols?|mongolia|genghis)\b|🇲🇳/], ['egypt', /\b(egypt|egyptian|egipto|misr|masr|pharaoh)\b|🇪🇬/], ['persia', /\b(persians?|persia|iran|faris)\b|🇮🇷/],
  ['viking', /\b(vikings?|norse|norway|sweden|denmark)\b|🇳🇴|🇸🇪|🇩🇰/], ['byzantine', /\b(byzantium|byzantines?|bizans|greece)\b|🇬🇷/], ['frank', /\b(franks?|frankish|france|french)\b|🇫🇷/], ['carthage', /\b(carthage|carthago|tunisia|hannibal)\b|🇹🇳/], ['caliphate', /\b(caliphate|caliph|khilafat|arabs?|arabia|islamic)\b|🇸🇦/],
  ['poland', /\b(poland|polska|polish)\b|🇵🇱/], ['russia', /\b(russia|russian|rossiya)\b|🇷🇺/]];
const BAD = /fuck|shit|poo+p|bitch|cunt|nigg|fag|rape|porn|sex|nazi|hitler|kill|dick|cock|puss|slut|whore|isis|terror/i;
// Short answers in the chat, as the channel (owner, 28 Dec 2026: "live chat b dekha karo ... and reply diya karo"). Needs the secret YT_CHAT_TOKEN (tools/chat-login.js); without it nothing is sent.
// Only fixed sentences, never the viewer's own words; ideas are written down by the hourly Claude task (live/ideas.json).
const HELP = /kill(ing)? my ?self|suicid|want to die|end my life/i, LINK = /https?:|www\.|\.(com|net|gg|ly|me)\b|t\.me/i, NAME = { rome: 'ROME', ottoman: 'the OTTOMANS', mongol: 'the MONGOLS', egypt: 'EGYPT', persia: 'PERSIA', viking: 'the VIKINGS', byzantine: 'BYZANTIUM', frank: 'the FRANKS', carthage: 'CARTHAGE', caliphate: 'the CALIPHATE', poland: 'POLAND', russia: 'RUSSIA' };
function answer(n, t, e, first, k) {
  const one = l => l[k % l.length];
  if (HELP.test(t)) return `${n} I'm really sorry you feel this way. You matter. Please talk to someone you trust or a local helpline right now 💛`;
  if (BAD.test(t) || LINK.test(t)) return '';
  if (/\b(bot|robot|is this ai|are you ai|real person)\b/.test(t)) return `${n} Yes, a program answers here and the wars are a computer simulation. Which empire is yours?`;
  if (/\b(is (this|it) real|real history|really happen)/.test(t)) return `${n} It is a computer simulation, not real history. Real history is in our Shorts 🗺️`;
  if (/\b(add|include|put in|new empire|make a|what about|can you|please do|topic|where is|where's)\b/.test(t)) return one([`${n} Good idea, thank you! It goes on our list ✍️`, `${n} Thanks, noted for a future war! ✍️`]);
  if (e) return one([`${n} fights for ${NAME[e]}! ⚔️ Look for your name on the board after this war.`, `${n} joins ${NAME[e]}! 🛡️ Your name comes on the board between the wars.`]);
  if (/\b(who (will|is going to|gonna) win|who wins)\b/.test(t)) return `${n} Watch until the final battle! Who is your pick?`;
  if (/\b(how|what)\b.*\b(play|join|do|work)/.test(t)) return `${n} Type one empire, like ROME or VIKINGS, and your name appears on the board after the war.`;
  if (/^(hi+|hey+|hello+|hola|salam|salaam|assalam|yo|sup|ciao|hallo|merhaba|namaste|bonjour)\b|any(body|one)|good (morning|evening|night)/.test(t)) return one([`Hey ${n}, welcome! 👋 Which empire are you fighting for?`, `Hello ${n}! 👋 Pick your empire: type one word, like ROME.`]);
  return first ? `Welcome ${n}! 👋 Type your empire and your name comes on the board.` : '';
}
let KEY = '';
async function chatKey() {
  if (KEY) return KEY;
  const body = new URLSearchParams({ client_id: process.env.YT_CHAT_CLIENT_ID, client_secret: process.env.YT_CHAT_CLIENT_SECRET, refresh_token: process.env.YT_CHAT_TOKEN, grant_type: 'refresh_token' });
  const k = await (await fetch('https://oauth2.googleapis.com/token', { method: 'POST', body, signal: AbortSignal.timeout(8000) })).json(); if (!k.access_token) throw new Error('chat login: ' + k.error);
  return (KEY = k.access_token);
}
// the chat login belongs to another Google project with its own 10,000 units a day: reading the chat there costs the uploads nothing
async function chatGet(p) {
  const r = await fetch('https://www.googleapis.com/youtube/v3/' + p, { headers: { Authorization: 'Bearer ' + await chatKey() }, signal: AbortSignal.timeout(8000) }), d = await r.json(); if (!r.ok) throw new Error('chat read: ' + JSON.stringify(d).slice(0, 160)); return d;
}
async function say(chatId, text) {
  const r = await fetch('https://www.googleapis.com/youtube/v3/liveChat/messages?part=snippet', { method: 'POST', headers: { Authorization: 'Bearer ' + await chatKey(), 'Content-Type': 'application/json' }, signal: AbortSignal.timeout(8000),
    body: JSON.stringify({ snippet: { liveChatId: chatId, type: 'textMessageEvent', textMessageDetails: { messageText: text.slice(0, 190) } } }) });
  if (!r.ok) throw new Error('chat answer: HTTP ' + r.status + ' ' + (await r.text()).slice(0, 120));
}
async function chat(get, id, chatId, out) {
  const F = 'now-out/chat.json', S = 'chat-state.json', read = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch (_) { return {}; } };
  let c = read(F), st = read(S);
  if (!c.at) c = await fetch('https://raw.githubusercontent.com/shehrozimtiaz0797-7/empire-maps-pipeline/now/chat.json?t=' + Date.now(), { signal: AbortSignal.timeout(8000) }).then(r => (r.ok ? r.json() : {})).catch(() => ({}));   // a new run goes on where the last one stopped
  if (c.video !== id) { c = { video: id, people: [], use: c.use }; st = {}; }
  c.people = c.people || []; c.hello = c.hello || []; c.done = c.done || {};
  const day = new Date(Date.now() - 8 * 3600e3).toISOString().slice(0, 10); if (!c.use || c.use.day !== day) c.use = { day, reads: 0, said: 0 };   // the quota day of YouTube; the uploads must never run out of quota
  st.n = (st.n || 0) + 1; if (out.now > 0 || (st.views !== undefined && out.views > st.views)) st.seen = Date.now(); st.views = out.views;   // YouTube often says 0 watching while somebody is there
  const busy = Date.now() - (st.seen || 0) < 6 * 60000;
  const own_ = !!process.env.YT_CHAT_TOKEN; if (own_) get = chatGet;
  if (c.use.reads < (own_ ? 1100 : 260) && (busy || st.n % (own_ ? 2 : 10) === 1)) {
    c.use.reads++;
    const r = await get('liveChat/messages?part=snippet,authorDetails&maxResults=200&liveChatId=' + encodeURIComponent(chatId) + (st.page ? '&pageToken=' + st.page : ''), true); st.page = r.nextPageToken || st.page;
    const all = (r.items || []).filter(m => m.snippet && m.authorDetails), at = m => Date.parse(m.snippet.publishedAt), mine = all.filter(m => m.authorDetails.isChatOwner), ask = {};
    for (const m of all) {
      const t = String(m.snippet.displayMessage || '').toLowerCase().slice(0, 200), n = String(m.authorDetails.displayName || '').replace(/[^A-Za-z0-9_.@ -]/g, '').trim().slice(0, 22), e = (WORD.find(w => w[1].test(t)) || [])[0], own = m.authorDetails.isChatOwner;
      if (n.replace(/[^A-Za-z0-9]/g, '').length < 2 || BAD.test(n) || own && !e) continue;
      if (!own) { st.seen = Math.max(st.seen || 0, at(m)); if (m.snippet.type === 'textMessageEvent' && Date.now() - at(m) < 10 * 60000) ask[n] = [t, e, at(m)]; }
      if (!e) { if (!BAD.test(t) && !HELP.test(t) && !c.people.some(p => p.n === n)) { c.hello = c.hello.filter(p => p.n !== n); c.hello.unshift({ n, t: at(m) }); } continue; }   // wrote, but no empire: the board says hello to the name
      c.hello = c.hello.filter(p => p.n !== n);
      c.people = c.people.filter(p => p.n !== n); c.people.unshift({ n, e, t: at(m) });
    }
    let q = 0;
    if (process.env.YT_CHAT_TOKEN) for (const [n, [t, e, when]] of Object.entries(ask)) {
      if (q >= 3 || c.use.said >= 40) break;                                                          // at most 3 in one go, 40 a day
      if (Date.now() - (c.done[n] || 0) < 5 * 60000 || mine.some(m => at(m) > when && String(m.snippet.displayMessage).includes(n))) continue;   // one answer per person in 5 minutes
      const s = answer(n[0] === '@' ? n : '@' + n, t, e, !c.done[n], c.use.said); if (!s) continue;
      c.done[n] = Date.now(); c.use.said++; q++;
      try { await say(chatId, s); console.log('answered'); } catch (x) { console.error(x.message.slice(0, 200)); break; }
    }
  }
  c.done = Object.fromEntries(Object.entries(c.done).filter(x => Date.now() - x[1] < 3 * 3600e3).sort((x, y) => y[1] - x[1]).slice(0, 200));
  c.hello = c.hello.filter(p => Date.now() - p.t < 15 * 60000).slice(0, 5);
  c.people = c.people.filter(p => Date.now() - p.t < 45 * 60000).slice(0, 80); c.at = new Date().toISOString(); fs.writeFileSync(F, JSON.stringify(c)); fs.writeFileSync(S, JSON.stringify(st)); console.log('chat', c.people.length, 'fighters,', c.use.reads, 'reads,', c.use.said, 'answers today');
}

async function main() {
  const st = JSON.parse(fs.readFileSync('stats-out/stats.json', 'utf8')), on = ((st.live || {}).streams || []).filter(x => !x.end).slice(0, 3).map(x => x.id);
  let old = {}; try { old = JSON.parse(fs.readFileSync('now-out/now.json', 'utf8')); } catch (_) {}
  const [b, w] = await Promise.all([other('stats.json'), other('stats-wys.json')]), token = await accessToken();
  const get = async (p, whole) => { const r = await fetch('https://www.googleapis.com/youtube/v3/' + p, { headers: { Authorization: `Bearer ${token}` } }), j = await r.json(); if (!r.ok) throw new Error(JSON.stringify(j).slice(0, 200)); return whole ? j : j.items || []; };
  const ids = [...new Set([...on, ...[st, st.nobody, st.stick, st.zikr, st.dusk, b, w].flatMap(d => ((d && d.latest) || []).filter(v => !v.scheduled || Date.parse(v.scheduled) <= Date.now()).slice(0, 9).map(v => v.id))])].slice(0, 50);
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
