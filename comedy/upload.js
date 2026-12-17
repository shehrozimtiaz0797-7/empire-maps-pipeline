// Uploads a rendered Empire Comedy Short with the channel's own token (same publish slots as every Short)
// and records it in history.json. Usage: node comedy/upload.js <spec.json> <video.mp4>
const fs = require('fs');
const path = require('path');
const { upload } = require('../src/youtube.js');
(async () => {
  const [specPath, file] = process.argv.slice(2);
  const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
  const res = await upload(file, { title: spec.title, description: spec.description, tags: spec.tags || [], angle: 'comedy' });
  const H = path.join(__dirname, '..', 'history.json');
  let h = []; try { h = JSON.parse(fs.readFileSync(H, 'utf8')); } catch (_) {}
  h.push({ topic: spec.id, angle: 'comedy', years: [spec.map.year], title: spec.title, date: new Date().toISOString(), videoId: res.id });
  fs.writeFileSync(H, JSON.stringify(h, null, 2));
  console.log('comedy uploaded', res.id);
})().catch(e => { console.error(e.message); process.exit(1); });
