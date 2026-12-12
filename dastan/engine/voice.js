'use strict';
// Urdu narration for a Dastan story (Gemini TTS, same voice chain as Empire Maps), then timing.json for render.py
// and the final audio (voice + music ducked under it).
// usage: node dastan/engine/voice.js story.json work_dir
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { makeVoice } = require('../../src/voice');

const VSTART = 0.6;

// Owner 12 Dec: picked sample "B_Charon_dastango" (Charon + this storyteller note) for Dastan.
const DASTANGO = ['# AUDIO PROFILE: Dastan-go (Urdu history storyteller)',
  'A deep, warm, captivating male storyteller narrating an epic history series in Urdu, like a Pakistani documentary dastangoi.',
  '', "### DIRECTOR'S NOTES",
  'Style: dramatic but natural, full of suspense and pride. Slow down and stress names, years and numbers. Short pauses before big reveals.',
  'Pacing: steady storytelling pace, not rushed. Accent: clean Pakistani Urdu.',
  'Speak ONLY the transcript below. Never read these notes aloud.', '', '#### TRANSCRIPT'].join('\n');
if ((process.env.VOICE_STYLE || '') === 'dastango') process.env.VOICE_STYLE = DASTANGO;

(async () => {
  const [storyFile, dir] = process.argv.slice(2);
  const st = JSON.parse(fs.readFileSync(storyFile, 'utf8'));
  fs.mkdirSync(dir, { recursive: true });
  const v = await makeVoice({ lines: st.lines }, dir, 0);
  if (!v) { console.error('voice failed'); process.exit(1); }
  const starts = v.segments.map(s => s.start + VSTART);
  starts[0] = 0;
  const total = VSTART + v.dur + Number(st.tail || 3.0);
  const spec = path.join(dir, 'music_spec.json');
  fs.writeFileSync(spec, JSON.stringify({ total, line_starts: starts, voice_end: VSTART + v.dur, seed: 11 }));
  const music = path.join(dir, 'music.wav');
  execFileSync(process.env.PYTHON || 'python', [path.join(__dirname, 'music2.py'), spec, music], { stdio: 'inherit' });
  const audio = path.join(dir, 'audio.m4a');
  const filter = `[1:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay=${Math.round(VSTART * 1000)}:all=1,apad,asplit=2[v1][v2];` +
    `[0:a]volume=0.6[m];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];` +
    `[md][v1]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[aout]`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', music, '-i', v.file, '-filter_complex', filter, '-map', '[aout]',
    '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-t', total.toFixed(2), audio], { stdio: 'inherit' });
  fs.writeFileSync(path.join(dir, 'timing.json'), JSON.stringify({ line_starts: starts, total, audio }, null, 1));
  console.log(`timing: ${starts.map(s => s.toFixed(1)).join(', ')} | total ${total.toFixed(1)}s`);
})().catch(e => { console.error(e); process.exit(1); });
