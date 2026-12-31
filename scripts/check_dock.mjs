// Tries the balloon and preview placement over many windows, toy positions and sizes, no browser needed:
//   node scripts/check_dock.mjs
import { dock, EDGE } from '../assets/js/dock.js';

const SHOTS = [[420, 294], [420, 236], [420, 39], [420, 257], [420, 234], [412, 228], [400, 225], [344, 320]];
const CHROME = [16, 44];
const TIPS = [[230, 92], [300, 116], [340, 116], [340, 140]];
const meet = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const inside = (r, win) => r.x >= EDGE && r.y >= EDGE && r.x + r.w <= win.w - EDGE && r.y + r.h <= win.h - EDGE;

let tried = 0, failed = 0;
const fail = (why, ...what) => { if (failed++ < 10) console.log('FAIL ', why, JSON.stringify(what)); };
for (const [w, h] of [[2560, 1440], [1920, 1080], [1440, 900], [1366, 650], [1280, 720], [1024, 768], [820, 1180], [719, 900], [600, 800], [390, 844]]) {
  const win = { w, h };
  const unit = w <= 640 ? Math.max(1, Math.round(Math.min(3, w / 170))) : Math.round(Math.max(2.5, Math.min(5, w / 360)));
  let shown = 0, full = 0, total = 0, over = 0;
  for (let cx = 36 * unit; cx <= w - 36 * unit; cx += 23) {
    for (let cy = 50 * unit; cy <= h - 30 * unit; cy += 19) {
      const toy = { x: cx - 36 * unit, y: cy - 48 * unit, w: 72 * unit, h: 96 * unit };
      for (const [tw, th] of TIPS) {
        for (const [sw, sh] of SHOTS) {
          const sizes = [1, 0.75, 0.5].map((k) => ({ w: Math.round(sw * k) + CHROME[0], h: Math.round(sh * k) + CHROME[1] }));
          const spot = dock(win, toy, { w: tw, h: th }, sizes);
          const tip = { ...spot.tip, w: tw, h: th };
          tried++, total++;
          if (!inside(tip, win)) fail('balloon leaves the window', win, toy, tip);
          if (meet(tip, toy)) over++;
          if (!spot.preview) continue;
          const shot = { ...spot.preview, ...sizes[spot.preview.size] };
          shown++, full += spot.preview.size === 0;
          if (!inside(shot, win)) fail('preview leaves the window', win, toy, shot);
          if (meet(shot, toy)) fail('preview covers the toy', win, toy, shot);
          if (meet(shot, tip)) fail('preview covers the balloon', win, tip, shot);
          if (meet(tip, toy)) fail('balloon covers the toy', win, toy, tip);
          if (dock(win, toy, { w: tw, h: th }).preview) fail('preview without a picture', win);
        }
      }
    }
  }
  const share = (n) => `${((100 * n) / total).toFixed(1)}%`;
  console.log(`${w}x${h}`.padEnd(10), `preview shown ${share(shown)}, at full size ${share(full)}, balloon over toy ${share(over)}`);
}
console.log(`${tried} placements, ${failed} failed`);
process.exit(failed ? 1 : 0);
