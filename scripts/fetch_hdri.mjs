// node fetch_hdri.mjs --list [关键词]                       列出 Poly Haven HDRI（按下载量排序）
// node fetch_hdri.mjs <id> [--res 2k] [--format hdr|exr] [--out assets/hdri]
// Poly Haven：资产 CC0；API 2026-07-18 起免费可商用，但必须带 User-Agent，且在线使用要向用户注明来源。
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

process.on('uncaughtException', (e) => { console.error('HDRI_FAIL ' + e.message); process.exit(1); });
const UA = { 'User-Agent': 'twin-skill-hdri/2.1' };
const API = 'https://api.polyhaven.com';
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const get = async (u) => { const r = await fetch(u, { headers: UA }); if (!r.ok) throw new Error(r.status + ' ' + u); return r; };

if (!args.length || args[0] === '--list') {
  const q = (args[1] || '').toLowerCase();
  const all = await (await get(API + '/assets?type=hdris')).json();
  const rows = Object.entries(all)
    .filter(([id, a]) => !q || (id + ' ' + a.name + ' ' + (a.tags || []).join(' ') + ' ' + JSON.stringify(a.attributes || {})).toLowerCase().includes(q))
    .sort((x, y) => (y[1].download_count || 0) - (x[1].download_count || 0)).slice(0, 25);
  for (const [id, a] of rows) console.log(id.padEnd(32), (a.attributes?.environment || '').padEnd(8), (a.attributes?.time_of_day || '').padEnd(10), a.name);
  console.log(rows.length + ' shown');
  process.exit(0);
}

const id = args[0], res = opt('--res', '2k'), fmt = opt('--format', 'hdr'), out = opt('--out', 'assets/hdri');
const files = await (await get(API + '/files/' + encodeURIComponent(id))).json();
const f = files?.hdri?.[res]?.[fmt];
if (!f) { console.error('无此分辨率/格式：' + res + '/' + fmt + '，可选：' + Object.keys(files?.hdri || {}).join(',')); process.exit(1); }
mkdirSync(out, { recursive: true });
const dest = join(out, id + '_' + res + '.' + fmt);
const md5 = (b) => createHash('md5').update(b).digest('hex');
if (existsSync(dest) && md5(readFileSync(dest)) === f.md5) console.log('已存在且校验通过：' + dest);
else {
  const buf = Buffer.from(await (await get(f.url)).arrayBuffer());
  if (md5(buf) !== f.md5) { console.error('MD5 不符，已丢弃：' + f.url); process.exit(1); }
  writeFileSync(dest, buf);
}
const info = await (await get(API + '/info/' + encodeURIComponent(id))).json();
const credit = { id, name: info.name, file: dest, res, format: fmt, md5: f.md5, bytes: f.size,
  license: 'CC0-1.0', source: 'https://polyhaven.com/a/' + id, authors: info.authors,
  coords: info.coords ?? null, whitebalance: info.whitebalance ?? null, evs_cap: info.evs_cap ?? null,
  attribution: 'HDRI: ' + info.name + ' by ' + Object.keys(info.authors || {}).join(', ') + ' — Poly Haven (CC0)' };
writeFileSync(dest + '.json', JSON.stringify(credit, null, 2));
console.log('HDRI_OK ' + dest + ' (' + (f.size / 1048576).toFixed(1) + ' MB) ' + credit.attribution);
