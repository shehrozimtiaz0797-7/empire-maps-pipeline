'use strict';
// 4 Urdu voice samples for Dastan-e-Saltanat (same hook text), to pick a narrator.
const fs = require('fs');
const { execFileSync } = require('child_process');
const { speak } = require('../../src/gemini');
const story = JSON.parse(fs.readFileSync('dastan/stories/ep01_usmani_shuruaat.json', 'utf8'));
const text = story.lines.slice(0, 2).join('\n\n');
const STYLE = ['# AUDIO PROFILE: Dastan-go (Urdu history storyteller)',
  'A deep, warm, captivating male storyteller narrating an epic history series in Urdu, like a Pakistani documentary dastangoi.',
  '', "### DIRECTOR'S NOTES",
  'Style: dramatic but natural, full of suspense and pride. Slow down and stress names, years and numbers. Short pauses before big reveals.',
  'Pacing: steady storytelling pace, not rushed. Accent: clean Pakistani Urdu.',
  'Speak ONLY the transcript below. Never read these notes aloud.', '', '#### TRANSCRIPT'].join('\n');
const SAMPLES = [['A_Charon_ab_wali', 'Charon', ''], ['B_Charon_dastango', 'Charon', STYLE], ['C_Algenib_bhaari', 'Algenib', STYLE], ['D_Orus_josh', 'Orus', STYLE]];
(async () => {
  fs.mkdirSync('voices', { recursive: true });
  for (const [name, voice, style] of SAMPLES) {
    try {
      const pcm = await speak(text, voice, style);
      fs.writeFileSync('/tmp/v.pcm', pcm);
      execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '/tmp/v.pcm', '-af', 'loudnorm=I=-16', '-b:a', '128k', `voices/${name}.mp3`]);
      console.log('ok', name);
    } catch (e) { console.log('failed', name, String(e.message).slice(0, 200)); }
  }
})();
