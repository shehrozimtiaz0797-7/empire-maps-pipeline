'use strict';
// Uploads the Short to YouTube with the refresh token made by auth.js.
const fs = require('fs');
const { env, requireEnv, log, fetchRetry } = require('./lib');

async function accessToken() {
  const res = await fetchRetry('https://oauth2.googleapis.com/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      client_id: requireEnv('YT_CLIENT_ID'),
      client_secret: requireEnv('YT_CLIENT_SECRET'),
      refresh_token: requireEnv('YT_REFRESH_TOKEN'),
      grant_type: 'refresh_token',
    }),
  });
  const data = await res.json();
  if (!res.ok || !data.access_token) {
    throw new Error(`YouTube login failed: ${JSON.stringify(data).slice(0, 300)}. If it says invalid_grant, run "node auth.js" again and update YT_REFRESH_TOKEN.`);
  }
  return data.access_token;
}

async function channelName(token) {
  const res = await fetchRetry('https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true', { headers: { Authorization: `Bearer ${token}` } });
  const data = await res.json();
  return data?.items?.[0]?.snippet?.title || '(no channel found on this Google account)';
}

// 2 Dec: ~65% of views come from the US (Analytics, 10 Nov - 2 Dec: US 29,433 of ~45,000). Two slots went out while
// the US sleeps or works (12:50 MY = 23:50 New York, 22:50 MY = 09:50 New York), so those uploads are scheduled
// (private + publishAt) for US afternoon/evening. PUBLISH_SHIFT = "<MY slot hour>=<MY publish time>,...".
function publishAt() {
  const fixed = Date.parse(env('PUBLISH_AT', '')); // 2 Jan 2027: one exact time for one film (country cartoons, 9 PM Malaysia)
  if (fixed && fixed > Date.now() + 15 * 60e3) return new Date(fixed).toISOString();
  const rules = Object.fromEntries(env('PUBLISH_SHIFT', '').split(',').filter(Boolean).map(r => r.split('=')));
  const MY = 8 * 3600e3, now = Date.now();
  const slot = String(new Date(now + MY - 20 * 60e3).getUTCHours()).padStart(2, '0'); // same rule as the workflow gate
  const at = rules[slot];
  if (!at) return null;
  const [h, m] = at.split(':').map(Number);
  const local = new Date(now + MY);
  let t = Date.UTC(local.getUTCFullYear(), local.getUTCMonth(), local.getUTCDate(), h, m) - MY;
  if (t < now + 20 * 60e3) t += 24 * 3600e3;
  return new Date(t).toISOString();
}

// 4 Dec: one playlist per format (playlists.json, made with the owner's OK on 3 Dec) so viewers binge the series.
// Never fails the upload: a playlist error is only logged.
async function addToPlaylist(token, videoId, angle) {
  try {
    const ids = JSON.parse(fs.readFileSync(require('path').join(__dirname, '..', 'playlists.json'), 'utf8'));
    const key = { rise: 'rise', full: 'rise', fast: 'rise', fall: 'fall', biggest: 'biggest', versus: 'versus', brands: 'brands' }[angle];
    if (!key || !ids[key]) return;
    const r = await fetch('https://www.googleapis.com/youtube/v3/playlistItems?part=snippet', {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ snippet: { playlistId: ids[key], resourceId: { kind: 'youtube#video', videoId } } }),
    });
    log(r.ok ? `Added to playlist '${key}'` : `Playlist add failed HTTP ${r.status}: ${(await r.text()).slice(0, 200)}`);
  } catch (e) { log(`Playlist add skipped: ${e.message}`); }
}

async function upload(file, quiz) {
  const token = await accessToken();
  const size = fs.statSync(file).size;
  const when = env('PRIVACY', 'public') === 'public' ? publishAt() : null;
  const meta = {
    snippet: {
      title: quiz.title,
      description: quiz.description,
      tags: await require('./keywords').withKeywords(quiz),
      categoryId: env('YT_CATEGORY', '27'), // 27 = Education
      defaultLanguage: 'en',
      defaultAudioLanguage: 'en',
    },
    status: {
      privacyStatus: when ? 'private' : env('PRIVACY', 'public'),
      ...(when ? { publishAt: when } : {}),
      selfDeclaredMadeForKids: false,
      containsSyntheticMedia: false,
    },
  };
  const start = await fetchRetry('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json; charset=UTF-8',
      'X-Upload-Content-Type': 'video/mp4',
      'X-Upload-Content-Length': String(size),
    },
    body: JSON.stringify(meta),
  });
  if (!start.ok) throw new Error(`YouTube upload start failed HTTP ${start.status}: ${(await start.text()).slice(0, 400)}`);
  const where = start.headers.get('location');
  if (!where) throw new Error('YouTube did not give an upload address');

  const put = await fetch(where, {
    method: 'PUT',
    headers: { 'Content-Type': 'video/mp4', 'Content-Length': String(size) },
    body: fs.readFileSync(file),
  });
  const text = await put.text();
  if (!put.ok) throw new Error(`YouTube upload failed HTTP ${put.status}: ${text.slice(0, 400)}`);
  const data = JSON.parse(text);
  log(`Uploaded: https://youtube.com/shorts/${data.id} (${meta.status.privacyStatus}${when ? `, goes public ${when}` : ''})`);
  await addToPlaylist(token, data.id, quiz.angle);
  return { id: data.id };
}

module.exports = { accessToken, channelName, upload, _publishAt: publishAt };
