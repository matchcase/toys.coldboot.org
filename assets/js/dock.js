// Decides where the balloon and its preview window go, in window coordinates.
// DOM-free on purpose, so scripts/check_dock.mjs can try every window size and toy position.

export const EDGE = 8; // kept clear between either box and the edge of the window
export const GAP = 6; // between the balloon and the preview
export const NARROW = 720; // below this the two are stacked instead of side by side

const clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi));
const meet = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

// win: { w, h }. toy: { x, y, w, h }, the space the toy needs. tip: { w, h }.
// sizes: preview sizes to try, best first; leave it empty for a toy without one.
// Returns { tip: { x, y }, preview: { x, y, size } or null }, where size indexes `sizes`.
export function dock(win, toy, tip, sizes = []) {
  const middle = toy.x + toy.w / 2;
  const right = toy.x + toy.w, bottom = toy.y + toy.h;
  const fitsX = (x, w) => x >= EDGE && x + w <= win.w - EDGE;
  const fitsY = (y, h) => y >= EDGE && y + h <= win.h - EDGE;
  const alongX = (x, w) => clamp(x, EDGE, Math.max(EDGE, win.w - EDGE - w));
  const alongY = (y, h) => clamp(y, EDGE, Math.max(EDGE, win.h - EDGE - h));
  const sides = middle <= win.w / 2 ? [1, -1] : [-1, 1]; // the roomier side first

  const above = fitsY(toy.y - tip.h, tip.h);
  const below = !above && fitsY(bottom, tip.h);
  const home = { x: alongX(middle - tip.w / 2, tip.w), y: above ? toy.y - tip.h : bottom };

  // Side by side. The balloon may slide along to make room, but stays over its toy.
  const beside = (size) => {
    const y = alongY(above ? home.y + tip.h - size.h : home.y, size.h);
    const level = y < bottom && toy.y < y + size.h; // the preview reaches down (or up) past the toy
    for (const side of sides) {
      let x = side > 0 ? home.x + tip.w + GAP : home.x - GAP - size.w;
      if (level) x = side > 0 ? Math.max(x, right) : Math.min(x, toy.x - size.w);
      x = alongX(x, size.w);
      const tipX = side > 0 ? x - GAP - tip.w : x + size.w + GAP;
      if (!fitsX(x, size.w) || !fitsX(tipX, tip.w) || tipX > middle || tipX + tip.w < middle) continue;
      if (meet({ x, y, ...size }, toy)) continue;
      return { tip: { x: tipX, y: home.y }, preview: { x, y } };
    }
    return null;
  };

  // Both next to the toy, preview under the balloon: for windows too short to go above or below.
  const column = (size) => {
    const h = tip.h + GAP + size.h;
    if (h > win.h - 2 * EDGE) return null;
    const y = alongY(toy.y + toy.h / 2 - h / 2, h);
    for (const side of sides) {
      const at = (w) => (side > 0 ? right : toy.x - w);
      if (!fitsX(at(tip.w), tip.w) || !fitsX(at(size.w), size.w)) continue;
      return { tip: { x: at(tip.w), y }, preview: { x: at(size.w), y: y + tip.h + GAP } };
    }
    return null;
  };

  // One over the other, or the preview on the far side of the toy.
  const stacked = (size) => {
    if (!fitsX(alongX(0, size.w), size.w)) return null;
    const x = alongX(middle - size.w / 2, size.w);
    const spots = above ? [home.y - GAP - size.h, bottom] : [home.y + tip.h + GAP, toy.y - size.h];
    const y = spots.find((spot) => fitsY(spot, size.h));
    return y === undefined ? null : { tip: home, preview: { x, y } };
  };

  const roomy = above || below;
  const plans = win.w < NARROW ? [roomy && stacked] : [roomy && beside, column, roomy && stacked];
  for (const plan of plans) {
    if (!plan) continue;
    for (let i = 0; i < sizes.length; i++) {
      const spot = plan(sizes[i]);
      if (spot) return { tip: spot.tip, preview: { ...spot.preview, size: i } };
    }
  }
  if (roomy) return { tip: home, preview: null };
  const side = sides.find((s) => fitsX(s > 0 ? right : toy.x - tip.w, tip.w));
  if (side) return { tip: { x: side > 0 ? right : toy.x - tip.w, y: alongY(toy.y + (toy.h - tip.h) / 2, tip.h) }, preview: null };
  return { tip: { x: home.x, y: alongY(toy.y - tip.h, tip.h) }, preview: null }; // no room anywhere: stay readable
}
