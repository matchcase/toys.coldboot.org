// Renders toys with the exact renderer the site uses. Driven by contact_sheet.py:
//   node render_toys.mjs <job.json> <out.rgba>
import { readFileSync, writeFileSync } from 'node:fs';
import { createToyStage, decodeToySheet, renderToy, STAGE } from '../assets/js/toy-renderer.js';

const [jobPath, outPath] = process.argv.slice(2);
const job = JSON.parse(readFileSync(jobPath, 'utf8'));
const stage = createToyStage();
const load = ({ raw, width, height, meta }) =>
  decodeToySheet({ width, height, data: new Uint8ClampedArray(readFileSync(raw)) }, meta);

const out = Buffer.alloc(job.toys.length * job.poses.length * STAGE * STAGE * 4);
let at = 0;
for (const entry of job.toys) {
  const toy = { body: load(entry.body), glass: entry.glass && load(entry.glass) };
  for (const pose of job.poses) {
    const px = renderToy(stage, toy, { ...pose, glow: 1.05 });
    Buffer.from(px.buffer, px.byteOffset, px.byteLength).copy(out, at);
    at += STAGE * STAGE * 4;
  }
}
writeFileSync(outPath, out);
console.log(STAGE);
