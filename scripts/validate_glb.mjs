// node validate_glb.mjs file.glb [--max-tris 600000] [--max-mb 40]
import { readFileSync, statSync } from 'node:fs';
import validator from 'gltf-validator';
const file = process.argv[2];
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? Number(process.argv[i + 1]) : d; };
const maxTris = arg('--max-tris', 1000000), maxMB = arg('--max-mb', 50);
const report = await validator.validateBytes(new Uint8Array(readFileSync(file)), { maxIssues: 200, uri: file });
const i = report.issues, mb = +(statSync(file).size / 1048576).toFixed(2);
const tris = report.info?.triangleCount ?? 0;
console.log('size ' + mb + ' MB / tris ' + tris + ' / draws ' + report.info?.drawCallCount);
for (const m of i.messages) console.log((m.severity === 0 ? 'ERROR ' : m.severity === 1 ? 'WARN  ' : 'INFO  ') + m.code + ' @ ' + m.pointer + ': ' + m.message);
const fail = [];
if (i.numErrors > 0) fail.push(i.numErrors + ' validator error(s)');
if (mb > maxMB) fail.push('size ' + mb + ' > ' + maxMB);
if (maxTris && tris > maxTris) fail.push('triangles ' + tris + ' > ' + maxTris);
if (fail.length) { console.error('VALIDATION FAILED: ' + fail.join('; ')); process.exit(1); }
console.log('VALIDATION PASSED');
