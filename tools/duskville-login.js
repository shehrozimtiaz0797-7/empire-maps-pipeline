'use strict';
// Upload login for Welcome to Duskville (2 Jan 2027), once, on the owner's own computer: node duskville-login.js
// Finds the .env of the first login (YT_CLIENT_ID, YT_CLIENT_SECRET), opens the Google sign-in, checks that the channel is Welcome to Duskville and puts the
// new login on the CLIPBOARD only. It is never shown, never written to a file and never sent anywhere else. The logins of the other channels stay as they are.
const fs = require('fs'), path = require('path'), http = require('http'), os = require('os'), crypto = require('crypto');
const { spawn, spawnSync } = require('child_process');
const HANDLE = '@welcometoduskville', PAGE = 'https://github.com/shehrozimtiaz0797-7/empire-maps-pipeline/settings/secrets/actions/new';

function read(f) {
  try {
    if (/\.json$/i.test(f)) { const j = JSON.parse(fs.readFileSync(f, 'utf8')), k = j.installed || {}; return k.client_id && k.client_secret ? { YT_CLIENT_ID: k.client_id, YT_CLIENT_SECRET: k.client_secret } : null; }
    const e = {}; for (const l of fs.readFileSync(f, 'utf8').split(/\r?\n/)) { const m = l.match(/^\s*(YT_CLIENT_ID|YT_CLIENT_SECRET)\s*=\s*["']?([^"'\s]+)/); if (m) e[m[1]] = m[2]; }
    return e.YT_CLIENT_ID && e.YT_CLIENT_SECRET ? e : null;
  } catch (_) { return null; }
}
function search(dir, depth, out) {
  let l = []; try { l = fs.readdirSync(dir, { withFileTypes: true }); } catch (_) { return; }
  for (const x of l) if (x.isFile() && /^(\.?env(\..*)?|.*\.env|client_secret.*\.json)$/i.test(x.name)) { const f = path.join(dir, x.name), e = read(f); if (e) out.push([f, e]); }
  if (depth > 0) for (const x of l) if (x.isDirectory() && !/^(node_modules|AppData|\.git|\$.*|Windows|Program Files.*|ProgramData|System Volume Information)$/i.test(x.name)) search(path.join(dir, x.name), depth - 1, out);
}
function open(url) {
  const [c, a] = process.platform === 'win32' ? ['rundll32', ['url.dll,FileProtocolHandler', url]] : process.platform === 'darwin' ? ['open', [url]] : ['xdg-open', [url]];
  try { spawn(c, a, { detached: true, stdio: 'ignore' }).on('error', () => {}).unref(); } catch (_) { /* the link is printed */ }
}

const found = []; if (process.argv[2]) { const e = read(process.argv[2]); if (e) found.push([process.argv[2], e]); } else {
  console.log('\nDhoond raha hoon, 1-2 minute lag sakte hain...'); search(os.homedir(), 12, found);
  if (!found.length && process.platform === 'win32') for (const d of 'CDEFGH') search(d + ':\\', 9, found);
}
if (!found.length) { console.log('\nIs computer par login file (.env ya client_secret...json) nahi mili. Claude ko batayein.\n'); process.exit(1); }
found.sort((a, b) => /empire/i.test(b[0]) - /empire/i.test(a[0]));
const [file, E] = found[0]; console.log('\n.env mil gayi: ' + file);
const state = crypto.randomBytes(16).toString('hex');

const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://127.0.0.1'), code = u.searchParams.get('code');
  if (!code || u.searchParams.get('state') !== state) { res.end(u.searchParams.get('error') ? 'Login cancelled.' : 'Waiting for Google...'); return; }
  let ok = false;
  try {
    const r = await fetch('https://oauth2.googleapis.com/token', { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ code, client_id: E.YT_CLIENT_ID, client_secret: E.YT_CLIENT_SECRET, redirect_uri: `http://127.0.0.1:${server.address().port}`, grant_type: 'authorization_code' }) });
    const d = await r.json(); if (!d.refresh_token) throw new Error('Google ne login wapas nahi diya (' + String(d.error || r.status) + ')');
    if (!/youtube\.force-ssl/.test(d.scope || '') || !/youtube\.upload/.test(d.scope || '')) throw new Error('YouTube ki dono ijazaton par tick nahi laga. Dobara chalayein aur tick lagayein.');
    const c = await (await fetch('https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true', { headers: { Authorization: 'Bearer ' + d.access_token } })).json(), ch = (c.items || [])[0];
    if (!ch) throw new Error('channel nahi mila: ' + String((c.error || {}).message || '').slice(0, 150));
    if (String(ch.snippet.customUrl || '').toLowerCase() !== HANDLE) throw new Error('Ye channel "' + ch.snippet.title + '" hai. Dobara chalayein aur Welcome to Duskville chunein.');
    const p = process.platform === 'win32' ? spawnSync('clip', { input: d.refresh_token }) : process.platform === 'darwin' ? spawnSync('pbcopy', { input: d.refresh_token }) : spawnSync('xclip', ['-selection', 'c'], { input: d.refresh_token });
    if (p.error || p.status) throw new Error('clipboard mein copy nahi hua');
    ok = true; res.end('Done! Welcome to Duskville connected. Now paste it on the GitHub page.');
    console.log('\nTAYYAR HAI: Welcome to Duskville jur gaya aur login clipboard mein copy ho gayi.');
    console.log('Ab GitHub ka page khul raha hai:\n  Name   = DUSK_YT_REFRESH_TOKEN\n  Secret = Ctrl+V\n  phir "Add secret"\n\nPage na khule to: ' + PAGE + '\nYe login kisi ko na bhejein, chat mein bhi nahi.\n');
  } catch (e) { res.end('Not done: ' + e.message); console.log('\nNahi hua: ' + e.message + '\n'); }
  server.close(); if (ok) open(PAGE); setTimeout(() => process.exit(ok ? 0 : 1), 1500);
});
server.listen(0, '127.0.0.1', () => {
  const url = 'https://accounts.google.com/o/oauth2/v2/auth?' + new URLSearchParams({ client_id: E.YT_CLIENT_ID, redirect_uri: `http://127.0.0.1:${server.address().port}`, response_type: 'code',
    scope: 'https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl', access_type: 'offline', prompt: 'consent select_account', state });
  console.log('Browser khul raha hai: jis Google account par Duskville bana hai wo chunein, phir WELCOME TO DUSKVILLE channel (Blocky nahi), phir dono ijazaton par tick aur Continue.\nNa khule to ye link kholen:\n\n' + url + '\n'); open(url);
});
