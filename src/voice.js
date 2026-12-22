'use strict';
// Documentary narration with Gemini TTS (one request per video), then finds where each line starts.
const fs = require('fs');
const path = require('path');
const { env, log, run, duration, FFMPEG } = require('./lib');
const { speak } = require('./gemini');
const { withRetry } = require('./retry');

const TRIM = 'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse';

// Finds where each line is spoken. The pauses between lines are silences in the dry voice (no echo).
// Each boundary is "snapped" to the real pause closest to where it should be by line length, so one missing
// pause never shifts the other lines.
async function lineSegments(dryWav, dur, lines) {
  const { spawn } = require('child_process');
  const out = await new Promise(resolve => {
    const p = spawn(FFMPEG(), ['-hide_banner', '-i', dryWav, '-af', 'silencedetect=noise=-36dB:d=0.12', '-f', 'null', '-']);
    let err = ''; p.stderr.on('data', d => { err += d; }); p.on('close', () => resolve(err));
  });
  const gaps = []; let st = null;
  for (const line of out.split('\n')) {
    const a = line.match(/silence_start: ([\d.]+)/); const b = line.match(/silence_end: ([\d.]+)/);
    if (a) st = Number(a[1]);
    if (b && st !== null) { gaps.push({ start: st, end: Number(b[1]) }); st = null; }
  }
  const inner = gaps.filter(g => g.start > 0.3 && g.end < dur - 0.2);
  const chars = lines.map(l => l.replace(/\*/g, '').length + 4);
  const avg = dur / lines.length;
  const cuts = [];
  let prev = 0, snapped = 0;
  for (let k = 0; k < lines.length - 1; k++) {
    const left = chars.slice(k).reduce((x, y) => x + y, 0);
    const expect = prev + (dur - prev) * chars[k] / left;
    let best = null, score = -1e9;
    for (const g of inner) {
      const mid = (g.start + g.end) / 2;
      if (g.start < prev + 0.5 || Math.abs(mid - expect) > avg * 0.5) continue;
      const s = (g.end - g.start) * 3 - Math.abs(mid - expect) / avg;
      if (s > score) { score = s; best = g; }
    }
    if (best) { cuts.push(best); prev = best.end; snapped++; } else { cuts.push({ start: expect - 0.05, end: expect + 0.05 }); prev = expect + 0.05; }
  }
  const segs = [];
  let s0 = 0;
  for (const g of cuts) { segs.push({ start: s0, end: g.start }); s0 = g.end; }
  segs.push({ start: s0, end: dur });
  return { segs, snapped, need: lines.length - 1 };
}

// How the narrator should sound. Shorts are won or lost in the first 2 seconds, so the hook line gets the most energy.
// Gemini's own prompt layout: notes first, then the TRANSCRIPT, so only the transcript is spoken.
// (11 Dec test: a plain one-paragraph note was read out loud as part of line 1, so this layout + the check below.)
// VOICE_STYLE=off sends only the words (the old sound).
const STYLE = [
  '# AUDIO PROFILE: The Narrator',
  'A world-class history documentary trailer narrator. Deep, confident, captivating.',
  '',
  '### DIRECTOR\'S NOTES',
  'Style: gripping and suspenseful, like a movie trailer. A real storyteller, never robotic.',
  'Hook: hit the first sentence hard, full of intrigue, so the listener stops scrolling.',
  'Pacing: fast and punchy. Stress names, years and numbers. Build excitement line by line; the last line carries awe.',
  'Speak ONLY the transcript below. Never read these notes aloud.',
  '',
  '#### TRANSCRIPT',
].join('\n');

// 23 Dec (owner: Empire long compilations): VOICE_ENGINE=edge uses the free Microsoft voice (edge-tts), line by line,
// so the long-video renders never touch the Gemini TTS daily limit that the daily Shorts need.
async function edgeVoice(script, dir) {
  const v = env('EDGE_VOICE', 'en-US-ChristopherNeural'), rate = env('EDGE_RATE', '+4%');
  const parts = [], segs = []; let t = 0; const gap = 0.35;
  for (let i = 0; i < script.lines.length; i++) {
    const text = script.lines[i].replace(/\*/g, '').trim();
    const mp3 = path.join(dir, `line${i}.mp3`), wav = path.join(dir, `line${i}.wav`);
    await withRetry('Edge voice', () => run('edge-tts', ['--voice', v, `--rate=${rate}`, '--text', text, '--write-media', mp3]), { tries: 4, waitMs: 8000, log });
    await run(FFMPEG(), ['-y', '-loglevel', 'error', '-i', mp3, '-af', TRIM, '-ar', '48000', '-ac', '1', wav]);
    const d = await duration(wav);
    segs.push({ start: t, end: t + d }); t += d + gap; parts.push(wav);
  }
  const list = path.join(dir, 'lines.txt');
  const sil = path.join(dir, 'gap.wav');
  await run(FFMPEG(), ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `anullsrc=r=48000:cl=mono`, '-t', String(gap), sil]);
  fs.writeFileSync(list, parts.map((p, i) => `file '${p}'` + (i < parts.length - 1 ? `\nfile '${sil}'` : '')).join('\n') + '\n');
  const raw = path.join(dir, 'voice_raw.wav'), wav = path.join(dir, 'voice.wav');
  await run(FFMPEG(), ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', raw]);
  await run(FFMPEG(), ['-y', '-loglevel', 'error', '-i', raw, '-af',
    'highpass=f=70,equalizer=f=120:t=q:w=1:g=3,equalizer=f=3000:t=q:w=1.2:g=2,acompressor=threshold=0.12:ratio=3:attack=5:release=90,loudnorm=I=-15:TP=-1.5',
    '-ar', '48000', wav]);
  const dur = await duration(wav);
  log(`Voice ready (edge ${v}, ${dur.toFixed(1)}s, ${segs.length} lines)`);
  return { file: wav, dur, segments: segs };
}

let turn = 0;
async function makeVoice(script, dir, n) {
  if (env('VOICE_ENGINE', '') === 'edge') {
    try { return await edgeVoice(script, dir); } catch (e) { log(`Edge voice failed: ${String(e.message).slice(0, 200)}`); return null; }
  }
  if (!env('GEMINI_API_KEY') || env('VOICE', 'on') === 'off') return null;
  const voices = env('GEMINI_TTS_VOICE', 'Charon,Orus').split(',').map(s => s.trim()).filter(Boolean);
  const voice = voices[(n + turn++) % voices.length];
  // only the words: one sentence per line, with pauses between lines
  const text = script.lines.map(l => l.replace(/\*/g, '').replace(/([^.!?])$/, '$1.')).join('\n\n...\n\n');
  const pitch = Number(env('VOICE_PITCH', '0.97')); const pace = Number(env('VOICE_PACE', '1.03'));

  async function build(style) {
    const pcm = await withRetry('Voice', () => speak(text, voice, style), { tries: 2, waitMs: 20000, log });
    const raw = path.join(dir, 'voice.pcm'); const wav = path.join(dir, 'voice.wav');
    fs.writeFileSync(raw, pcm);
    await run(FFMPEG(), ['-y', '-loglevel', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', raw, '-af',
      `${TRIM},asetrate=${Math.round(24000 * pitch)},aresample=48000,atempo=${(pace / pitch).toFixed(4)},` +
      'highpass=f=70,equalizer=f=120:t=q:w=1:g=3,equalizer=f=3000:t=q:w=1.2:g=2,' +
      'acompressor=threshold=0.12:ratio=3:attack=5:release=90,aecho=0.8:0.5:35|60:0.10|0.06,loudnorm=I=-15:TP=-1.5',
      '-ar', '48000', wav]);
    // same timing as the final voice, but dry (no echo / compression) so the pauses between lines are clean
    const dry = path.join(dir, 'voice_dry.wav');
    await run(FFMPEG(), ['-y', '-loglevel', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', raw, '-af',
      `${TRIM},asetrate=${Math.round(24000 * pitch)},aresample=48000,atempo=${(pace / pitch).toFixed(4)}`, '-ar', '48000', dry]);
    fs.rmSync(raw, { force: true });
    const dur = await duration(wav);
    const found = await lineSegments(dry, dur, script.lines);
    fs.rmSync(dry, { force: true });
    return { file: wav, dur, found };
  }

  // Was the note read out? Then line 1 is far longer than its words need (speed taken from the other lines).
  function noteSpoken(v) {
    const segs = v.found.segs; const ch = script.lines.map(l => l.replace(/\*/g, '').length);
    if (segs.length < 3) return false;
    const restDur = segs.slice(1).reduce((x, s) => x + s.end - s.start, 0);
    const restCh = ch.slice(1).reduce((x, y) => x + y, 0);
    const want = ch[0] * restDur / Math.max(1, restCh);
    return segs[0].end - segs[0].start > want * 2 + 1.5;
  }

  try {
    const st = env('VOICE_STYLE', '') === 'off' ? '' : (env('VOICE_STYLE', '') || STYLE);
    let v = await build(st);
    let note = '';
    if (st && noteSpoken(v)) {
      log(`Voice: line 1 too long (${(v.found.segs[0].end - v.found.segs[0].start).toFixed(1)}s), the style note was spoken; plain voice instead`);
      v = await build('');
      note = ', plain';
    }
    log(`Voice ready (${voice}${note}${st && !note ? ', styled' : ''}, ${v.dur.toFixed(1)}s, line pauses found: ${v.found.snapped}/${v.found.need}, line 1: ${(v.found.segs[0].end - v.found.segs[0].start).toFixed(1)}s)`);
    return { file: v.file, dur: v.dur, segments: v.found.segs };
  } catch (e) {
    log(`Voice failed: ${String(e.message).slice(0, 200)}`);
    return null;
  }
}

module.exports = { makeVoice };
