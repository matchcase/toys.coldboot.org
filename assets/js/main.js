import { dock } from './dock.js';
import { createToyStage, decodeToySheet, projectPoint, renderToy, LIFT, SQUASH, STAGE } from './toy-renderer.js';

const TAU = Math.PI * 2;
const SPRITES = 'assets/sprites/';
const SHADOW_W = 88;
const SHADOW_H = 44;
const DRAG_SLOP = 6;
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

// Art pixels one toy needs on the shelf, including room to bob and its shadow.
const NEED_W = 70;
const NEED_H = 88;

// Turning a toy redraws it. All redraws in a frame share this many milliseconds, longest-waiting
// toy first, so a full shelf on a slow phone turns a little less often instead of dropping frames.
const DRAW_BUDGET = 5;
const TURN_EVERY = 28; // ms between redraws of a toy nobody is holding

const STAR = ['#fffef0', '#ffd95a'];

// What leaves each toy, and where, in sculpting space (see build_sprites.py).
const VENTS = {
  'perpetual-stew': { kind: 'puff', at: [[27, 30, 44], [38, 34, 44], [31, 40, 44]], every: 0.55, size: 4.4, tone: ['#fffaf0', '#dcd3e4'] },
  buildq: { kind: 'puff', at: [[31.5, 50, 52]], every: 0.7, size: 5, tone: ['#f4f4fa', '#b9bdd4'] },
  seergpt: { kind: 'spark', at: [[13, 32, 54], [50, 30, 48], [38, 32, 63], [22, 46, 40], [44, 46, 58]], every: 0.5, size: 4, tone: ['#ffffff', '#f0b4ff'] },
  comboman: { kind: 'spark', at: [[12, 34, 48], [24, 34, 46], [18, 34, 51], [41, 35, 22], [32, 26, 24], [52, 25, 24]], every: 0.55, size: 4, tone: STAR },
  roguerush: { kind: 'spark', at: [[18, 38, 30], [32, 40, 33], [46, 30, 30], [26, 28, 33], [37, 35, 58]], every: 0.7, size: 3, tone: STAR },
  gazer: { kind: 'spark', at: [[44, 34, 52], [36.5, 37, 45], [51.5, 37, 45], [44, 40, 39], [18, 34, 36], [28, 34, 36]], every: 0.8, size: 3, tone: STAR },
  yui: { kind: 'note', at: [[24, 40, 24], [47, 36, 58], [34, 38, 38]], every: 1.1, size: 0, tone: ['#ffffff', '#10142e'] },
};

const MOTION = {
  puff: { life: 1.7, rise: 11, sway: 3, drift: 2 },
  spark: { life: 0.7, rise: 3, sway: 0, drift: 0 },
  note: { life: 1.9, rise: 12, sway: 7, drift: 3 },
};

const root = document.documentElement;
const shelf = document.getElementById('toys');
const tip = document.getElementById('tip');
const peek = document.getElementById('tip-preview');
const peekPicture = peek.querySelector('.picture');
const spinButton = document.getElementById('spin');
const tray = document.querySelector('.tray');
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const noHover = matchMedia('(hover: none)');

// The picture a toy shows beside its balloon. Its size is in the markup, so space is kept before it loads.
function readShot({ dataset }) {
  if (!dataset.preview) return null;
  const [w, h] = dataset.previewSize.split('x').map(Number);
  return { src: dataset.preview, alt: dataset.previewAlt ?? '', w, h, img: null, ready: false };
}

const toys = [...document.querySelectorAll('.toy')].map((link, index) => ({
  link,
  index,
  cell: link.closest('li'),
  id: link.dataset.toy,
  name: link.querySelector('.toy-name').textContent,
  about: link.querySelector('.toy-about').textContent,
  opens: link.dataset.opens,
  shot: readShot(link),
}));

let view = { w: 0, h: 0, top: 0, dpr: 1, scale: 3, unit: 3 };
let paused = calm.matches;
let energy = paused ? 0 : 1; // eases idle motion in and out when paused
let active = null; // hovered, focused or held toy
let held = null;
let clock = 0;
let puffs = [];
let scrolledAt = -1e9;
let settled = true;
let tipBox = { w: 0, h: 0 };
let peekFrame = { w: 0, h: 0 }; // what the preview window adds around its picture
let docked = null; // where the balloon was last placed, and for which scroll position
const stage = createToyStage();

const damp = (rate, dt) => 1 - Math.exp(-rate * dt);

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

/* ---------- Loading ---------- */

async function loadImageData(url) {
  const img = new Image();
  img.src = url;
  await img.decode();
  const c = makeCanvas(img.naturalWidth, img.naturalHeight);
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(img, 0, 0);
  return g.getImageData(0, 0, c.width, c.height);
}

// Height field of the toy's footprint, softened so the dither has an edge to work on.
function softFootprint(vol) {
  const R = 48;
  const size = R * 2;
  let field = new Float32Array(size * size);
  const ox = R - vol.pivot[0], oy = R - vol.pivot[1];
  for (let z = 0; z < vol.h; z++) {
    for (let y = 0; y < vol.l; y++) {
      for (let x = 0; x < vol.w; x++) {
        if (vol.voxId[z * vol.strideZ + y * vol.w + x]) field[Math.round(y + oy) * size + Math.round(x + ox)] = 1;
      }
    }
  }
  for (let pass = 0; pass < 2; pass++) {
    for (const step of [1, size]) {
      const next = new Float32Array(field.length);
      for (let i = 4 * size; i < field.length - 4 * size; i++) {
        let sum = 0;
        for (let k = -3; k <= 3; k++) sum += field[i + k * step];
        next[i] = sum / 7;
      }
      field = next;
    }
  }
  return { field, size, R };
}

async function loadToy(toy, meta) {
  const [body, glass] = await Promise.all([
    loadImageData(`${SPRITES}${meta.body.name}.png`),
    meta.glass ? loadImageData(`${SPRITES}${meta.glass.name}.png`) : null,
  ]);
  toy.body = decodeToySheet(body, meta.body);
  toy.glass = glass && decodeToySheet(glass, meta.glass);
  toy.origin = meta.body.origin;
  toy.foot = softFootprint(toy.body);
  toy.spriteCtx = toy.sprite.getContext('2d');
  toy.pixels = new ImageData(STAGE, STAGE);
  toy.shadeCtx = toy.shade.getContext('2d');
  toy.shadePixels = new ImageData(SHADOW_W, SHADOW_H);
  toy.ready = true;
}

// Fetch a few toys at a time, always the ones closest to what is on screen.
function loadShelf(manifest) {
  const waiting = [...toys];
  const next = async () => {
    if (!waiting.length) return;
    const middle = view.top + view.h / 2;
    const gap = (toy) => Math.abs(toy.homeY - middle);
    const toy = waiting.reduce((a, b) => (gap(b) < gap(a) ? b : a));
    waiting.splice(waiting.indexOf(toy), 1);
    try {
      await loadToy(toy, manifest[toy.id]);
    } catch (err) {
      toy.cell.classList.add('broken'); // still a link, with its name showing
      console.error(err);
    }
    await next();
  };
  for (let i = 0; i < 4; i++) next();
}

function prepare(toy, meta) {
  const i = toy.index;
  toy.half = meta.body.h * 0.5 * LIFT;
  toy.shade = makeCanvas(SHADOW_W, SHADOW_H);
  toy.shade.className = 'shade';
  toy.sprite = makeCanvas(STAGE, STAGE);
  toy.cell.prepend(toy.shade, toy.sprite);
  Object.assign(toy, {
    phase: i * 2.399,
    dir: i % 2 ? -1 : 1,
    yaw: (i % 2 ? 1 : -1) * (0.75 + (i % 3) * 0.12),
    vYaw: 0,
    pitch: 0,
    vPitch: 0,
    roll: 0,
    lift: calm.matches ? 0 : 46 + (i % 9) * 7, // every toy drops in the first time you reach it
    vLift: 0,
    pullX: 0,
    pullY: 0,
    nextPuff: (i % 5) * 0.3,
    x: 0,
    y: 0,
    ready: false,
    near: false,
    dirty: true,
    drawnAt: -1e9,
  });
}

/* ---------- Layout ---------- */

// Rows alternate between `cols` and one fewer, like bricks. A lonely last row is shared out.
function rowsFor(count, cols) {
  if (cols < 3) return Array.from({ length: Math.ceil(count / cols) }, (_, r) => Math.min(cols, count - r * cols));
  const rows = [];
  let left = count;
  while (left > 0) {
    const n = Math.min(left, cols - (rows.length % 2));
    rows.push(n);
    left -= n;
  }
  if (rows.length > 2 && rows.at(-1) < Math.max(2, cols - 2)) {
    let spare = rows.pop();
    for (let r = rows.length - 1; r >= 0 && spare; r--) {
      if (rows[r] < cols) rows[r]++, spare--;
    }
    if (spare) rows.push(spare);
  }
  return rows;
}

function layout() {
  const w = root.clientWidth;
  const h = window.innerHeight;
  const dpr = window.devicePixelRatio || 1;
  // Keep the toy you were looking at in place when the shelf reflows.
  const middle = view.top + view.h / 2;
  const anchor = view.w && view.top > 0
    ? toys.reduce((a, b) => (Math.abs(b.homeY - middle) < Math.abs(a.homeY - middle) ? b : a)) : null;
  const anchorY = anchor && anchor.homeY - view.top;

  const small = w <= 640;
  const touch = root.classList.contains('touch');
  const label = touch ? (small || h <= 480 ? 11 : 24) : 0;
  const want = small ? Math.min(3, w / 170) : Math.max(2.5, Math.min(5, w / 360));
  const scale = Math.max(1, Math.round(want * dpr)); // whole device pixels per art pixel
  const cols = Math.max(2, Math.floor((w * dpr) / (scale * NEED_W)));
  const unit = scale / dpr;
  view = { w, h, top: window.scrollY, dpr, scale, unit };
  root.style.setProperty('--wall-scale', Math.max(1, Math.round((small ? 2 : 3) * dpr)) / dpr);

  const rows = rowsFor(toys.length, cols);
  const pitch = NEED_H * unit + label;
  const stagger = (cols === 2 ? 9 : 7) * unit;
  // On short screens the tray sits at the top, beside the title bar.
  const bar = tray.getBoundingClientRect();
  const trayOnTop = bar.top < h / 2;
  const top = Math.max(small ? 34 : 50, trayOnTop ? bar.bottom : 0) + stagger;
  let n = 0;
  rows.forEach((count, r) => {
    const cw = w / count;
    for (let c = 0; c < count; c++) {
      const toy = toys[n++];
      // Neighbours sit at staggered heights, so the shelf never reads as a grid.
      const down = (c + (count % 2 ? r : 0)) % 2 ? 1 : -1;
      const wander = ((n * 7) % 5 - 2) * 1.2 * unit;
      toy.homeX = cw * (c + 0.5);
      toy.homeY = top + pitch * (r + 0.5) - 5 * unit - label * 0.5 + down * stagger + wander;
      toy.boxW = Math.min(NEED_W * unit, cw) * 0.9;
      toy.boxH = (toy.half * 2 + 30) * unit;
      toy.link.style.width = `${Math.round(toy.boxW)}px`;
      toy.link.style.height = `${Math.round(toy.boxH)}px`;
      toy.driftX = Math.max(0, Math.min(6, (cw - NEED_W * unit) * 0.25));
      toy.x = toy.homeX;
      toy.y = toy.homeY;
      sizeCanvas(toy.sprite);
      sizeCanvas(toy.shade);
      place(toy);
    }
  });
  const foot = (trayOnTop ? 40 : bar.height) + (small || touch ? 20 : 4);
  shelf.style.height = `${Math.round(top + pitch * rows.length + stagger + foot)}px`;
  clearPuffs();
  if (anchor) {
    window.scrollTo(0, anchor.homeY - anchorY);
    view.top = window.scrollY;
  }
  if (active) showTip(active);
}

// Phone browsers resize the window as their toolbar slides away; only a new width moves the toys.
function resize() {
  if (root.clientWidth === view.w && (window.devicePixelRatio || 1) === view.dpr) view.h = window.innerHeight;
  else layout();
}

/* ---------- Drawing ---------- */

function renderShadow(toy, height) {
  const out = new Uint32Array(toy.shadePixels.data.buffer);
  const { field, size, R } = toy.foot;
  const grow = 1 + height * 0.012; // a higher toy casts a smaller, looser shadow
  const cut = 0.1 + Math.min(0.42, height * 0.016);
  const cos = Math.cos(toy.yaw) * grow, sin = Math.sin(toy.yaw) * grow;
  const ink = ((112 << 24) | (46 << 16) | (18 << 8) | 10) >>> 0;
  for (let y = 0; y < SHADOW_H; y++) {
    const wy = (y - (SHADOW_H - 1) * 0.5) / SQUASH;
    for (let x = 0; x < SHADOW_W; x++) {
      const wx = x - (SHADOW_W - 1) * 0.5;
      const u = Math.round(cos * wx + sin * wy) + R;
      const v = Math.round(-sin * wx + cos * wy) + R;
      const f = u >= 0 && v >= 0 && u < size && v < size ? field[v * size + u] : 0;
      out[y * SHADOW_W + x] = f > cut + ((BAYER[(y & 3) * 4 + (x & 3)] + 0.5) / 16) * 0.55 ? ink : 0;
    }
  }
  toy.shadeCtx.putImageData(toy.shadePixels, 0, 0);
}

function renderSprite(toy) {
  const glow = 1.04 + 0.1 * energy * Math.sin(clock * 2.3 + toy.phase);
  const pixels = renderToy(stage, toy, { yaw: toy.yaw, pitch: toy.pitch, roll: toy.roll, glow, halo: toy === active });
  new Uint32Array(toy.pixels.data.buffer).set(pixels);
  toy.spriteCtx.putImageData(toy.pixels, 0, 0);
}

function pixelArt(w, h, paint) {
  const c = makeCanvas(w, h);
  const g = c.getContext('2d');
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const tone = paint(x, y);
      if (!tone) continue;
      g.fillStyle = tone;
      g.fillRect(x, y, 1, 1);
    }
  }
  return c;
}

const NOTES = [
  ['...##...', '...###..', '...#.##.', '...#..#.', '...#..#.', '.###....', '####....', '.##.....'],
  ['..######', '..######', '..#....#', '..#....#', '..#....#', '.##...##', '###..###', '.#....#.'],
];

const PAINT = {
  // A round cloud with its lower right in shade.
  puff: (r, [light, dark]) => pixelArt(r * 2 + 3, r * 2 + 3, (x, y) => {
    const u = x - r - 1, v = y - r - 1;
    return Math.hypot(u, v) <= r + 0.35 && (u + v > r * 0.7 ? dark : light);
  }),
  // A four-pointed twinkle.
  spark: (r, [light, dark]) => pixelArt(r * 2 + 1, r * 2 + 1, (x, y) => {
    const u = Math.abs(x - r), v = Math.abs(y - r);
    return u * v === 0 ? (u + v < r * 0.6 ? light : dark) : u + v <= r * 0.6 && light;
  }),
  // An eighth note, or a pair, with an ink edge so it reads on any wallpaper.
  note: (k, [fill, edge]) => pixelArt(10, 10, (x, y) => {
    const on = (i, j) => NOTES[k][j - 1]?.[i - 1] === '#';
    return on(x, y) ? fill : (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1)) && edge;
  }),
};

const puffCache = new Map();
function puffSprite(kind, size, tone) {
  const key = kind + size + tone[0];
  if (!puffCache.has(key)) puffCache.set(key, PAINT[kind](size, tone));
  return puffCache.get(key);
}

// Every position is snapped to a whole device pixel, once, right here.
const snap = (v) => Math.round(v * view.dpr);

function sizeCanvas(c) {
  c.style.width = `${(c.width * view.scale) / view.dpr}px`;
  c.style.height = `${(c.height * view.scale) / view.dpr}px`;
}

function centre(c, x, y) {
  const left = snap(x) - (c.width * view.scale >> 1), top = snap(y) - (c.height * view.scale >> 1);
  c.style.transform = `translate(${left / view.dpr}px, ${top / view.dpr}px)`;
}

function place(toy) {
  centre(toy.sprite, toy.x, toy.y);
  centre(toy.shade, toy.homeX + (toy.sway ?? 0) + 3 * view.unit, toy.homeY + (toy.half + 11) * view.unit);
  toy.link.style.transform = `translate(${Math.round(toy.x - toy.boxW / 2)}px, ${Math.round(toy.y - toy.boxH / 2)}px)`;
}

/* ---------- Motion ---------- */

function step(toy, dt) {
  const t = clock + toy.phase;
  const isActive = toy === active;
  const isHeld = held?.toy === toy && held.dragging;

  if (!isHeld) {
    // Idle toys linger on their good side; a hovered one spins up.
    const linger = 1 - 0.7 * Math.cos(toy.yaw);
    const cruise = toy.dir * (isActive ? 1.5 : 0.62) * linger * energy;
    toy.vYaw += (cruise - toy.vYaw) * damp(Math.abs(toy.vYaw) > 2 ? 1.1 : 2.6, dt);
    toy.yaw = (toy.yaw + toy.vYaw * dt) % TAU;
    const tilt = energy * 0.07 * Math.sin(t * 0.8) - (isActive ? 0.1 : 0);
    toy.vPitch += ((tilt - toy.pitch) * 60 - toy.vPitch * 9) * dt;
    toy.pitch += toy.vPitch * dt;
    toy.pullX += -toy.pullX * damp(9, dt);
    toy.pullY += -toy.pullY * damp(9, dt);
  }
  toy.roll += (energy * 0.06 * Math.sin(t * 0.63 + 1) + toy.vYaw * 0.012 - toy.roll) * damp(5, dt);

  if (energy === 0 && Math.abs(toy.vYaw) < 0.01) toy.vYaw = 0;

  const rest = isActive ? 8 : 0;
  toy.vLift += ((rest - toy.lift) * 90 - toy.vLift * 11) * dt;
  toy.lift += toy.vLift * dt;

  const bob = energy * 2.6 * Math.sin(t * 1.15);
  toy.height = Math.max(0, toy.lift + bob + 2.6);
  toy.sway = energy * toy.driftX * Math.sin(t * 0.41);
  toy.x = toy.homeX + toy.sway + toy.pullX;
  toy.y = toy.homeY - (toy.lift + bob) * view.unit + toy.pullY;
}

function emit(toy, vent) {
  const { kind, tone } = vent;
  const at = vent.at[Math.floor(Math.random() * vent.at.length)];
  const [dx, dy] = projectPoint(toy, at.map((v, i) => v - toy.origin[i]), toy.yaw, toy.pitch, toy.roll);
  const el = document.createElement('canvas');
  toy.cell.append(el);
  puffs.push({
    toy, el, kind, tone, age: 0,
    size: vent.size * (0.7 + Math.random() * 0.4),
    pick: Math.floor(Math.random() * NOTES.length),
    life: MOTION[kind].life * (1 + Math.random() * 0.35),
    x: toy.x + dx * view.unit, y: toy.y + dy * view.unit, wobble: Math.random() * TAU,
  });
}

function clearPuffs(toy) {
  puffs = puffs.filter((p) => {
    if (toy && p.toy !== toy) return true;
    p.el.remove();
    return false;
  });
}

function stepPuffs(dt) {
  for (const toy of toys) {
    const vent = VENTS[toy.id];
    if (!vent || !toy.near || !toy.ready || energy < 0.5) continue;
    toy.nextPuff -= dt * (toy === active ? 1.8 : 1);
    if (toy.nextPuff > 0) continue;
    toy.nextPuff = vent.every * (0.75 + Math.random() * 0.5);
    emit(toy, vent);
  }
  puffs = puffs.filter((p) => {
    const move = MOTION[p.kind];
    p.age += dt;
    const k = p.age / p.life;
    if (k >= 1) {
      p.el.remove();
      return false;
    }
    p.y -= move.rise * view.unit * dt;
    p.x += (Math.sin(p.wobble + p.age * 2.4) * move.sway + move.drift) * view.unit * dt;
    const size = p.kind === 'note' ? p.pick : Math.round(p.size * Math.sin(Math.PI * Math.min(1, k * 0.9 + 0.1)));
    const faint = p.kind === 'puff' ? size < 2 : p.kind === 'spark' ? size < 1 : k > 0.8 && Math.floor(k * 40) % 2;
    p.el.style.visibility = faint ? 'hidden' : '';
    if (faint) return true;
    if (p.shown !== size) {
      p.shown = size;
      const art = puffSprite(p.kind, size, p.tone);
      p.el.width = art.width;
      p.el.height = art.height;
      p.el.getContext('2d').drawImage(art, 0, 0);
      sizeCanvas(p.el);
    }
    centre(p.el, p.x, p.y);
    return true;
  });
}

// Off-screen toys are neither stepped nor drawn. The margin covers a toy's own height plus a
// flick of the wheel, so whatever scrolls in is already turning.
function cull(toy) {
  const reach = view.h / 2 + (STAGE * 0.5 + 8) * view.unit;
  const near = Math.abs(toy.homeY - view.top - view.h / 2) < reach;
  if (near === toy.near) return near;
  toy.near = near;
  toy.cell.classList.toggle('near', near);
  if (!near) clearPuffs(toy);
  return near;
}

const poseOf = (toy) => [toy.yaw, toy.pitch, toy.roll, toy.height, toy === active ? 1 : 0, energy];

let last = 0;
function tick(now) {
  requestAnimationFrame(tick);
  const dt = Math.min(0.04, (now - last) / 1000 || 0.016);
  last = now;
  const began = performance.now();
  energy += ((paused ? 0 : 1) - energy) * damp(4, dt);
  if (energy < 0.002) energy = 0;
  clock += dt * energy;

  if (!settled && now - scrolledAt > 120) {
    settled = true; // the page moved under a still pointer: pick up whatever is there now
    if (!active && !held) activate(toys.find((toy) => toy.link.matches(':hover')) ?? null);
  }

  const queue = [];
  for (const toy of toys) {
    if (!cull(toy) || !toy.ready) continue;
    const { x, y } = toy;
    step(toy, dt);
    if (x !== toy.x || y !== toy.y || !toy.pose) place(toy);
    // A paused shelf costs nothing: no redraw until something changes.
    const pose = poseOf(toy);
    if (!toy.pose || pose.some((v, i) => Math.abs(v - toy.pose[i]) > 1e-4)) toy.dirty = true;
    toy.pose = pose;
    if (toy.dirty && (toy === active || now - toy.drawnAt >= TURN_EVERY)) queue.push(toy);
  }
  queue.sort((a, b) => (b === active) - (a === active) || a.drawnAt - b.drawnAt);
  for (const toy of queue) {
    renderSprite(toy);
    renderShadow(toy, toy.height);
    toy.dirty = false;
    toy.drawnAt = now;
    if (performance.now() - began > DRAW_BUDGET) break;
  }
  stepPuffs(dt);
  if (active) placeTip(active);
}

/* ---------- Tooltip ---------- */

function showTip(toy) {
  tip.querySelector('strong').textContent = toy.name;
  tip.querySelector('p').textContent = toy.about;
  tip.querySelector('small').textContent = `${noHover.matches ? 'Tap' : 'Click'} for ${toy.opens} · drag to spin`;
  tip.classList.add('on');
  tipBox = { w: tip.offsetWidth, h: tip.offsetHeight };
  docked = null;
  if (!noHover.matches) loadShot(toy);
}

// Fetched the first time a toy is pointed at, then kept. The window opens once the picture is decoded.
async function loadShot(toy) {
  const { shot } = toy;
  if (!shot || shot.img) return;
  shot.img = new Image(shot.w, shot.h);
  shot.img.alt = shot.alt;
  shot.img.src = shot.src;
  try {
    await shot.img.decode();
    shot.ready = true;
  } catch (err) {
    toy.shot = null; // just the balloon, then
    console.error(err);
  }
  if (active === toy) docked = null;
}

const SHOT_SCALES = [1, 0.75, 0.5];

function placeTip(toy) {
  // The balloon lives in the page like the toys do, but stays inside the window.
  if (docked && docked.toy === toy && docked.top === view.top && docked.h === view.h) return;
  docked = { toy, top: view.top, h: view.h };
  const { shot } = toy;
  const reachX = 36 * view.unit, reachY = (toy.half + 22) * view.unit;
  const box = { x: toy.homeX - reachX, y: toy.homeY - view.top - reachY, w: reachX * 2, h: reachY * 2 };
  const sizes = shot && !noHover.matches
    ? SHOT_SCALES.map((k) => ({ w: Math.round(shot.w * k) + peekFrame.w, h: Math.round(shot.h * k) + peekFrame.h })) : [];
  const spot = dock(view, box, tipBox, sizes);
  tip.style.transform = `translate(${Math.round(spot.tip.x)}px, ${Math.round(spot.tip.y + view.top)}px)`;

  const open = Boolean(spot.preview && shot.ready && tip.classList.contains('on'));
  if (open) {
    const { x, y, size } = spot.preview;
    if (shot.img.parentNode !== peekPicture) {
      peek.querySelector('strong').textContent = shot.src.split('/').pop();
      peekPicture.replaceChildren(shot.img);
    }
    peekPicture.style.width = `${sizes[size].w - peekFrame.w}px`;
    peekPicture.style.height = `${sizes[size].h - peekFrame.h}px`;
    peek.style.transform = `translate(${Math.round(x)}px, ${Math.round(y + view.top)}px)`;
  }
  peek.classList.toggle('on', open);
}

function hideTip() {
  tip.classList.remove('on');
  tip.style.transform = '';
  peek.classList.remove('on');
  docked = null;
}

/* ---------- Input ---------- */

function activate(toy) {
  if (active === toy) return;
  active?.cell.classList.remove('active');
  active = toy;
  if (!toy) {
    hideTip();
    return;
  }
  toy.cell.classList.add('active');
  if (!calm.matches && !held) toy.vYaw += toy.dir * 5.5;
  showTip(toy);
  placeTip(toy);
}

const HOLD_MS = 220;

// Fingers scroll by default. A sideways swipe, or a short press, picks the toy up instead.
function grab() {
  held.grabbed = true;
  held.toy.dragged = true; // letting go of a held toy should not open it
  held.toy.link.setPointerCapture(held.id);
  activate(held.toy);
}

function bind(toy) {
  const { link } = toy;
  link.draggable = false;
  link.addEventListener('pointerenter', (e) => {
    if (e.pointerType === 'mouse' && !held && settled) activate(toy);
  });
  link.addEventListener('pointerleave', () => {
    if (!held && active === toy) activate(document.activeElement === link && link.matches(':focus-visible') ? toy : null);
  });
  link.addEventListener('focus', () => {
    if (link.matches(':focus-visible')) activate(toy);
  });
  link.addEventListener('blur', () => {
    if (active === toy && !held) activate(null);
  });

  link.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || held) return;
    const finger = e.pointerType === 'touch';
    if (!finger) activate(toy);
    toy.dragged = false;
    held = { toy, finger, id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, t: e.timeStamp, speed: 0, dragging: false, grabbed: false };
    if (finger) held.timer = setTimeout(grab, HOLD_MS);
  });
  link.addEventListener('pointermove', (e) => {
    if (held?.toy !== toy || held.id !== e.pointerId) return;
    if (!held.dragging) {
      const across = Math.abs(e.clientX - held.x0), along = Math.abs(e.clientY - held.y0);
      if (Math.hypot(across, along) < DRAG_SLOP) return;
      clearTimeout(held.timer);
      if (held.finger && !held.grabbed) {
        if (along > across) return; // the browser is about to scroll
        grab();
      }
      held.dragging = true;
      toy.dragged = true;
      link.setPointerCapture(e.pointerId);
      link.classList.add('held');
      hideTip();
    }
    const dx = e.clientX - held.x, dy = e.clientY - held.y;
    const dt = Math.max(4, e.timeStamp - held.t) / 1000;
    const turn = -dx * (0.034 / view.unit);
    toy.yaw += turn;
    toy.pitch = Math.max(-0.8, Math.min(0.8, toy.pitch - dy * (0.02 / view.unit)));
    held.speed += (turn / dt - held.speed) * 0.45;
    const pull = (v) => 26 * Math.tanh(v / 160);
    toy.pullX = pull(e.clientX - held.x0);
    toy.pullY = pull(e.clientY - held.y0);
    held.x = e.clientX;
    held.y = e.clientY;
    held.t = e.timeStamp;
  });
  const release = (e) => {
    if (held?.toy !== toy || held.id !== e.pointerId) return;
    const { dragging, speed, t } = held;
    clearTimeout(held.timer);
    held = null;
    link.classList.remove('held');
    if (dragging) {
      const fling = e.timeStamp - t < 90 ? Math.max(-22, Math.min(22, speed)) : 0;
      toy.vYaw = fling;
      toy.vPitch = 0;
      if (Math.abs(fling) > 1) toy.dir = Math.sign(fling);
    }
    const over = e.pointerType === 'mouse' && document.elementFromPoint(e.clientX, e.clientY)?.closest('.toy') === link;
    if (over) {
      activate(toy);
      showTip(toy);
    } else activate(null);
  };
  link.addEventListener('pointerup', release);
  link.addEventListener('pointercancel', release);
  link.addEventListener('touchmove', (e) => {
    if (held?.grabbed && e.cancelable) e.preventDefault(); // a held toy moves, the page does not
  }, { passive: false });
  // The browser follows the link itself; a drag just cancels that one click.
  link.addEventListener('click', (e) => {
    if (toy.dragged && e.detail !== 0) e.preventDefault();
    toy.dragged = false;
  });
  link.addEventListener('dragstart', (e) => e.preventDefault());
  link.addEventListener('contextmenu', (e) => {
    if (held) e.preventDefault();
  });
  link.addEventListener('keydown', (e) => {
    const way = { ArrowLeft: 1, ArrowRight: -1 }[e.key];
    if (!way) return;
    e.preventDefault();
    toy.dir = way;
    toy.vYaw = way * 5;
  });
}

/* ---------- Chrome ---------- */

// Every wallpaper and the color it lends the browser's own chrome: --wall-base in styles.css.
// The script in index.html's head picks one of these before first paint.
const THEME = {
  lace: '#2a60c6', teal: '#409597', sky: '#86bff1', meadow: '#54a340',
  gingham: '#f7c492', damask: '#9c88ca', midnight: '#344086', parquet: '#daa050',
  sakura: '#d88ea6', terracotta: '#ce7052', seigaiha: '#7386ce', circuit: '#8eb09a',
};

function setWall(name) {
  root.dataset.wall = name;
  document.querySelector('meta[name="theme-color"]').content = THEME[name];
  for (const b of document.querySelectorAll('.swatch')) b.setAttribute('aria-pressed', String(b.dataset.wall === name));
  try {
    sessionStorage.setItem('toys-wall', name); // so a reload brings a different one
  } catch {}
}

for (const b of document.querySelectorAll('.swatch')) {
  b.addEventListener('click', () => setWall(b.dataset.wall));
}

document.getElementById('shuffle').addEventListener('click', () => {
  const others = Object.keys(THEME).filter((name) => name !== root.dataset.wall);
  setWall(others[Math.floor(Math.random() * others.length)]);
});

function setPaused(on) {
  paused = on;
  spinButton.setAttribute('aria-pressed', String(on));
  spinButton.title = on ? 'Spin the toys' : 'Pause the toys';
}
spinButton.addEventListener('click', () => setPaused(!paused));
calm.addEventListener('change', () => setPaused(calm.matches));

/* ---------- Start ---------- */

async function start() {
  setWall(root.dataset.wall);
  setPaused(paused);
  const response = await fetch(`${SPRITES}toys.json`);
  if (!response.ok) throw new Error(`toys.json: ${response.status}`);
  const manifest = await response.json();
  for (const toy of toys) prepare(toy, manifest[toy.id]);
  const touch = () => root.classList.toggle('touch', noHover.matches);
  touch();
  root.classList.add('live');
  peek.classList.add('on'); // still empty: measure the window's own frame, once
  peekFrame = { w: peek.offsetWidth, h: peek.offsetHeight };
  peek.classList.remove('on');
  for (const { link, shot } of toys) if (shot?.alt) link.setAttribute('aria-description', `Preview: ${shot.alt}`);
  layout();
  toys.forEach(bind);
  noHover.addEventListener('change', () => { touch(); layout(); });
  window.addEventListener('resize', resize);
  window.addEventListener('scroll', () => {
    view.top = window.scrollY;
    scrolledAt = performance.now();
    settled = false;
  }, { passive: true });
  loadShelf(manifest);
  requestAnimationFrame(tick);
}

// If the manifest fails to load, the page stays a plain list of links.
start().catch((err) => console.error(err));
