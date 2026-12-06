// node optimize_glb.mjs in.glb out.glb [--texture-max 2048] [--no-draco]
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRDracoMeshCompression } from '@gltf-transform/extensions';
import { dedup, prune, weld, textureCompress } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const [, , inPath, outPath, ...rest] = process.argv;
const arg = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const texMax = Number(arg('--texture-max', 2048));
mkdirSync(dirname(outPath), { recursive: true });

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.decoder': await draco3d.createDecoderModule(),
  'draco3d.encoder': await draco3d.createEncoderModule(),
});
const doc = await io.read(inPath); const root = doc.getRoot();
const DYNAMIC = /__(STATUS|ROT_[XYZ]|MOV_[XYZ]|FLOW_[UV])$/;
const ANCHOR = /^(CAM|SEN|POI)_[A-Z0-9_]+__ANCHOR$/;
const snap = new Map();
for (const n of root.listNodes()) if (n.getName()) snap.set(n.getName(), {
  mesh: !!n.getMesh(), extras: JSON.stringify(n.getExtras()), parent: n.getParentNode()?.getName() ?? null });
const contract = [...snap.keys()].filter(n => DYNAMIC.test(n) || ANCHOR.test(n));

await doc.transform(dedup({ keepUniqueNames: true }));
await doc.transform(weld({ tolerance: 0.0001, overwrite: true }));
await doc.transform(prune({ keepLeaves: true, keepExtras: true, keepAttributes: true }));
await doc.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [texMax, texMax], quality: 85, slots: /^(?!normalTexture).*/ }));
await doc.transform(textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [texMax, texMax], nearLossless: true, slots: /^normalTexture$/ }));

const bad = [];
for (const name of contract) {
  const n = root.listNodes().find(x => x.getName() === name);
  if (!n) { bad.push('lost node: ' + name); continue; }
  const was = snap.get(name);
  if (JSON.stringify(n.getExtras()) !== was.extras) bad.push('extras changed: ' + name);
  if (was.mesh && !n.getMesh()) bad.push('lost mesh: ' + name);
}
if (bad.length) { console.error('CONTRACT BROKEN\n  ' + bad.join('\n  ')); process.exit(1); }

if (!rest.includes('--no-draco')) {
  root.listExtensionsUsed().forEach(e => { if (e.extensionName === 'KHR_draco_mesh_compression') e.dispose(); });
  doc.createExtension(KHRDracoMeshCompression).setRequired(false)
     .setEncoderOptions({ method: 'edgebreaker', quantizePosition: 14, quantizeNormal: 10 });
}
await io.write(outPath, doc);

let tris = 0;
for (const m of root.listMeshes()) for (const p of m.listPrimitives()) {
  const i = p.getIndices(), pos = p.getAttribute('POSITION');
  tris += (i ? i.getCount() : pos ? pos.getCount() : 0) / 3;
}
const manifest = { schemaVersion: '1.0.0', units: 'meter', upAxis: 'Y',
  stats: { triangles: Math.round(tris), nodes: root.listNodes().length, meshes: root.listMeshes().length, materials: root.listMaterials().length },
  anchors: [], dynamic: [], extras: {}, extensionsUsed: root.listExtensionsUsed().map(e => e.extensionName) };
for (const n of root.listNodes()) {
  const name = n.getName(); if (!name) continue;
  const e = n.getExtras();
  if (Object.keys(e).length) manifest.extras[name] = e;
  const item = { name, translation: n.getTranslation().map(v => +v.toFixed(4)), parent: n.getParentNode()?.getName() ?? null };
  if (ANCHOR.test(name)) manifest.anchors.push({ ...item, extras: e });
  if (DYNAMIC.test(name)) manifest.dynamic.push(item);
}
writeFileSync(outPath.replace(/\.glb$/i, '') + '.manifest.json', JSON.stringify(manifest, null, 2));
console.log(JSON.stringify(manifest.stats));
console.log('OK ' + manifest.anchors.length + ' anchors, ' + manifest.dynamic.length + ' dynamic parts preserved');
