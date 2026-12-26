// Search keywords the owner chose for the videos (list of 26 Dec 2026). Only the ones that are TRUE for the video are added after its own tags:
// a tag about another empire is misleading and against YouTube's rules. YouTube's limit is 500 characters, we stay under 470.
const ONE = [
  [/ottoman/i, ['ottoman empire', 'ottoman empire rise and fall']],
  [/\brom(e|an)\b/i, ['roman empire', 'roman empire expansion map']],
  [/british empire|\bbritain\b/i, ['british empire', 'history of the british empire']],
  [/mongol/i, ['mongol empire', 'mongol empire map animation']],
  [/\bqing\b/i, ['qing dynasty', 'qing dynasty map animation']],
  [/caliph|abbasid|umayyad/i, ['caliphates history']],
];
const ANCIENT = [/\b(rome|roman|carthage|carthaginian|persian|achaemenid|assyrian?|maurya|gupta|aksum|axum|macedon|alexander)\b/i, ['ancient empires', 'ancient empires map', 'ancient history map']];
const SIZE = [/big(ger|gest)|larg(er|est)|\bsize\b| vs /i, ['biggest empires in history', 'largest empires in history', 'empire size comparison', 'empires comparison video', 'biggest empires by territory', 'largest empires map']];
const MAP = ['history map animation', 'animated history map', 'empires on map', 'empires explained on map', 'historical empires', 'history of empires', 'world history empires',
  'empires timeline map', 'how empires expanded on map', 'historical map animation', 'map of historical empires', 'empires explained', 'world map history video', 'empire history explained'];
const EMPIRE = /empire|kingdom|dynasty|sultanate|khanate|caliphate|commonwealth|conquer|habsburg/i;
// 26 Dec, owner: "mere b used karo and jo top viral worldwide use horahy wo b": what people type into YouTube right now about this subject,
// in 9 countries (YouTube's own search suggestions: free, no key). Only plain history/map searches pass; games, songs, exams, films do not.
const LANDS = ['US', 'GB', 'IN', 'PK', 'PH', 'ID', 'BR', 'CA', 'AU'];
const PLAIN = new Set('history map maps mapping timeline every year explained facts rise and fall of the in to a on empire empires kingdom world expansion animation animated size territory biggest largest oldest first country countries without with no ancient peak borders geography'.split(' '));
const words = t => t.toLowerCase().normalize('NFKD').replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean);
// tags that say what THIS video is about first, general ones (history, maps, shorts ...) last
const COMMON = new Set('history,maps,geography,history facts,map animation,empire,did you know,world history,shorts,world map,geography facts,history maps,european history,map'.split(','));
const specificFirst = L => [...L.filter(t => !COMMON.has(t.toLowerCase())), ...L.filter(t => COMMON.has(t.toLowerCase()))];
async function trending(v) {
  const own = specificFirst((v.tags || []).map(String)).filter(t => !COMMON.has(t.toLowerCase())).filter(t => /^[\x20-\x7e]{4,40}$/.test(t));
  const empire = EMPIRE.test(String(v.title || ''));
  const seeds = [...own.slice(0, 4), ...(empire ? ['empires in history', 'history map'] : [])];
  const votes = {};
  const stop = Date.now() + 15000;
  await Promise.all(seeds.flatMap((q, i) => LANDS.map(async gl => {
    try {
      const r = await fetch(`https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=en&gl=${gl}&q=${encodeURIComponent(q)}`, { signal: AbortSignal.timeout(Math.max(1000, stop - Date.now())) });
      if (!r.ok) return;
      const base = new Set(words(q));
      (JSON.parse(Buffer.from(await r.arrayBuffer()).toString('latin1'))[1] || []).forEach((s, pos) => {
        if (!/^[\x20-\x7e]{4,48}$/.test(s)) return;
        const w = words(s);
        if (new Set(w).size < w.length) return;
        if (!w.every(x => base.has(x) || PLAIN.has(x)) || ![...base].filter(x => !PLAIN.has(x)).every(x => w.includes(x))) return;
        votes[s] = (votes[s] || 0) + (10 - Math.min(pos, 9)) * (i < 4 ? 2 : 1);
      });
    } catch (_) { /* no answer from this country */ }
  })));
  return Object.entries(votes).sort((a, b) => b[1] - a[1]).map(x => x[0]).slice(0, 8);
}
const cost = L => L.reduce((n, t) => n + t.length + (/\s/.test(t) ? 2 : 0) + 1, 0);
async function withKeywords(v) {
  const own = (v.tags || []).map(t => String(t).trim()).filter(Boolean).slice(0, 15);
  try {
    const title = String(v.title || ''), text = title + ' ' + String(v.description || '');
    let hot = [];
    try { hot = await trending(v); } catch (_) { /* go on with the owner's list */ }
    if (hot.length) console.log('Searched worldwide now: ' + hot.join(' | '));
    const add = [...hot];
    if (EMPIRE.test(text)) {
      for (const [re, L] of [...ONE, ANCIENT, SIZE]) if (re.test(title)) add.push(...L);
      const shift = new Date().getUTCDate() % MAP.length; // a different part of the general list every day
      add.push(...MAP.slice(shift), ...MAP.slice(0, shift));
    }
    const out = [], seen = new Set();
    for (const t of [...specificFirst(own).slice(0, 10), ...add]) {
      const k = t.toLowerCase();
      if (seen.has(k) || out.length >= 25 || cost([...out, t]) > 470) continue;
      seen.add(k); out.push(t);
    }
    return out;
  } catch (_) { return own; }
}
module.exports = { withKeywords, trending, cost };
