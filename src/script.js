'use strict';
// Picks the next empire and writes the narration (one line per map year) with Gemini, then fact-checks it.
const fs = require('fs');
const path = require('path');
const { ROOT, log } = require('./lib');
const { askJSON } = require('./gemini');

const HISTORY = path.join(ROOT, 'history.json');
const TOPICS = JSON.parse(fs.readFileSync(path.join(ROOT, 'topics.json'), 'utf8'));

function readHistory() { try { return JSON.parse(fs.readFileSync(HISTORY, 'utf8')); } catch (_) { return []; } }
function addHistory(entry) {
  const h = readHistory(); h.push(entry);
  fs.writeFileSync(HISTORY, JSON.stringify(h.slice(-500), null, 2));
}

const MAX_MAPS = 7; // week-1 style (14-20 Nov, 1,000-2,500 views each): up to 7 maps, ~45-60 s
// Every topic can be told 3 ways: the rise (start -> peak), the fall (peak -> end) and the whole story.
function angles(t) {
  const i = t.years.indexOf(t.peak);
  const out = [];
  // At most MAX_MAPS snapshot years per Short (week-1 style again, owner 27 Nov: "wesa he chaye jesy 1000+ view").
  const cap = ys => (ys.length > MAX_MAPS ? pickSpread(ys, MAX_MAPS, ys.includes(t.peak) ? t.peak : ys[0]) : ys);
  if (i >= 2) out.push({ angle: 'rise', years: cap(t.years.slice(0, i + 1)) });
  if (i >= 0 && t.years.length - i >= 3) out.push({ angle: 'fall', years: cap(t.years.slice(i)) });
  out.push({ angle: 'full', years: cap(t.years) });
  return out;
}
function pickSpread(ys, n, keep) {
  const idx = new Set([0, ys.length - 1, ys.indexOf(keep)]);
  for (let k = 1; idx.size < n && k < n; k++) idx.add(Math.round(k * (ys.length - 1) / (n - 1)));
  return [...idx].filter(i => i >= 0).sort((a, b) => a - b).map(i => ys[i]);
}

// "Made in <country>" Shorts (owner OK 29 Nov after a viral example with 6M+ views): famous companies of one country
// shown one by one on its map. One a day, in the 12:50 MY slot; company names only (no logos).
const BRANDS = [
  ['italy', 'Italy', 'ITALY', '🇮🇹'], ['japan', 'Japan', 'JAPAN', '🇯🇵'], ['germany', 'Germany', 'GERMANY', '🇩🇪'],
  ['korea', 'South Korea', 'SOUTH KOREA', '🇰🇷', 'Korea, Republic of'], ['usa', 'United States', 'USA', '🇺🇸'], ['france', 'France', 'FRANCE', '🇫🇷'],
  ['china', 'China', 'CHINA', '🇨🇳'], ['uk', 'United Kingdom', 'UK', '🇬🇧'], ['sweden', 'Sweden', 'SWEDEN', '🇸🇪'],
  ['switzerland', 'Switzerland', 'SWITZERLAND', '🇨🇭'], ['pakistan', 'Pakistan', 'PAKISTAN', '🇵🇰'], ['india', 'India', 'INDIA', '🇮🇳'],
  ['netherlands', 'Netherlands', 'NETHERLANDS', '🇳🇱'], ['turkey', 'Turkey', 'TURKEY', '🇹🇷'], ['spain', 'Spain', 'SPAIN', '🇪🇸'],
  ['taiwan', 'Taiwan', 'TAIWAN', '🇹🇼'], ['finland', 'Finland', 'FINLAND', '🇫🇮'], ['denmark', 'Denmark', 'DENMARK', '🇩🇰'],
  ['saudi', 'Saudi Arabia', 'SAUDI ARABIA', '🇸🇦'], ['uae', 'United Arab Emirates', 'UAE', '🇦🇪'], ['malaysia', 'Malaysia', 'MALAYSIA', '🇲🇾'],
  ['canada', 'Canada', 'CANADA', '🇨🇦'], ['austria', 'Austria', 'AUSTRIA', '🇦🇹'], ['brazil', 'Brazil', 'BRAZIL', '🇧🇷'],
// 5th value: the name in the border files when it differs (3 Dec: 'Korea, Republic of' ended up in a title)
].map(([id, country, label, flag, mapName]) => ({ id: `made_${id}`, country, label, flag, name: `famous companies made in ${label === 'USA' || label === 'UK' || label === 'UAE' ? 'the ' + label : country}`, names: [mapName || country] }));
const N_BRANDS = 6;
const brandPick = b => ({ topic: b, angle: 'brands', years: Array(N_BRANDS).fill(2010) });
function brandTurn() {
  const done = new Set(readHistory().map(h => h.topic));
  const left = BRANDS.filter(b => !done.has(b.id));
  if (!left.length) return null;
  const h = new Date().getUTCHours(); // the 12:50 MY slot runs at 04:50 UTC
  return process.env.FORCE_BRANDS === '1' || h === 4 || h === 5 ? brandPick(left[0]) : null;
}

// "<A> vs <B>" Shorts (2 Dec): the 1,000+ view Shorts were all FAMOUS empires on first use (Rome 2,505, Mongol 1,604,
// Ottoman 1,566, Qing 1,516...), and those first-time rises are used up. Rivals put two famous empires on one map
// (A red, B blue) so famous names come back with new content. Years: both empires exist in each one (checked in
// historical-basemaps on 2 Dec, both > 50,000 km2). One a day, in the 22:50 MY slot (14:50 UTC).
const RIVALS = [
  ['ottoman', 'russian', [1500, 1600, 1700, 1800, 1878, 1914]],
  ['ottoman', 'safavid', [1530, 1600, 1650, 1700, 1715]],
  ['spanish', 'portuguese', [1492, 1530, 1600, 1715, 1783, 1815]],
  ['mughal', 'safavid', [1530, 1600, 1650, 1700, 1715]],
  ['qing', 'russian', [1650, 1715, 1783, 1815, 1880, 1914]],
  ['ottoman', 'spanish', [1492, 1530, 1600, 1700, 1783, 1815]],
  ['holy_roman', 'french', [1492, 1530, 1600, 1650, 1700]],
  // 9 Dec: versus works only with famous pairs (Spain-Portugal 700, Ottoman-Spain 834 vs Mughal-Safavid 167, Qing-Russia 72).
  // Ottoman-Habsburg wars: both > 400,000 km2 in each of these years (checked in historical-basemaps on 9 Dec).
  ['ottoman', 'austria', [1700, 1783, 1815, 1914]],
  // 16 Dec: famous pair, checked in historical-basemaps on 16 Dec (km2, Rome / Persia): 100 BC 1.23M / 0.47M
  // ('Parthia'), 1 BC 4.27M / 1.92M, AD 100 4.59M / 1.75M, AD 200 4.87M / 1.67M, AD 300 4.26M / 2.01M (the
  // data splits Rome into the four tetrarchy shares in 300). The 4th value adds those data names for this Short only.
  ['roman', 'persia', [-100, -1, 100, 200, 300], {
    a: { names: ['Rome (Diocletianus)', 'Rome (Maximian)', 'Rome (Galerius)', 'Rome (Constantinus)'] },
    b: { names: ['Parthia'], label: 'PERSIA', name: 'Persia (the Parthian, then the Sasanian Empire)' } }],
  // 18 Dec: famous pairs are the only versus that work (Ottoman-Spain 1,081, Spain-Portugal 733) and the list was used up.
  // Years = snapshots where BOTH topics already have maps in topics.json (so both exist in historical-basemaps then).
  ['germany', 'french', [1700, 1783, 1815, 1914, 1938]],
  ['british', 'french', [1783, 1815, 1878, 1914, 1960]],
  // 19 Dec: Germany vs France got 392 views in 12 h (best Short of the week) and only British-French was left. Famous
  // rivalry (Austro-Prussian War 1866). Land checked in historical-basemaps on 19 Dec (km2, Habsburg Austria / Prussia-
  // Germany, same name lists as topics.json): 1783 0.66M / 0.18M, 1815 0.67M / 0.26M, 1880 0.60M / 0.51M, 1914 0.65M /
  // 3.25M (German Empire with its colonies). 1700 left out (Prussia 0.04M), 1920 left out (Austria 0.08M).
  ['austria', 'germany', [1783, 1815, 1880, 1914]],
  // 25 Dec: everything else is under 300 views a day after upload (rises 8-112, Peak Empires 114-151, True Size 54-90) and
  // the versus list was used up, so the picker went back to little-known rises. New FAMOUS pairs, land checked in
  // historical-basemaps on 25 Dec (million km2, A / B): USA-Spain 1.98/12.3 -> 9.26/0.62, Rome-Carthage 0.01/0.63 -> 0.52/0.09,
  // France-Russia 0.56/13.3 -> 11.2/21.5, Japan-Russia 0.36/16.4 -> 0.67/21.5, France-Spain 0.46/2.08 -> 11.2/0.84, USA-Russia
  // 1.98/16.4 -> 9.27/21.5, Austria-Russia 0.52/13.3 -> 0.65/21.5. British pairs left out: the data undercounts Britain before 1914.
  ['usa', 'spanish', [1783, 1800, 1815, 1878]],
  // 2 Jan 2027: versus is the 7 AM video every day. opt.focus = [lon0, lat0, lon1, lat1]: the picture stays on this part of the map (a whole-world view is tiny on a phone);
  // the land bar still counts all land. Close neighbours first, whole-world pairs last.
  // 2 Jan 19:40 MY (growth task): order for spacing (no empire twice in a row) and audience. Napoleon-Russia first. NEW Ottoman vs Mughal, land
  // checked in historical-basemaps on 2 Jan (million km2, Ottoman / Mughal): 1530 5.45/1.50, 1600 5.45/1.50, 1650 5.49/2.73, 1700 5.07/3.95 (1715 left out:
  // the Ottoman shape drops to 2.47 there, a data gap). No lead change, but the gap closes; huge Turkish, Indian and Pakistani audience.
  ['french', 'russian', [1700, 1783, 1815, 1914], { focus: [-10, 32, 62, 66] }],
  // Test 2 Jan (run 53291222424, upload=false): in 1530 the two names overlap on the map, so 1530 is left out.
  ['ottoman', 'mughal', [1600, 1650, 1700], { focus: [25, 5, 92, 48] }],
  ['japan', 'russian', [1800, 1878, 1900, 1914], { a: { label: 'JAPAN', name: 'Japan' }, focus: [100, 24, 158, 60] }],
  ['roman', 'carthage', [-400, -323, -300, -200], { a: { label: 'ROME', name: 'the Roman Republic' } }],
  ['usa', 'russian', [1800, 1815, 1878, 1900, 1914]],
  ['french', 'spanish', [1530, 1600, 1700, 1783, 1815, 1914]],
  ['austria', 'russian', [1700, 1783, 1815, 1880, 1914], { focus: [2, 36, 62, 66] }],
].map(([a, b, years, opt]) => ({ id: `vs_${a}_${b}`, a, b, years, opt: opt || {} }));
const topicById = id => TOPICS.find(t => t.id === id);
function versusPick(r) {
  const VS_LABEL = { russian: 'RUSSIAN EMPIRE', french: 'FRANCE' }; // short on-map names for the rivalry
  const lab = (t, o = {}) => ({ ...t, label: o.label || VS_LABEL[t.id] || t.label, name: o.name || t.name, names: [...t.names, ...(o.names || [])] });
  const A = lab(topicById(r.a), r.opt.a), B = lab(topicById(r.b), r.opt.b);
  return { topic: { id: r.id, label: A.label, name: `${A.name} and ${B.name}`, names: A.names, a: A, b: B, focus: r.opt.focus || null }, angle: 'versus', years: r.years };
}
function versusTurn() {
  const done = new Set(readHistory().map(h => h.topic));
  const left = RIVALS.filter(r => !done.has(r.id) && topicById(r.a) && topicById(r.b));
  if (!left.length) return null;
  const h = new Date().getUTCHours(); // the 02:50 MY slot runs at 18:50 UTC
  // 16 Dec: moved from the 22:50 MY slot (14:50 UTC) to 02:50 MY (18:50 UTC, public at once in the busiest US hours):
  // the same format did ~4x better there (Made-in at 18:50 UTC: Spain 1,013, Taiwan 916, Pakistan 194, Turkey 172;
  // at 04:50 / 14:50 UTC: 216, 131, 99, 847, 94, 124). Versus at 14:50 UTC had a median of 338.
  return process.env.FORCE_VERSUS === '1' || [18, 19, 0, 1].includes(h) ? /* 25 Dec: also the 08:50 MY slot, its Peak Empires sets are used up */ versusPick(left[0]) : null;
}

// "Countries and their biggest empire" (2 Dec): this exact phrase is a top YouTube search of the channel's viewers
// (Studio > Trends). Each Short shows 4 countries: the country today (blue), then its biggest empire at its peak (red).
// Pairs checked in historical-basemaps on 2 Dec (empire land / country land today, both from the same data): Mongolia x19,
// Italy x17, Spain x25, Netherlands x57, Turkey x7, France x22, Portugal x10, Uzbekistan x11, Japan x6, Iran x4,
// Austria x8, Tunisia x4, Cambodia x3, Poland x3, Sweden x2, Peru x1.7. Contested pairings (Greece/Macedon,
// Ukraine/Kievan Rus, Pakistan/Mughal) and pairs whose data undercounts the empire (UK/British) are left out on purpose.
// One a day in the 08:50 MY slot (00:50 UTC).
const BIGGEST = [
  ['big_1', [['Mongolia', 'mongol'], ['Italy', 'roman'], ['Spain', 'spanish'], ['Netherlands', 'dutch']]],
  ['big_2', [['Turkey', 'ottoman'], ['France', 'french'], ['Portugal', 'portuguese'], ['Uzbekistan', 'timurid']]],
  ['big_3', [['Japan', 'japan'], ['Iran', 'persia'], ['Austria', 'austria'], ['Tunisia', 'carthage']]],
  ['big_4', [['Cambodia', 'khmer'], ['Poland', 'poland'], ['Sweden', 'swedish'], ['Peru', 'inca']]],
  // added 3 Dec after big_1 got 430 views in its first ~15 h (best new Short that day): famous countries first
  ['big_5', [['Russia', 'russian'], ['China', 'qing'], ['Germany', 'holy_roman'], ['Thailand', 'siam']]],
  ['big_6', [['India', 'mughal'], ['Saudi Arabia', 'caliphates'], ['Mali', 'mali'], ['Lithuania', 'poland']]],
  // 9 Dec: 'countries' sets keep winning (big_6 847) while regional sets collapsed (Ancient 74, India 47 after ~1 day).
  // Land checked in historical-basemaps on 9 Dec: Greece x23 (Byzantine 600), Syria x8.7 (Umayyad capital Damascus),
  // Hungary x6.8 (Austria-Hungary 1914), Ecuador x8.9 (Inca, northern capital Quito).
  ['big_7', [['Greece', 'byzantine'], ['Syria', 'caliphates'], ['Hungary', 'austria'], ['Ecuador', 'inca']]],
  // 16 Dec: the 'countries' sets are still the best format (big_1-3, 5, 6: 850-1,002 views; ext_1914 900) and all were
  // used up, so the channel ran mostly Made-in (median 193). New set, checked in historical-basemaps on 16 Dec (empire
  // land / country land in 2010, same data): Egypt x1.8 (Fatimid Caliphate 1000, founded Cairo), Iraq x19 (Abbasid
  // Caliphate 800, capital Baghdad), Afghanistan x1.8 (Durrani Empire 1783, data name 'Afghanistan', capital Kandahar
  // then Kabul), Morocco x5.7 (Almoravid Empire 1100, capital Marrakesh). Left out: Egypt/ancient Egypt and Iraq/Assyria
  // (the data draws them smaller than the country today), Denmark-Norway 1000 (the data adds Greenland), Bulgaria
  // (the data's biggest First Bulgarian Empire is in 1000, not its real peak under Simeon).
  ['big_8', [['Egypt', 'fatimid'], ['Iraq', 'abbasid'], ['Afghanistan', 'durrani'], ['Morocco', 'almoravid']]],
  // 17 Dec: viral map Shorts of the last 7 days are 'Empires Then vs Now' (700K, 198K, 185K) and 'Countries and their
  // Biggest Empires' (207K), the same idea as this format, and big_8 was the last set. New set, checked in
  // historical-basemaps on 17 Dec (empire land / country land in 2010, same data): Belgium x77 (Belgian Congo 1914, data
  // SUBJECTO 'Belgium'; first, as the most surprising map = the hook), Tajikistan x11 (Samanid Empire 900; the Samanids
  // are Tajikistan's founding dynasty, its currency is the somoni), Turkmenistan x4.3 (Seljuk Empire 1100; founded by
  // Oghuz Turkmens, Sultan Sanjar's capital Merv is in Turkmenistan), Bangladesh x3.4 (Bengal Sultanate 1500, data name
  // 'Bengal'). Left out: Oman (the data draws Oman 1800/1815 smaller than today), Georgia 1200 (smaller), Burma (no
  // Taungoo empire in the data), Armenia (the data has only 1 BC, after Tigranes' peak), Nigeria/Sokoto (x1.1).
  ['big_9', [['Belgium', 'belgian'], ['Tajikistan', 'samanid'], ['Turkmenistan', 'seljuk'], ['Bangladesh', 'bengal']]],
  // 18 Dec 02:30 MY, owner: "empire maps ke views bilkul khatam ho rahy". Why: every 1,000+ view Short was a FAMOUS empire
  // (Rome 2,505, Mongol 1,604, Ottoman 1,566, Qing 1,516; biggest sets 850-1,000), and those sets ran out, so the
  // channel ran on Made-in (median ~190) and lesser-known topics (15-76 views on 16-17 Dec). Viral map Shorts this week
  // are "Empires Then vs Now" (700K / 198K / 185K). So the famous pairs come back in NEW groupings ("Then vs Now"),
  // each pair already checked in historical-basemaps above (big_1-big_7 notes). The narration is written fresh each time.
  ['big_10', [['Mongolia', 'mongol'], ['Turkey', 'ottoman'], ['Greece', 'byzantine'], ['Iran', 'persia']]],
  ['big_11', [['Italy', 'roman'], ['Russia', 'russian'], ['China', 'qing'], ['India', 'mughal']]],
  ['big_12', [['Netherlands', 'dutch'], ['Spain', 'spanish'], ['Portugal', 'portuguese'], ['France', 'french']]],
  ['big_13', [['Japan', 'japan'], ['Uzbekistan', 'timurid'], ['Iraq', 'abbasid'], ['Austria', 'austria']]],
  // 20 Dec: Then vs Now sets are still strong (big_11 760 at 32 h, big_12 766 at 8 h, named-country titles) and big_13 is
  // the last one, so from 22 Dec the 08:50 MY slot would fall back to Made-in (14-128 views this week). Same method as
  // big_10-13: new groupings of pairs already checked in historical-basemaps above (big_4-big_8 notes), country names
  // in the title. Famous countries first.
  ['big_14', [['Germany', 'holy_roman'], ['Sweden', 'swedish'], ['Poland', 'poland'], ['Saudi Arabia', 'caliphates']]],
  ['big_15', [['Egypt', 'fatimid'], ['Thailand', 'siam'], ['Cambodia', 'khmer'], ['Peru', 'inca']]],
  ['big_16', [['Hungary', 'austria'], ['Morocco', 'almoravid'], ['Afghanistan', 'durrani'], ['Mali', 'mali']]],
  // 4 Dec: "<region> empires at their greatest extent" (top searches: european countries at their greatest extent,
  // asian empires history map, history of european empires). 7 empires each at its peak, no country step.
  ['ext_europe', [[null, 'roman'], [null, 'spanish'], [null, 'french'], [null, 'holy_roman'], [null, 'austria'], [null, 'swedish'], [null, 'russian']], 'European'],
  ['ext_asia', [[null, 'mongol'], [null, 'qing'], [null, 'mughal'], [null, 'timurid'], [null, 'japan'], [null, 'khmer'], [null, 'maurya']], 'Asian'],
  ['ext_mideast_africa', [[null, 'persia'], [null, 'caliphates'], [null, 'ottoman'], [null, 'mamluk'], [null, 'carthage'], [null, 'mali'], [null, 'songhai']], 'Middle Eastern and African'],
  ['ext_ancient', [[null, 'egypt_ancient'], [null, 'assyria'], [null, 'persia'], [null, 'alexander'], [null, 'maurya'], [null, 'carthage'], [null, 'roman']], 'Ancient'],
  // 5 Dec: Biggest #3 814 views in 15 h (best of all new Shorts), so more sets
  ['ext_india', [[null, 'maurya'], [null, 'chola'], [null, 'delhi'], [null, 'vijayanagara'], [null, 'mughal'], [null, 'maratha']], 'Indian'],
  ['ext_medieval', [[null, 'carolingian'], [null, 'byzantine'], [null, 'kievan_rus'], [null, 'holy_roman'], [null, 'golden_horde'], [null, 'mamluk'], [null, 'venice']], 'Medieval'],
  // 9 Dec: regional sets are weaker than the 'countries' sets (European 535, Asian 127, Middle East & African 75),
  // so the sets with the most famous empires go first and the least known (Africa, Steppe) last.
  // 9 Dec 16:30 MY: regional sets now flop (Ancient 74, India 47), so the unused ones (Colonial, Sea, African, Steppe)
  // were removed; without a 'countries' set the biggest slots fall back to Made-in / the normal picker.
  ['ext_1914', [[null, 'russian'], [null, 'french'], [null, 'germany'], [null, 'austria'], [null, 'ottoman'], [null, 'japan'], [null, 'italy']], 'World War Era'],
].map(([id, pairs, region]) => ({ id, pairs, region }));
function biggestPick(b) {
  const steps = [];
  for (const [country, tid] of b.pairs) {
    const T = topicById(tid);
    if (!country) { steps.push({ kind: 'empire', label: tid === 'russian' ? 'RUSSIAN EMPIRE' : T.label, names: T.names, real_year: T.peak, empire: T.name, country: null }); continue; }
    steps.push({ kind: 'country', label: country.toUpperCase(), names: [country], real_year: 2010, country });
    steps.push({ kind: 'empire', label: T.label, names: T.names, real_year: T.peak, empire: T.name, country });
  }
  const label = b.region ? `${b.region.toUpperCase()} EMPIRES AT THEIR PEAK` : 'COUNTRIES & THEIR BIGGEST EMPIRE';
  return { topic: { id: b.id, label, name: b.region ? `${b.region.toLowerCase()} empires at their greatest extent` : 'countries and their biggest empires', names: [], region: b.region || null }, angle: 'biggest', years: steps.map((_, i) => i), steps };
}
function biggestTurn() {
  const done = new Set(readHistory().map(h => h.topic));
  const left = BIGGEST.filter(b => !done.has(b.id) && b.pairs.every(([, t]) => topicById(t)));
  if (!left.length) return null;
  const h = new Date().getUTCHours(); // the 08:50 MY slot runs at 00:50 UTC
  // 4 Dec: Biggest #1 922 views in 39 h, #2 448 in 15 h, ahead of Made in Germany 195 / South Korea 42 and versus
  // (303 / 41), so the 12:50 MY slot (04:50 UTC) also gets one while sets are left; Made-in is the fallback.
  return process.env.FORCE_BIGGEST === '1' || [0, 1, 4, 5].includes(h) ? biggestPick(left[0]) : null;
}

// "Where in the world is X banned?" world-map Shorts (12 Dec): the owner asked for the formats that go viral on map
// channels; Geo Map Animations' "Where in the World is Roblox BANNED? (2026 Map)" has 1.1M views (20x its median),
// YouTube BANNED 724K. Countries light up in red group by group, every fact is hand-checked in world_maps.json.
const WORLD = (() => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, 'world_maps.json'), 'utf8')).topics; } catch (_) { return []; } })();
function worldPick(w) {
  const steps = []; let acc = [];
  for (const g of w.groups) { acc = [...acc, ...g.names.filter(n => !acc.includes(n))]; steps.push({ kind: 'empire', real_year: 2010, names: acc.slice(), new_names: g.names, label: g.label, sub: g.sub, fact: g.fact }); }
  return { topic: { id: w.id, label: w.subject.toUpperCase(), name: w.q || `where ${w.subject} is banned`, names: [], world: w }, angle: 'world', years: steps.map((_, i) => i), steps };
}
function worldTurn() {
  const done = new Set(readHistory().map(h => h.topic));
  const left = WORLD.filter(w => !done.has(w.id));
  if (!left.length) return null;
  // owner 12 Dec: test 3-4 of these first, so two a day: 22:50 MY (public 05:00 MY) and 08:50 MY (public 01:45 MY)
  // owner 12 Dec evening: Roblox map 877 views in ~12 h vs Made-in 49-190, "Roblox wala he chalo": also the 12:50 MY slot
  const h = new Date().getUTCHours();
  return process.env.FORCE_WORLD === '1' || [18, 19].includes(h) ? worldPick(left[0]) : null; // 26 Dec (owner): the 02:50 MY slot (public 7 AM) instead of versus; Studio 'stayed to watch': Roblox map 46.5%, British vs French 27.4%
}

// 26 Dec (owner): "2 old and 2 new daily / purny wo dekhna jinke view zada hai 1000+ wo use karna old style". The two old-style slots
// (since 28 Dec all four: 02:50, 08:50, 12:50, 22:50 MY) tell the empires whose Short reached 1,000 views (order = best views, 26 Dec numbers).
// The SAME story told again is barely shown (Rome 2,513 -> 232, British 1,492 -> 9), a different story of the same empire does better
// (Roman full 1,430, Ottoman full 1,489). So: first a story (full / fall) this empire never had, then the rise that rested longest.
const HITS = ['roman', 'austria', 'mongol', 'delhi', 'ottoman', 'japan', 'qing', 'british', 'poland', 'spanish', 'germany', 'mughal', 'byzantine', 'russian', 'swedish', 'khmer', 'usa', 'portuguese', 'holy_roman', 'french', 'carolingian', 'songhai'];
// 28 Dec (owner: "ye jis style or format par bani wo acha hai isi par bani chaye", about Carolingian full, 863 views in 5 h): whole stories
// (angle full) that were never told, after those of HITS. Checked: every name exists in every one of its years.
// 28 Dec 19:30 MY (growth task): order by trend + audience size. 'How the Netherlands Accidentally Became Indonesia' 2.5M (Shorts since 20 Dec),
// India map Shorts 945K / 432K this week, while Mali full had 29 views in 8 h and Axum rise 34 in 7 days. Carthage last (engraving told it 26 Dec).
// 29 Dec 19:30 MY (growth task): mamluk first (Shorts since 22 Dec: "1 vs 24: The Ottoman Empire's Impossible War" 495K, "Mongol Empire" 291K,
// "Umayyad Caliphate" 237K; the Mamluks stopped the Mongols at Ain Jalut). chola moved back: src/fast-scripts.json tells Chola from 30 Dec,
// and the same empire twice in two days is barely shown.
const MORE = ['mali', 'golden_horde', 'dutch', 'maurya', 'safavid', 'vijayanagara', 'mamluk', 'venice', 'ethiopia', 'srivijaya', 'hittite', 'axum', 'ghana_empire', 'chola', 'carthage'];
function hitTurn() {
  if (process.env.FORCE_HIT !== '1' && ![18, 19, 14, 15, 0, 1, 4, 5].includes(new Date().getUTCHours())) return null;
  const same = id => (id === 'byz_ott' ? 'ottoman' : id), H = readHistory(), last = {}, did = {};
  for (const x of H) { const k = same(x.topic); last[k] = Math.max(last[k] || 0, Date.parse(x.date) || 0); (did[k] = did[k] || []).push(x.angle); }
  const days = id => (Date.now() - (last[id] || 0)) / 86400000;
  const list = a => a.map(id => TOPICS.find(t => t.id === id)).filter(Boolean), L = list(HITS);
  for (const angle of ['full', 'fall']) for (const t of angle === 'full' ? L.concat(list(MORE)) : L) {
    if (days(t.id) < 6 || (did[t.id] || []).includes(angle) || (angle === 'fall' && t.id === 'germany')) continue;
    const x = angle === 'fall' ? fallOf(t) : angles(t).find(q => q.angle === 'full' && q.years.length >= 4);
    if (x) return angle === 'fall' ? x : { topic: t, ...x };
  }
  const old = L.filter(t => days(t.id) >= 21).sort((p, q) => last[p.id] - last[q.id]);
  for (const t of old) { const x = riseOf(t, (did[t.id] || []).filter(q => q === 'rise').length); if (x) return x; }
  // 28 Dec: when all of these are used up, the whole story that rested longest (30 days or more), so that the slot never falls back to another format
  const again = L.concat(list(MORE)).filter(t => days(t.id) >= 30 && angles(t).some(q => q.angle === 'full' && q.years.length >= 4)).sort((p, q) => last[p.id] - last[q.id])[0];
  return again ? { topic: again, ...angles(again).find(q => q.angle === 'full') } : null;
}

function pickTopic(wanted) {
  if (wanted && /^(big|ext)_/.test(String(wanted).toLowerCase())) { const b = BIGGEST.find(x => x.id === String(wanted).toLowerCase()); if (b) return biggestPick(b); }
  if (wanted && String(wanted).toLowerCase().startsWith('made_')) { const b = BRANDS.find(x => x.id === String(wanted).toLowerCase()); if (b) return brandPick(b); }
  if (wanted && String(wanted).toLowerCase().startsWith('vs_')) { const r = RIVALS.find(x => x.id === String(wanted).toLowerCase()); if (r) return versusPick(r); }
  if (wanted && String(wanted).toLowerCase().startsWith('world_')) { const w = WORLD.find(x => x.id === String(wanted).toLowerCase()); if (w) return worldPick(w); }
  if (!wanted) { const b = (process.env.FORCE_VERSUS === '1' && versusTurn()) || hitTurn() || worldTurn() || biggestTurn() || brandTurn() || versusTurn(); if (b) return b; }
  const done = readHistory().map(h => `${h.topic}:${h.angle}`);
  const recent = readHistory().slice(-6).map(h => h.topic);
  const all = [];
  for (const t of TOPICS) for (const a of angles(t)) all.push({ topic: t, ...a });
  if (wanted) {
    const w = String(wanted).toLowerCase();
    const exact = TOPICS.find(t => t.id === w);
    if (exact && riseOf(exact, 0)) return riseOf(exact, readHistory().filter(h => h.topic === w && h.angle === 'rise').length);
    const hit = all.filter(x => x.topic.id === w || x.topic.name.toLowerCase().includes(w) || x.topic.label.toLowerCase().includes(w));
    if (hit.length) return hit.find(x => x.angle === 'rise') || hit.find(x => !done.includes(`${x.topic.id}:${x.angle}`)) || hit[0];
  }
  // 27 Nov data (44 Shorts): EVERY 'rise' Short (empire growing on the map) got 795-2,503 views, even little-known
  // empires (Khmer 1,157, Songhai 1,043, Srivijaya 892). 'full'/'fall' Shorts mostly got 100-900 (Spanish full 272,
  // Persia 6). From 20 Nov the picker ran out of rise stories and made only 'full' ones -> daily views fell.
  // A second RISE of a top empire still works (Ottoman 1,565 then 1,250). So now: only rise stories, every other
  // Short a famous empire, an empire rests REST_DAYS (default 6) before it comes back, least recently used first.
  const H = readHistory();
  const last = {}, count = {};
  const key = id => (id === 'byz_ott' ? 'ottoman' : id); // the same empire told twice
  for (const h of H) {
    const tm = Date.parse(h.date) || 0, k = key(h.topic);
    if (!(k in last) || tm > last[k]) last[k] = tm;
    if (h.angle === 'rise') count[h.topic] = (count[h.topic] || 0) + 1;
  }
  const rest = Number(process.env.REST_DAYS || 6) * 86400000;
  const FAMOUS = ['roman', 'ottoman', 'mongol', 'british', 'spanish', 'japan', 'qing', 'russian', 'mughal', 'usa',
    'austria', 'germany', 'poland', 'french', 'byz_ott', 'holy_roman', 'portuguese', 'swedish', 'india', 'china',
    'brazil', 'saudi', 'italy', 'kievan_rus'];
  const isF = id => FAMOUS.includes(id);
  const seen = x => key(x.topic.id) in last;
  const lastT = H.length ? H[H.length - 1].topic : null;
  const wantFamous = !lastT || !isF(lastT);
  const now = Date.now();
  const rises = TOPICS.map(t => riseOf(t, count[t.id] || 0)).filter(Boolean);
  const ready = rises.filter(x => !seen(x) || now - last[key(x.topic.id)] > rest);
  const score = x => (seen(x) ? last[key(x.topic.id)] : -1);
  // famous: the most popular first (Rome, Ottoman, Mongol, British...); others: never made first, then the oldest
  const byAge = (a, b) => (isF(a.topic.id) && isF(b.topic.id) ? FAMOUS.indexOf(a.topic.id) - FAMOUS.indexOf(b.topic.id) : score(a) - score(b) || TOPICS.indexOf(a.topic) - TOPICS.indexOf(b.topic));
  // 29 Nov data: a second rise Short of the same empire is often barely shown by YouTube (Rome 9 views, Mongol 3,
  // British 62 after a day) while empires never shown before do 270-660 (Assyria 656, Ottoman-3rd 466, Mamluk 432,
  // Venice 274 in 11 h). So empires that never had a rise Short always come first; repeats only when none is left.
  // 2 Dec: 3-map Shorts are only ~27-31 s and did badly (Siam 3 maps: 2 views in 15 h; Spanish fall 3 maps: 208) while
  // 50-60 s Shorts have the best median views (1,306). So a new rise or fall needs MIN_MAPS (default 4) maps.
  const minMaps = Number(process.env.MIN_MAPS || 4);
  const fresh = ready.filter(x => x.years.length >= minMaps).filter(x => !count[x.topic.id] && !(x.topic.id === 'ottoman' && count.byz_ott) && !(x.topic.id === 'byz_ott' && count.ottoman));
  // A famous empire whose rise was already shown can still get one FALL Short (a different, shrinking map). On the
  // famous turn these come first, because famous 2nd videos with a different story did well (Roman full 1,397,
  // Ottoman full 1,466, Byzantine full 1,265) while 2nd RISE videos were barely shown.
  const fallsDone = new Set(H.filter(h => h.angle === 'fall').map(h => key(h.topic)));
  const falls = TOPICS.filter(t => isF(t.id) && count[t.id] && !fallsDone.has(key(t.id))).map(fallOf).filter(Boolean)
    .filter(x => now - (last[key(x.topic.id)] || 0) > rest).filter(x => x.years.length >= minMaps);
  if (wantFamous && !fresh.some(x => isF(x.topic.id)) && falls.length) { falls.sort((a, b) => FAMOUS.indexOf(a.topic.id) - FAMOUS.indexOf(b.topic.id)); return falls[0]; }
  // No new rise left: a fall of a famous empire, else a "Made in <country>" Short (Made in Italy 625 and Japan 599
  // views by 2 Dec, more than the latest rises: Kievan Rus 271, Italy 296, Chile 135), never a repeat rise.
  if (!wanted && !fresh.length) {
    if (falls.length) { falls.sort((a, b) => FAMOUS.indexOf(a.topic.id) - FAMOUS.indexOf(b.topic.id)); return falls[0]; }
    const doneB = new Set(H.map(h => h.topic)), b = BRANDS.find(x => !doneB.has(x.id));
    if (b) return brandPick(b);
  }
  const base = fresh.length ? fresh : ready;
  let pool = base.filter(x => isF(x.topic.id) === wantFamous);
  if (!pool.length) pool = base;
  if (!pool.length) { const recent = H.slice(-8).map(h => h.topic); pool = rises.filter(x => !recent.includes(x.topic.id)).sort((a, b) => score(a) - score(b)); return pool[0] || rises[0]; }
  pool.sort(byAge);
  return pool[0];
}

// The decline story of an empire: from its peak to its last map (needs 3+ maps from the peak on).
function fallOf(t) {
  const i = t.years.indexOf(t.peak);
  if (i < 0 || t.years.length - i < 3) return null;
  let ys = t.years.slice(i);
  if (ys.length > MAX_MAPS) ys = pickSpread(ys, MAX_MAPS, t.peak);
  return { topic: t, angle: 'fall', years: ys };
}

// The growth story of an empire: from its first map to its peak (needs 3+ maps before the peak, so the land visibly grows).
// A repeat uses the last maps before the peak (the big expansion) so it does not look the same as the first one.
function riseOf(t, made) {
  const i = t.years.indexOf(t.peak);
  if (i < 2) return null;
  let ys = t.years.slice(0, i + 1);
  if (ys.length > MAX_MAPS) ys = made % 2 ? ys.slice(-MAX_MAPS) : pickSpread(ys, MAX_MAPS, t.peak);
  return { topic: t, angle: 'rise', years: ys };
}

const yearText = y => (y < 0 ? `${-y} BC` : y < 1000 ? `${y} AD` : String(y));
// Earlier Shorts about the same empire (28 Nov: a repeat Rome Short reused the 14 Nov hook "How Rome Conquered the
// Ancient World" and got 3 views in 15 h, so a repeat must look and sound clearly new).
const pastOf = id => { const same = id === 'byz_ott' || id === 'ottoman' ? ['ottoman', 'byz_ott'] : [id]; return readHistory().filter(h => same.includes(h.topic)).map(h => h.title).filter(Boolean); };
const recentTitles = () => { const t = readHistory().slice(-12).map(h => h.title).filter(Boolean); return t.length ? ` (recent: ${t.map(x => `"${x}"`).join(', ')})` : ''; };

function brandPrompt(p) {
  const n = p.years.length, c = p.topic.country, lab = p.topic.label;
  return `You write narration for "Empire Maps", a YouTube Shorts channel of animated maps. This Short is "Made in ${lab}": ${n} world-famous companies from ${c}, shown one by one on the map of ${c} at the city where each one has its headquarters.
Write:
- "lines": exactly ${n + 1} narration lines.
  * Line 1 is the hook AND the first company, e.g. "You use these brands every day. Number one: Ferrari, born in Maranello in 1947."
  * Lines 2 to ${n}: one company each, in order: its name, its home city, what it makes, and one surprising TRUE fact.
  * The last line: one strong closing sentence, then ask viewers which country should be next.
  * 10 to 18 words per line. ${Math.round((n + 1) * 13)} to ${Math.round((n + 1) * 16)} words in total. Simple, vivid English.
  * Only very well-known companies that were really founded in ${c} and still have their headquarters there; ${n} DIFFERENT companies, different industries, best known first. No alcohol, tobacco, gambling or weapons companies. No politics. Only facts you are sure of: no statistics (no tons, revenue, sales or employee numbers); a founding year only if you are certain.
- "scenes": exactly ${n} objects in the same order: {"markers": [{"name": "company name, max 18 characters", "lat": number, "lon": number}], "arrow": null}. The marker is the company's headquarters city (real decimal coordinates inside ${c}).
- "hook_text": the on-screen title, 2 to 5 words, e.g. "MADE IN ${lab}".
- "title": YouTube title under 70 characters with ${p.topic.flag} at the end, it must contain "Made in ${lab === 'USA' || lab === 'UK' || lab === 'UAE' ? 'the ' + lab : c}" (e.g. "Famous Brands Made in ${c} ${p.topic.flag}"). Do not copy these recent titles${recentTitles()}.
- "description": 2 short sentences about the video, then a blank line, then 4 hashtags (#madein${c.replace(/[^A-Za-z]/g, '').toLowerCase()} #brands #maps #shorts).
- "tags": 10 to 14 search tags.
Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
}

function versusPrompt(p) {
  const A = p.topic.a, B = p.topic.b, n = p.years.length, ys = p.years.map(yearText).join(', ');
  return `You write narration for "Empire Maps", a YouTube Shorts channel of animated history maps.
This Short is a RIVALRY: ${A.name} (shown in RED) versus ${B.name} (shown in BLUE), drawn on the same map at these snapshot years, one after another: ${ys}. A bar on screen shows which one held more land each year.
Write:
- "lines": exactly ${n + 1} narration lines. Line 1 goes with the map of ${yearText(p.years[0])}, line 2 with ${yearText(p.years[1])}, and so on; the LAST line is extra and goes with the final map.
  * Line 1 is the hook: set up the rivalry so people stay, e.g. "Two empires, one border, four hundred years of war. Who really came out on top?"
  * Each middle line starts with its year ("By 1600, ...") and says what happened between the two rivals around then: wars, treaties, lost or won lands, famous rulers. Name real places, battles and rulers. Never name a colour. Never talk about "this map" showing something else than the two rivals.${p.topic.focus ? ` The picture shows only longitudes ${p.topic.focus[0]} to ${p.topic.focus[2]} and latitudes ${p.topic.focus[1]} to ${p.topic.focus[3]}: every place, marker and arrow must lie inside it.` : ''}
  * The last line says who ended up stronger by the final map, in one strong sentence, then asks viewers which rivalry they want next.
  * 10 to 18 words per line. ${Math.round((n + 1) * 13)} to ${Math.round((n + 1) * 16)} words in total. Simple, vivid English, like a great documentary narrator.
  * Only well-known, true history. No made-up numbers, no area or population numbers. Neutral tone: no praise or hate of any religion, nation or people.
- "scenes": exactly ${n} objects, one per snapshot year, in order: {"markers": [up to 2 famous cities or battle sites the line talks about, each {"name": "short name", "lat": number, "lon": number}], "arrow": null or {"from": {"lat","lon"}, "to": {"lat","lon"}} for a famous campaign in that line}. Real decimal coordinates.
- "hook_text": the on-screen title, 3 to 6 words, e.g. "${A.label} VS ${B.label}".
- "title": YouTube title under 70 characters with 1 emoji at the end, searchable: both best-known names with "vs", e.g. "Ottoman Empire vs Russian Empire: Who Was Bigger? ⚔️". Do not copy these recent titles${recentTitles()}.
- "description": 2 short sentences about the video; the first one should name both empires and say "expansion map" or "at their greatest extent" naturally (what viewers search). Then a blank line, then 4 hashtags (#history #maps #shorts and one about the rivalry).
- "tags": 10 to 14 search tags. Include: "<A> vs <B>", "<A> expansion map", "<B> expansion map", "history of european empires" or "asian empires history map" (whichever fits), "biggest empires in history", "empire map".
Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
}

function extentPrompt(p) {
  const n = p.steps.length, R = p.topic.region;
  const list = p.steps.map((s, i) => `  map ${i + 1}: ${s.empire} at its greatest extent, around ${yearText(s.real_year)}`).join('\n');
  return `You write narration for "Empire Maps", a YouTube Shorts channel of animated history maps.
This Short is "${R} Empires at Their Greatest Extent": one empire after another, each shown in RED at its peak. The maps, in order:
${list}
Write:
- "lines": exactly ${n + 1} narration lines, one per map in order, plus one extra closing line.
  * Line 1 opens with a short hook, then names the first empire, e.g. "These ${R.toLowerCase()} empires once ruled huge parts of the world. First, ..." (do not copy).
  * Each line names its empire, its peak year and one vivid true fact about how far it reached (a famous ruler, capital or border).
  * The closing line asks which empire was the greatest and to say it in the comments.
  * 9 to 16 words per line. ${Math.round((n + 1) * 11)} to ${Math.round((n + 1) * 14)} words in total. Simple, vivid English.
  * Never give area, population or other numbers except well-known years. Neutral tone: no praise of conquest, no insults to any nation, religion or people.
- "scenes": exactly ${n} objects in order: {"markers": [at most 1 capital of that empire, {"name": "short name", "lat": number, "lon": number}], "arrow": null}.
- "hook_text": the on-screen title, exactly "${R.toUpperCase()} EMPIRES AT THEIR PEAK".
- "title": YouTube title under 70 characters with 1 emoji at the end, e.g. "${R} Empires at Their Greatest Extent 🗺️". Do not copy these recent titles${recentTitles()}.
- "description": 2 short sentences naming the empires, using the phrases "at their greatest extent" and "${R.toLowerCase()} empires history map". Then a blank line, then 4 hashtags (#history #maps #shorts #empires).
- "tags": 10 to 14 search tags, including "${R.toLowerCase()} empires at their greatest extent", "history of ${R.toLowerCase()} empires", "${R.toLowerCase()} empires history map", "biggest empires in history", and each empire's name with "map".
Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
}

function biggestPrompt(p) {
  if (p.topic.region) return extentPrompt(p);
  const n = p.steps.length;
  // 17 Dec: 82k views but 60 subs, so a series follow line names the next part, but only when that set really exists.
  const doneIds = new Set(readHistory().map(h => h.topic));
  const nextSet = BIGGEST.find(b => !b.region && b.id !== p.topic.id && !doneIds.has(b.id) && b.pairs.every(([, t]) => topicById(t)));
  const nextPart = nextSet ? nextSet.id.split('_')[1] : null;
  const list = p.steps.map((s, i) => `  map ${i + 1}: ${s.kind === 'country' ? `${s.country} today (its borders in 2010, BLUE)` : `${s.empire} at its peak around ${yearText(s.real_year)} (RED) — the biggest empire tied to ${s.country}`}`).join('\n');
  return `You write narration for "Empire Maps", a YouTube Shorts channel of animated history maps.
This Short is "Countries and Their Biggest Empire": for each of 4 countries the map first shows the country today, then grows into its biggest historical empire. The maps, in order:
${list}
Write:
- "lines": exactly ${n + 1} narration lines, one per map in order, plus one extra closing line.
  * Line 1 is a surprising hook about the FIRST country (it comes first on purpose: its jump is the most surprising), then names it, e.g. "This small country once ruled land far bigger than itself. This is Belgium today." (do not copy).
  * A country line is short: it names the country as it is today, e.g. "Now look at Spain today, small corner of Europe."
  * The next empire line names the empire and says one vivid true fact about how big or far it reached at its peak, with a famous ruler or city when it helps. Never give area, population or other numbers except well-known years.
  * The closing line asks which country's empire viewers want next.${nextPart ? ` Then it says Part ${nextPart} comes tomorrow, so follow to see it.` : ''}
  * 7 to 14 words per line. ${Math.round((n + 1) * 10)} to ${Math.round((n + 1) * 13)} words in total. Simple, vivid English.
  * Neutral tone: no praise of conquest, no insults to any nation, religion or people.
- "scenes": exactly ${n} objects in order: {"markers": [at most 1 famous capital or city of that map, {"name": "short name", "lat": number, "lon": number}], "arrow": null}.
- "hook_text": the on-screen title, exactly "COUNTRIES & THEIR BIGGEST EMPIRE".
- "title": YouTube title under 70 characters with 1 emoji at the end that NAMES THE 4 COUNTRIES in map order, e.g. "Then vs Now: Belgium, Tajikistan, Turkmenistan & Bangladesh 🗺️" (19 Dec: viral map Shorts this week name the countries: "Portugal vs Brazil, Belgium vs DR Congo & Italy vs Libya: Empires" 110K, "Empires Then vs Now" 220K, while our "Countries and Their Biggest Empire (Part N)" titles got 56-268). If all 4 names do not fit, use "How Big Were <Country1>, <Country2> & More at Their Peak? 🗺️". Do not copy these recent titles${recentTitles()}.
- "description": 2 short sentences naming the 4 countries and empires, using the phrases "countries and their biggest empire" and "at its greatest extent". Then a blank line, then 4 hashtags (#history #maps #shorts #empires).
- "tags": 10 to 14 search tags, including "countries and their biggest empire", "biggest empires in history", "empire at its greatest extent", "history of empires", and each empire's name with "map".
Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
}

function worldPrompt(p) {
  const w = p.topic.world, n = p.steps.length;
  const list = p.steps.map((st, i) => `  map ${i + 1}: ${st.label} lights up in red. FACT: ${st.fact}`).join('\n');
  // 26 Dec: any surprising "where in the world" question about today's world, not only bans (topics with a "q" in world_maps.json)
  if (w.q) return `You write narration for "Empire Maps", a YouTube Shorts channel of animated maps.
This Short answers "${w.q}" on a world map where countries light up in red, group by group:
${list}
Extra fact for the closing line: ${w.closing_fact}
Write:
- "lines": exactly ${n + 1} narration lines, one per map in order, plus one closing line.
  * Line 1 is a strong, surprising hook AND the first group, e.g. "${w.hook_example}" (do not copy).
  * Each line names its countries and tells ONLY the FACT given for that map, in your own vivid words. Do not add any other dates, numbers, reasons or countries.
  * The closing line uses the extra fact, then asks viewers: ${w.ask}
  * 9 to 17 words per line. ${Math.round((n + 1) * 11)} to ${Math.round((n + 1) * 15)} words in total. Simple, punchy English.
  * Neutral tone: report the facts, never praise or insult any country, company, people or government.
- "scenes": exactly ${n} objects: {"markers": [], "arrow": null}.
- "hook_text": exactly "${w.hook_text}".
- "title": YouTube title under 60 characters that asks or teases exactly this question truthfully, e.g. "${w.title_example}". Do not copy these recent titles${recentTitles()}.
- "description": 2 short sentences about exactly this map, then a blank line, then 4 hashtags (${w.hashtags} #maps #shorts).
- "tags": 10 to 14 search tags about this question, including ${w.tags.map(t => `"${t}"`).join(', ')}, "geography facts", "world map".
Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
  return `You write narration for "Empire Maps", a YouTube Shorts channel of animated maps.
This Short is "Where in the World is ${w.subject} BANNED? (${w.as_of.split(' ').pop()} Map)": a world map where the countries that block ${w.subject} light up in red, group by group:
${list}
Extra fact for the closing line: ${w.closing_fact}
Write:
- "lines": exactly ${n + 1} narration lines, one per map in order, plus one closing line.
  * Line 1 is a strong hook AND the first group, e.g. "Millions use ${w.subject} every day, but in some countries it is banned. First, ..." (do not copy).
  * Each line names its countries and tells ONLY the FACT given for that map, in your own vivid words. Do not add any other dates, numbers, reasons or countries.
  * The closing line uses the extra fact, then asks viewers in which country they live and whether it works there.
  * 9 to 17 words per line. ${Math.round((n + 1) * 11)} to ${Math.round((n + 1) * 15)} words in total. Simple, punchy English.
  * Neutral tone: report the facts, never praise or insult any country or government.
- "scenes": exactly ${n} objects: {"markers": [], "arrow": null}.
- "hook_text": exactly "${w.hook_text}".
- "title": YouTube title under 70 characters, e.g. "Where in the World is ${w.subject} BANNED? (${w.as_of.split(' ').pop()} Map) 🚫". Do not copy these recent titles${recentTitles()}.
- "description": 2 short sentences (the first one contains "where ${w.subject} is banned" naturally), then a blank line, then 4 hashtags (#${w.subject.replace(/[^A-Za-z]/g, '').toLowerCase()} #banned #maps #shorts).
- "tags": 10 to 14 search tags, including "where is ${w.subject.toLowerCase()} banned", "${w.subject.toLowerCase()} banned countries", "countries that banned ${w.subject.toLowerCase()}", "${w.subject.toLowerCase()} ban map".
Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
}

function prompt(p) {
  if (p.angle === 'world') return worldPrompt(p);
  if (p.angle === 'brands') return brandPrompt(p);
  if (p.angle === 'biggest') return biggestPrompt(p);
  if (p.angle === 'versus') return versusPrompt(p);
  const ys = p.years.map(yearText).join(', ');
  const story = { rise: `how ${p.topic.name} grew from small beginnings to its peak`, fall: `how ${p.topic.name} shrank and fell after its peak`, full: `the whole rise and fall of ${p.topic.name}` }[p.angle];
  return `You write narration for "Empire Maps", a YouTube Shorts channel of animated history maps (like Kings and Generals, but 50 seconds).
The video shows the borders of ${p.topic.name} on a map at these snapshot years, one after another: ${ys}.
Story of this video: ${story}.

Write:
- "lines": exactly ${p.years.length + 1} narration lines. Line 1 goes with the map of ${yearText(p.years[0])}, line 2 with ${yearText(p.years[1] ?? p.years[0])}, and so on; the LAST line is extra and goes with the final map.
  * Line 1 is the hook: it must make people stay (surprise, contrast or a question), e.g. "In 1300, Moscow was a small town. 600 years later, it ruled a sixth of the world."
  * Each middle line starts with its year ("By 1530, ...", "In 1700, ...") and says what changed on the map around that time: conquests, wars, losses, who they fought. Name real places and real rulers.
  * The last line lands the story in one strong sentence, then asks the viewer a question to answer in the comments.
  * 10 to 18 words per line. ${Math.round((p.years.length + 1) * 13)} to ${Math.round((p.years.length + 1) * 16)} words in total. Simple, vivid English, like a great documentary narrator.
  * Only well-known, true history. No made-up numbers. Dates must match the snapshot years. Neutral tone: no praise or hate of any religion, nation or people.
- "scenes": exactly ${p.years.length} objects, one per snapshot year, in order: {"markers": [up to 2 famous cities or battle sites that the line for that year talks about, each {"name": "short name", "lat": number, "lon": number}], "arrow": null or {"from": {"lat","lon"}, "to": {"lat","lon"}} for a famous campaign or conquest in that line}. Coordinates must be real (decimal degrees).
${pastOf(p.topic.id).length ? `IMPORTANT: this channel already has Shorts about this empire: ${pastOf(p.topic.id).map(x => `"${x}"`).join(", ")}. This one must feel NEW: a different hook line, different rulers, battles and turning points, and a title and hook_text that share no phrase with those.\n` : ""}- "hook_text": the on-screen title, 4 to 7 words, a curiosity title different from line 1 and from every earlier title of this empire (e.g. "From One City to Three Continents", "The Empire That Ruled 3 Continents").
- "title": YouTube title under 70 characters with 1 emoji at the end. Use the format that works best on this channel (its top Shorts, 1,200-2,500 views each): "How [the] <Empire> <strong verb phrase>", e.g. "How the Mongol Empire Rose to Greatness 🐎", "How Poland-Lithuania Became Europe's Superpower ⚔️", "How the Khmer Empire Took Over Southeast Asia 🗺️" (never copy an example or an earlier title). Put the empire's best-known name first so it is searchable. Do NOT start with "Rise and Fall" or "Why". Do not copy these recent titles word for word${recentTitles()}.
- "description": 2 short sentences about the video; the first one must contain the phrase "${p.topic.label.toLowerCase().replace(/\b\w/g, ch => ch.toUpperCase())} expansion map" or "at its greatest extent" naturally (these are what viewers type into YouTube search). Then a blank line, then 4 hashtags (#history #maps #shorts and one about the empire).
- "tags": 10 to 14 search tags. Include these real top searches of this channel's viewers, adapted to the empire: "<empire> expansion map", "<empire> map history", "<empire> at its greatest extent", "history of empires", "biggest empires in history", "empire map".

Return ONLY JSON: {"lines": [...], "scenes": [...], "hook_text": "...", "title": "...", "description": "...", "tags": [...]}`;
}

function checkPrompt(p, s) {
  if (p.angle === 'brands') return `You are a careful fact-checker. These narration lines present famous companies from ${p.topic.country}, one per line (the last line is a closing line):
${JSON.stringify(s.lines, null, 1)}

Fix any line with a wrong fact: wrong home city or country of headquarters, wrong founding year, wrong product, or an exaggeration presented as fact. Keep the same number of lines, the same companies in the same order, the same style and about the same length (10 to 18 words each). Keep correct lines exactly as they are.
Return ONLY JSON: {"lines": [...], "changed": number of lines you changed}`;
  return `You are a careful history fact-checker. These narration lines go with maps of ${p.angle === 'biggest' ? p.steps.map(st => st.kind === 'country' ? `${st.country} today` : `${st.empire} at its peak (${yearText(st.real_year)})`).join(', then ') : `${p.topic.name} at the years ${p.years.map(yearText).join(', ')}`} (the last line is a closing line).
${JSON.stringify(s.lines, null, 1)}

Fix any line that has a wrong fact, a wrong date, an exaggeration presented as fact, or that does not fit its year. Keep the same number of lines, the same style and about the same length (10 to 18 words each). Keep correct lines exactly as they are.
Return ONLY JSON: {"lines": [...], "changed": number of lines you changed}`;
}

const num = v => (typeof v === 'number' ? v : Number(v));
function cleanScenes(raw, n) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const s = (raw || [])[i] || {};
    const ok = m => m && Number.isFinite(num(m.lat)) && Number.isFinite(num(m.lon)) && Math.abs(num(m.lat)) <= 85 && Math.abs(num(m.lon)) <= 180;
    const markers = (s.markers || []).filter(ok).slice(0, 2).map(m => ({ name: String(m.name || '').slice(0, 22), lat: num(m.lat), lon: num(m.lon) }));
    const arrow = s.arrow && ok(s.arrow.from) && ok(s.arrow.to) ? { from: { lat: num(s.arrow.from.lat), lon: num(s.arrow.from.lon) }, to: { lat: num(s.arrow.to.lat), lon: num(s.arrow.to.lon) } } : null;
    out.push({ markers, arrow });
  }
  return out;
}

function validate(p, s) {
  const n = p.years.length;
  const lines = (s.lines || []).map(l => String(l).replace(/\s+/g, ' ').trim()).filter(Boolean);
  if (lines.length !== n + 1) throw new Error(`need ${n + 1} lines, got ${lines.length}`);
  const words = lines.join(' ').split(' ').length;
  if (words < (n + 1) * 9 || words > (n + 1) * 19) throw new Error(`script is ${words} words`);
  const hook = String(s.hook_text || '').trim();
  if (!hook || hook.split(/\s+/).length > 9) throw new Error('bad hook_text');
  const norm = x => String(x).toLowerCase().replace(/[^a-z0-9 ]/g, '').trim();
  const old = pastOf(p.topic.id).map(norm);
  if (old.includes(norm(hook)) || old.includes(norm(s.title || ''))) throw new Error('title or hook repeats an earlier Short of this empire');
  // 17 Dec: big_8 came out as "(Part 1)"; a series needs the right part number, so it is set here, not by the model.
  let title = String(s.title || hook);
  if (p.angle === 'biggest' && /^big_\d+$/.test(p.topic.id)) {
    const part = `(Part ${p.topic.id.split('_')[1]})`;
    title = /\(Part \d+\)/i.test(title) ? title.replace(/\(Part \d+\)/i, part) : `${title} ${part}`;
  }
  return {
    lines, hook_text: hook,
    title: title.slice(0, 95),
    description: String(s.description || '').trim(),
    tags: (Array.isArray(s.tags) ? s.tags : []).map(String).slice(0, 15),
    scenes: cleanScenes(s.scenes, n),
  };
}

async function writeScript(wanted) {
  const p = pickTopic(wanted);
  log(`Topic: ${p.topic.name} (${p.angle}: ${p.angle === 'world' ? p.steps.map(st => st.label).join(' | ') : p.years.map(yearText).join(', ')})`);
  let last;
  // Gemini is sometimes overloaded for a few minutes (HTTP 503 on every model, 24 Nov 22:50 MY Short lost). Busy
  // errors get up to 6 tries with growing waits (about 12 minutes in all); a bad script still gets 3 tries.
  let bad = 0;
  for (let a = 1; a <= 6; a++) {
    try {
      const s = validate(p, await askJSON(prompt(p), { temperature: 0.8 }));
      if (p.angle !== 'world') try {
        const c = await askJSON(checkPrompt(p, s), { temperature: 0.2 });
        if (Array.isArray(c.lines) && c.lines.length === s.lines.length) {
          if (c.changed) log(`Fact-check changed ${c.changed} line(s)`);
          s.lines = c.lines.map(l => String(l).replace(/\s+/g, ' ').trim());
        }
      } catch (e) { log('Fact-check skipped: ' + e.message); }
      return finish(p, s);
    } catch (e) {
      last = e; log(`Script attempt ${a} not usable (${String(e.message).slice(0, 160)})`);
      const busy = /HTTP (5\d\d|429)/.test(e.message);
      if (!busy && ++bad >= 3) break;
      if (busy && a < 6) await new Promise(r => setTimeout(r, 30000 * a));
    }
  }
  throw last;
}

function finish(p, s) {
  let scenes = p.years.map((y, i) => ({ year: y, ...s.scenes[i] }));
  scenes.push({ year: p.years[p.years.length - 1], markers: [], arrow: null }); // closing line on the last map
  if (p.angle === 'biggest') {
    // scene "year" is the step number; the real map year, names and label travel with each step
    scenes = scenes.map(sc => { const st = p.steps[sc.year]; return { ...sc, arrow: null, real_year: st.real_year, names: st.names, label: st.label, kind: st.kind }; });
  }
  if (p.angle === 'world') {
    scenes = scenes.map(sc => { const st = p.steps[sc.year]; return { ...sc, markers: [], arrow: null, real_year: 2010, names: st.names, new_names: st.new_names, label: st.label, sub: st.sub, kind: 'empire' }; });
  }
  if (p.angle === 'brands') {
    // every company stays on the map after its line; the current one pulses with a big label
    const cur = scenes.map(sc => (sc.markers || []).slice(0, 1));
    scenes = scenes.map((sc, i) => ({ ...sc, arrow: null, brand: (cur[i][0] || {}).name || '', markers: [...cur.slice(0, i).flat().map(m => ({ ...m, old: true })), ...cur[i]] }));
  }
  let credit = 'Map borders: historical-basemaps by André Ourednik (GPL-3.0). Narration: AI voice.';
  if (p.angle === 'world') credit = `Status as of ${p.topic.world.as_of}. Sources: ${p.topic.world.sources.join(' ')}\n${credit}`;
  const vs = p.angle === 'versus';
  return {
    topic: { id: p.topic.id, label: vs ? p.topic.a.label : p.topic.label, name: p.topic.name, names: vs ? p.topic.a.names : p.topic.names, ...(p.angle === 'world' ? { legend: p.topic.world.legend, as_of: p.topic.world.as_of, total_label: p.topic.world.total_label || '' } : {}) },
    ...(vs ? { topic2: { id: p.topic.b.id, label: p.topic.b.label, names: p.topic.b.names }, focus: p.topic.focus || null } : {}),
    angle: p.angle, years: p.years, mode: p.angle === 'brands' ? 'brands' : vs ? 'versus' : p.angle === 'biggest' ? 'biggest' : p.angle === 'world' ? 'world' : 'map',
    lines: s.lines, scenes, hook_text: s.hook_text,
    title: s.title, description: `${s.description}\n\n${credit}`.trim(), tags: s.tags,
  };
}

module.exports = { BRANDS, RIVALS, writeScript, readHistory, addHistory, pickTopic, finish, TOPICS };
