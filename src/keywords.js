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
const cost = L => L.reduce((n, t) => n + t.length + (/\s/.test(t) ? 2 : 0) + 1, 0);
function withKeywords(v) {
  const own = (v.tags || []).map(t => String(t).trim()).filter(Boolean).slice(0, 15);
  try {
    const title = String(v.title || ''), text = title + ' ' + String(v.description || '');
    if (!EMPIRE.test(text)) return own;
    const add = [];
    for (const [re, L] of [...ONE, ANCIENT, SIZE]) if (re.test(title)) add.push(...L);
    const shift = new Date().getUTCDate() % MAP.length; // a different part of the general list every day
    add.push(...MAP.slice(shift), ...MAP.slice(0, shift));
    const out = [], seen = new Set();
    for (const t of [...own.slice(0, 10), ...add]) {
      const k = t.toLowerCase();
      if (seen.has(k) || out.length >= 25 || cost([...out, t]) > 470) continue;
      seen.add(k); out.push(t);
    }
    return out;
  } catch (_) { return own; }
}
module.exports = { withKeywords, cost };
