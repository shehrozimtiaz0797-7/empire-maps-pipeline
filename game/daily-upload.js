'use strict';
// node game/daily-upload.js <spec.json> <video.mp4>: uploads the daily game in the channel's normal slot and writes it into history.json (angle "game").
const fs = require('fs'), path = require('path'), { upload } = require('../src/youtube.js');
(async () => {
  const [spec, file] = process.argv.slice(2), g = JSON.parse(fs.readFileSync(spec, 'utf8')), H = path.join(__dirname, '..', 'history.json');
  const h = JSON.parse(fs.readFileSync(H, 'utf8')); if (h.some(x => x.topic === g.id)) return console.log('already uploaded', g.id);
  const r = await upload(file, { title: g.title, description: g.description, tags: g.tags || [], angle: 'game' });
  h.push({ topic: g.id, angle: 'game', years: g.rounds.map(x => x.year), title: g.title, date: new Date().toISOString(), videoId: r.id });
  fs.writeFileSync(H, JSON.stringify(h, null, 2)); console.log('game uploaded', r.id);
})().catch(e => { console.error(e.message); process.exit(1); });
