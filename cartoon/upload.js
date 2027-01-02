'use strict';
// node cartoon/upload.js <folder> <video.mp4>: puts a country cartoon on YouTube (public now, or at the PUBLISH_SHIFT time) and writes it into history.json. Never twice.
const fs = require('fs'), path = require('path'), { upload } = require('../src/youtube.js');
(async () => {
  const [dir, file] = process.argv.slice(2), m = JSON.parse(fs.readFileSync(path.join(dir, 'meta.json'), 'utf8')), H = path.join(__dirname, '..', 'history.json'), id = 'cartoon-' + m.id;
  const h = JSON.parse(fs.readFileSync(H, 'utf8')); if (h.some(x => x.topic === id)) return console.log('already uploaded', id);
  const r = await upload(file, { title: m.title, description: m.description, tags: m.tags, angle: m.angle || 'cartoon' });
  h.push({ topic: id, angle: m.angle || 'cartoon', years: m.years || [], title: m.title, date: new Date().toISOString(), videoId: r.id });
  fs.writeFileSync(H, JSON.stringify(h, null, 2)); console.log('cartoon uploaded', r.id);
})().catch(e => { console.error(e.message); process.exit(1); });
