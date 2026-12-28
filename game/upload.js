'use strict';
// node game/upload.js <file.mp4> <key of game/tests.json>: uploads a test Short as a scheduled video (private until publishAt). Never twice: game/done.json.
const fs = require('fs'), path = require('path'), { accessToken } = require('../src/youtube');
(async () => {
  const [file, key] = process.argv.slice(2), t = JSON.parse(fs.readFileSync(path.join(__dirname, 'tests.json'), 'utf8'))[key], D = path.join(__dirname, 'done.json');
  const done = fs.existsSync(D) ? JSON.parse(fs.readFileSync(D, 'utf8')) : {}; if (done[key]) return console.log('already uploaded', done[key]);
  if (Date.parse(t.publishAt) < Date.now() + 10 * 60000) throw new Error('publishAt is too near or over');
  const token = await accessToken(), size = fs.statSync(file).size;
  const s = await fetch('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', { method: 'POST',
    headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': String(size) },
    body: JSON.stringify({ snippet: { title: t.title, description: t.description, tags: t.tags, categoryId: '27', defaultLanguage: 'en', defaultAudioLanguage: 'en' }, status: { privacyStatus: 'private', publishAt: t.publishAt, selfDeclaredMadeForKids: false } }) });
  if (!s.ok) throw new Error('start HTTP ' + s.status + ' ' + (await s.text()).slice(0, 300));
  const r = await fetch(s.headers.get('location'), { method: 'PUT', headers: { 'Content-Type': 'video/mp4', 'Content-Length': String(size) }, body: fs.readFileSync(file) }), x = await r.text();
  if (!r.ok) throw new Error('upload HTTP ' + r.status + ' ' + x.slice(0, 300));
  done[key] = JSON.parse(x).id; fs.writeFileSync(D, JSON.stringify(done, null, 1) + '\n'); console.log('UPLOADED', key, done[key], t.publishAt);
})().catch(e => { console.error(e.message); process.exit(1); });
