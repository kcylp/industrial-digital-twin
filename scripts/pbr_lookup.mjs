// node pbr_lookup.mjs <关键词...> [--kind materials|lightsources|cameras] [--json out.json]
// 数据源：physicallybased.info v2（CC0，每条带出处）。颜色取 srgb-linear，直接填 Principled BSDF（线性值），
// 同时给出 sRGB 十六进制，便于和现场照片目测比对。
process.on('uncaughtException', (e) => { console.error('PBR_FAIL ' + e.message); process.exit(1); });
import { writeFileSync } from 'node:fs';
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const kind = opt('--kind', 'materials'), jsonOut = opt('--json', null);
const q = args.join(' ').toLowerCase();
const r = await fetch('https://api.physicallybased.info/v2/' + kind, { headers: { 'User-Agent': 'twin-skill-pbr/2.1' } });
if (!r.ok) throw new Error(r.status + ' ' + kind);
const data = (await r.json()).data;
const lin = (arr) => (arr || []).find(c => c.colorSpace === 'srgb-linear')?.color;
const toHex = (c) => '#' + c.map(v => { v = Math.min(1, Math.max(0, v)); v = v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; return Math.round(v * 255).toString(16).padStart(2, '0'); }).join('').toUpperCase();
const hay = (o) => JSON.stringify([o.name, o.make, o.model, o.category, o.group, o.tags]).toLowerCase();
const hits = data.filter(o => !q || q.split(/\s+/).every(w => hay(o).includes(w)));
const rows = hits.map(o => {
  if (kind === 'materials') {
    const c = lin(o.color);
    return { name: o.name, category: (o.category || []).join('/'), linear: c, srgbHex: c ? toHex(c) : null,
      metalness: o.metalness, roughness: o.roughness, ior: o.ior ?? null, transmission: o.transmission ?? null,
      thinWalled: o.thinWalled ?? null, sources: (o.references || o.sources || []).slice(0, 2).map(s => s.url || s) };
  }
  if (kind === 'lightsources') return { name: o.name, type: o.type, unit: o.unit, category: o.category,
    variants: (o.variants || []).map(v => ({ format: v.format, intensity: v.intensity, temperature: v.temperature, angle: v.angle, linear: lin(v.color) })) };
  return { make: o.make, model: o.model, sensors: (o.sensorSize || []).map(s => ({ format: s.format, sizeMM: s.size, focalMM: s.focalLength })) };
});
if (kind === 'materials') {
  console.log('名称'.padEnd(26) + '线性RGB(填Blender)'.padEnd(26) + 'sRGB'.padEnd(9) + 'Met  Rough  IOR');
  for (const x of rows) console.log(String(x.name).padEnd(26) + (x.linear ? x.linear.map(v => v.toFixed(3)).join(',') : '-').padEnd(26) +
    String(x.srgbHex).padEnd(9) + String(x.metalness ?? '-').padEnd(5) + String(x.roughness ?? '-').padEnd(7) + (Array.isArray(x.ior) ? x.ior[0] : x.ior ?? '-'));
} else console.log(JSON.stringify(rows, null, 1).slice(0, 4000));
console.log(rows.length + ' 条，来源 physicallybased.info（CC0）');
if (jsonOut) writeFileSync(jsonOut, JSON.stringify(rows, null, 2));
