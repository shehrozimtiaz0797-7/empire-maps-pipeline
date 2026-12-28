'use strict';
// The old map style with a fast start (owner, 29 Dec 2026: "hn sai hai"; Studio showed that 70-78% swiped the slow start away).
// Used for the 02:50 and 12:50 MY runs (public 7 AM and 7 PM) from 30 Dec 2026; the other two runs stay as they were, to compare "Stayed to watch".
// Every problem here is thrown to make-video.js, which then makes the Short the old way, so no slot is lost.
const fs = require('fs');
const path = require('path');
const { ROOT, env, log, run, duration, PYTHON } = require('./lib');
const { askJSON } = require('./gemini');

const FROM = Date.parse('2026-12-30T00:00:00+08:00'), HOURS = ['02', '12'];
function on() {
  if (env('FAST') === 'force') return true;
  if (env('FAST') === 'off' || Date.now() < FROM) return false;
  return HOURS.includes(new Date(Date.now() + 8 * 3600e3 - 20 * 60e3).toISOString().slice(11, 13));   // the same slot rule as the workflow gate
}
const yt = y => (y < 0 ? `${-y} BC` : y < 1000 ? `${y} AD` : String(y));

async function plan(script) {
  if (script.mode !== 'map') throw new Error('not a map story');
  const T = JSON.parse(fs.readFileSync(path.join(ROOT, 'topics.json'), 'utf8')).find(x => x.id === script.topic.id), all = [...new Set([...((T || {}).years || []), ...script.years])].sort((x, y) => x - y);   // always the whole story
  const f = path.join(ROOT, 'output', 'fast-areas.json'); fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, JSON.stringify({ names: script.topic.names, years: all, data_dir: path.join(ROOT, 'data') }));
  const a = JSON.parse((await run(PYTHON(), [path.join(ROOT, 'src', 'fast.py'), 'areas', f])).trim().split('\n').pop());
  const ys = all.filter(y => a[y] > 0); if (ys.length < 3) throw new Error('fewer than 3 maps');
  const peak = ys.reduce((m, y) => (a[y] > a[m] ? y : m), ys[0]), first = ys[0], last = ys[ys.length - 1];
  const gone = a[last] < 0.6 * a[peak], rise = !gone && a[first] < 0.75 * a[peak], flat = !gone && !rise;   // flat: the map changes little, the second sentence is a twist on the same map
  const brk = gone ? last : first;
  // maps that hardly change are boring: keep the first, the peak, the last and the biggest changes, 5 at most
  let use = (gone || flat ? ys : ys.slice(1)).slice(); const must = new Set([use[0], peak, last]);
  const change = y => { const i = ys.indexOf(y); return i > 0 ? Math.abs(a[y] - a[ys[i - 1]]) : 1e9; };
  while (use.length > 2) {
    const c = use.filter(y => !must.has(y)).sort((x, y) => change(x) - change(y))[0];
    if (c === undefined || (use.length <= 5 && (use.length <= 4 || change(c) >= 0.08 * a[peak]))) break;
    use = use.filter(y => y !== c);
  }
  if (gone && use[0] === peak && use.length > 2) use = use.slice(1);      // a story of the fall: the peak was just on screen
  return { a, peak, brk, use, gone, flat };
}

function prompt(s, p, note) {
  const small = p.a[p.brk] / p.a[p.peak] < 0.35;
  const m = v => `${v >= 1 ? v.toFixed(1) : v.toFixed(2)} million km2`;
  return `You write a 20-second animated map Short about ${s.topic.name} for viewers aged 13-40 worldwide who swipe away in 1 second. Very simple, punchy spoken English.
What the screen shows, in order:
- second 0: the map of ${yt(p.peak)}, the empire at its biggest (${m(p.a[p.peak])}), glowing. You say "hook1".
- second 2: ${p.flat ? `the map of ${yt(p.brk)} (${m(p.a[p.brk])}), almost the same size, the camera punches in` : p.gone ? `it breaks apart to the map of ${yt(p.brk)} (${m(p.a[p.brk])})` : `it shrinks back to where it began, the map of ${yt(p.brk)} (${m(p.a[p.brk])})`}. You say "hook2".
- then the maps of ${p.use.map(y => `${yt(y)} (${m(p.a[y])})`).join(', ')}: one line each.
Facts you may use (already checked): ${JSON.stringify(s.lines)}

Return JSON:
- "ideas": first 6 very different candidates for "hook1", each built on a concrete, visual, famous fact (a number, a person, a disaster, an impossible feat), never a dull summary like "It dominated the region". Then use the one that would make a 15-year-old stop scrolling.
- "hook1": ONE sentence, 5 to 8 words, the most surprising TRUE thing about this empire, starting with "This" or a strong noun, without its name (e.g. "This empire ruled three continents.").
- "hook2": ONE sentence, 3 to 6 words, that fits the ${p.flat ? 'twist: a true danger, enemy or surprise (e.g. "Then the Mongols came.")' : p.gone ? (small ? 'collapse (e.g. "Then it was gone.")' : 'loss of land (e.g. "Then it fell apart.")') : small ? 'tiny beginning (e.g. "It started as only this.")' : 'smaller beginning (e.g. "But it started smaller.")'}.
- "screen1": two short pieces of on-screen text for hook1, each at most 15 letters (e.g. ["IT RULED", "3 CONTINENTS"]). "screen2": at most 18 letters for hook2 (e.g. "THEN IT WAS GONE").
- "question": the title that stays on screen, two pieces of at most 20 letters each, a question that contains the empire's name (e.g. ["HOW DID THE OTTOMANS", "DISAPPEAR?"]).
- "lines": exactly ${p.use.length} sentences, one per map above in that order, each ONE short sentence of 4 to 9 words, what happened that changed the map. The first one says the empire's name. Concrete pictures: people, cities, battles, betrayals. Never "faced challenges", "rivals", "territorial peak" or other textbook words. Each line makes the viewer want the next one. At most two of them start with a year.${p.gone ? ' The last one ends on what was left, so that the video can start again.' : ' The last one lands strongly, so that the video can start again.'}
- "markers": exactly ${p.use.length} lists, one per line, each with 0 or 1 real city or battle site named in or clearly meant by that line: {"name": "short name", "lat": number, "lon": number}.
Only true, well-known history that fits the year of its map. No invented numbers, no exaggeration, no praise or hate of any people or religion, no question to the viewer, no "subscribe".${note ? `\nYour last answer was not usable: ${note}` : ''}
Return ONLY the JSON.`;
}

const words = t => t.split(/\s+/).filter(Boolean).length, one = t => String(t || '').replace(/[*"]/g, '').replace(/\s+/g, ' ').trim();
function check(j, p) {
  const h1 = one(j.hook1), h2 = one(j.hook2), lines = (j.lines || []).map(one);
  if (lines.length !== p.use.length) throw new Error(`need ${p.use.length} lines, got ${lines.length}`);
  if (words(h1) < 4 || words(h1) > 10 || words(h2) < 2 || words(h2) > 8) throw new Error('hook length');
  const long = lines.find(l => words(l) < 3 || words(l) > 11); if (long) throw new Error(`line length: "${long}"`);
  if ([h1, h2, ...lines].some(l => /[.!?].+[.!?]$/.test(l.replace(/\d\.\d/g, '')))) throw new Error('every line must be one sentence');
  const up = (t, n) => { const x = one(t).toUpperCase(); if (!x || x.length > n) throw new Error(`on-screen text too long: ${x}`); return x; };
  const two = (v, n) => { if (!Array.isArray(v) || v.length !== 2) throw new Error('two pieces of on-screen text needed'); return v.map(x => up(x, n)); };
  const ok = m => m && one(m.name) && Math.abs(Number(m.lat)) <= 85 && Math.abs(Number(m.lon)) <= 180;
  return { h1, h2, lines, screen1: two(j.screen1, 19), screen2: up(j.screen2, 22), question: two(j.question, 25),
    markers: p.use.map((_, i) => ((j.markers || [])[i] || []).filter(ok).slice(0, 1).map(m => ({ name: one(m.name).slice(0, 18), lat: Number(m.lat), lon: Number(m.lon) }))) };
}

async function shorten(script) {
  const p = await plan(script); let note = '', w;
  for (let k = 0; k < 4 && !w; k++) {
    try { w = check(await askJSON(prompt(script, p, note), { temperature: 0.8 }), p); } catch (e) { note = String(e.message).slice(0, 200); log(`Fast script ${k + 1} not usable (${note})`); }
  }
  if (!w) throw new Error('no usable fast script');
  // a second look at the facts: hook, screen texts and lines
  const all = [w.h1, w.h2, ...w.lines], c = await askJSON(`You are a careful history fact-checker. A short map video about ${script.topic.name}. Sentences 1 and 2 go with the maps of ${yt(p.peak)} and ${yt(p.brk)}, the others with ${p.use.map(yt).join(', ')}:
${JSON.stringify(all, null, 1)}
On-screen texts: ${JSON.stringify([w.screen1.join(' '), w.screen2, w.question.join(' ')])}
Fix every sentence that is wrong, exaggerated or does not fit its year. Same number of sentences, one short sentence each (3 to 10 words). Change ONLY what is factually wrong, with the smallest possible change, and keep it just as vivid; a correct sentence stays exactly as it is.
Return ONLY JSON: {"lines": [...], "changed": number, "screen": [the 3 on-screen texts, corrected only if factually wrong, never longer]}`, { temperature: 0.2 });
  const same = (x, y) => one(x).toUpperCase() === y.toUpperCase();   // a corrected on-screen text cannot be split safely: then this script is not used
  if (Array.isArray(c.screen) && (!same(c.screen[0], w.screen1.join(' ')) || !same(c.screen[1], w.screen2) || !same(c.screen[2], w.question.join(' ')))) throw new Error('on-screen text corrected by the fact check: ' + JSON.stringify(c.screen).slice(0, 150));
  if (!Array.isArray(c.lines) || c.lines.length !== all.length) throw new Error('fact check gave no lines');
  if (c.changed) log(`Fact-check changed ${c.changed} line(s) of the fast script`);
  const lines = c.lines.map(one), v = check({ hook1: lines[0], hook2: lines[1], lines: lines.slice(2), screen1: w.screen1, screen2: w.screen2, question: w.question, markers: w.markers }, p);
  log(`Fast start: ${yt(p.peak)} -> ${yt(p.brk)}, then ${p.use.map(yt).join(', ')} | ${lines.join(' ')}`);
  return { ...script, lines, hook_text: v.question.join(' '), scenes: [p.peak, p.brk, ...p.use].map((y, i) => ({ year: y, markers: i > 1 ? v.markers[i - 2] : [], arrow: null })), fast: { ...p, ...v } };
}

async function build(script, voice, dir) {
  if (!voice || !voice.segments || voice.segments.length !== script.lines.length) throw new Error('no line times from the voice');
  const f = script.fast, spec = path.join(dir, 'render.json'), file = path.join(dir, 'final.mp4');
  fs.writeFileSync(spec, JSON.stringify({ names: script.topic.names, label: script.topic.label, peak: f.peak, brk: f.brk, years: f.use, lines: script.lines, segments: voice.segments, voice: voice.file,
    hook: f.screen1, hook2: f.screen2, title: f.question, markers: f.markers, data_dir: path.join(ROOT, 'data'), seed: Date.now() % 100000 }, null, 1));
  const out = await run(PYTHON(), [path.join(ROOT, 'src', 'fast.py'), 'make', spec, file]); log(out.trim().split('\n').slice(-2).join(' | '));
  const d = await duration(file); if (d < 10 || d > 40) throw new Error(`film is ${d.toFixed(1)} s`);
  log(`Video ready (fast start, ${d.toFixed(1)}s): ${file}`);
  return { file, duration: d };
}

// Stories written by hand (src/fast-scripts.json, 29 Dec 2026, facts checked by hand): told first, in that order, each one once (history: angle "fast"). Then the machine writes.
function hand(history, wanted) {
  let L = []; try { L = JSON.parse(fs.readFileSync(path.join(ROOT, 'src', 'fast-scripts.json'), 'utf8')); } catch (_) { return null; }
  const told = new Set((history || []).filter(h => h.angle === 'fast').map(h => h.topic)), x = L.find(s => (wanted ? s.id === wanted : !told.has(s.id))); if (!x) return null;
  const T = JSON.parse(fs.readFileSync(path.join(ROOT, 'topics.json'), 'utf8')).find(t => t.id === x.id); if (!T) return null;
  const p = { peak: x.peak, brk: x.brk, use: x.years }, v = check(x, p);
  return { topic: { id: T.id, label: T.label, name: T.name, names: T.names }, angle: 'fast', years: x.years, mode: 'map', lines: [v.h1, v.h2, ...v.lines],
    scenes: [x.peak, x.brk, ...x.years].map((y, i) => ({ year: y, markers: i > 1 ? v.markers[i - 2] : [], arrow: null })), hook_text: v.question.join(' '), title: x.title,
    description: `${x.description}\n\n#history #maps #shorts #${T.label.toLowerCase().replace(/[^a-z]/g, '')}\n\nMap borders: historical-basemaps by André Ourednik (GPL-3.0). Narration: AI voice.`, tags: x.tags, fast: { ...p, ...v } };
}

module.exports = { on, hand, shorten, build, plan, check };
