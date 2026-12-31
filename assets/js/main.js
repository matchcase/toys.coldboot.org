import { createToyStage, decodeToySheet, projectPoint, renderToy, LIFT, SQUASH, STAGE } from './toy-renderer.js';

const TAU = Math.PI * 2;
const SPRITES = 'assets/sprites/';
const SHADOW_W = 88;
const SHADOW_H = 44;
const DRAG_SLOP = 6;
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

// Art pixels one toy needs, including room to bob and its shadow.
const NEED_W = 72;
const NEED_H = 75;

// Where steam and smoke leave each toy, in sculpting space (see build_sprites.py).
const VENTS = {
  'perpetual-stew': { at: [[27, 30, 44], [38, 34, 44], [31, 40, 44]], every: 0.55, size: 4.4, tone: ['#fffaf0', '#dcd3e4'] },
  buildq: { at: [[31.5, 50, 52]], every: 0.7, size: 5, tone: ['#f4f4fa', '#b9bdd4'] },
};

const root = document.documentElement;
const canvas = document.getElementById('stage');
const ctx = canvas.getContext('2d');
const tip = document.getElementById('tip');
const spinButton = document.getElementById('spin');
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const noHover = matchMedia('(hover: none)');

const toys = [...document.querySelectorAll('.toy')].map((link, index) => ({
  link,
  index,
  id: link.dataset.toy,
  name: link.querySelector('.toy-name').textContent,
  about: link.querySelector('.toy-about').textContent,
  opens: link.dataset.opens,
}));

let view = { w: 0, h: 0, dpr: 1, scale: 3, unit: 3 };
let paused = calm.matches;
let energy = paused ? 0 : 1; // eases idle motion in and out when paused
let active = null; // hovered, focused or held toy
let held = null;
let clock = 0;
let puffs = [];
let redraw = true;
let tipBox = { w: 0, h: 0 };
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

async function loadToy(toy, manifest) {
  const meta = manifest[toy.id];
  const [body, glass] = await Promise.all([
    loadImageData(`${SPRITES}${meta.body.name}.png`),
    meta.glass ? loadImageData(`${SPRITES}${meta.glass.name}.png`) : null,
  ]);
  toy.body = decodeToySheet(body, meta.body);
  toy.glass = glass && decodeToySheet(glass, meta.glass);
  toy.origin = meta.body.origin;
  toy.foot = softFootprint(toy.body);
  toy.half = meta.body.h * 0.5 * LIFT;
  toy.sprite = makeCanvas(STAGE, STAGE);
  toy.spriteCtx = toy.sprite.getContext('2d');
  toy.pixels = new ImageData(STAGE, STAGE);
  toy.shade = makeCanvas(SHADOW_W, SHADOW_H);
  toy.shadeCtx = toy.shade.getContext('2d');
  toy.shadePixels = new ImageData(SHADOW_W, SHADOW_H);
  const i = toy.index;
  Object.assign(toy, {
    phase: i * 2.399,
    dir: i % 2 ? -1 : 1,
    yaw: (i % 2 ? 1 : -1) * (0.75 + (i % 3) * 0.12),
    vYaw: 0,
    pitch: 0,
    vPitch: 0,
    roll: 0,
    lift: calm.matches ? 0 : 46 + i * 7,
    vLift: 0,
    pullX: 0,
    pullY: 0,
    nextPuff: i * 0.3,
    x: 0,
    y: 0,
  });
}

/* ---------- Layout ---------- */

// Pick the row pattern that allows the largest whole-number pixel scale.
const PATTERNS = [[5, 5], [3, 4, 3], [4, 3, 3], [3, 2, 3, 2], [2, 2, 2, 2, 2]];

function layout() {
  const w = root.clientWidth;
  const h = window.innerHeight;
  const dpr = window.devicePixelRatio || 1;
  const small = w <= 640;
  const short = h <= 480; // phone on its side: the tray moves up beside the title
  const touch = root.classList.contains('touch');
  const label = touch ? (small || short ? 11 : 24) : 0;
  const box = { top: small ? 34 : 52, bottom: !short && (small || touch) ? 52 : 16 };
  const needH = NEED_H + (short ? 5 : 0);

  let best = null;
  for (const rows of PATTERNS) {
    const cw = w / Math.max(...rows);
    const ch = (h - box.top - box.bottom) / rows.length;
    const fitW = (cw * dpr) / NEED_W;
    const fitH = ((ch - label) * dpr) / needH;
    const fit = Math.min(fitW, fitH);
    // Shadows may tuck under the next row a little if that buys a whole extra pixel of scale.
    const scale = Math.max(1, Math.min(Math.floor(fitW + 0.02), Math.floor(fitH + (short ? 0 : 0.14))));
    if (!best || scale > best.scale || (scale === best.scale && fit > best.fit + 0.15)) best = { rows, cw, ch, fit, scale };
  }

  view = { w, h, dpr, scale: best.scale, unit: best.scale / dpr };
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  canvas.style.width = `${canvas.width / dpr}px`;
  canvas.style.height = `${canvas.height / dpr}px`;
  ctx.imageSmoothingEnabled = false;
  redraw = true;

  let n = 0;
  best.rows.forEach((count, r) => {
    const cw = w / count;
    const spareY = Math.max(0, best.ch - NEED_H * view.unit - label);
    for (let c = 0; c < count; c++) {
      const toy = toys[n++];
      // Neighbours sit at staggered heights, so the shelf never reads as a grid.
      const down = (c + (count % 2 ? r : 0)) % 2 ? 1 : -1;
      const stagger = count === 2 ? (c ? -1 : 1) * Math.min(13, box.top * 0.4) : down * Math.min(spareY * 0.36, 44);
      toy.homeX = cw * (c + 0.5);
      toy.homeY = box.top + best.ch * (r + 0.5) - 5 * view.unit - label * 0.5 + stagger;
      const span = Math.min(NEED_W * view.unit, cw);
      toy.boxW = span * 0.9;
      toy.boxH = (toy.half * 2 + 30) * view.unit;
      toy.link.style.width = `${Math.round(toy.boxW)}px`;
      toy.link.style.height = `${Math.round(toy.boxH)}px`;
      toy.driftX = Math.max(0, Math.min(6, (cw - NEED_W * view.unit) * 0.25));
    }
  });
  if (active) showTip(active);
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

const puffCache = new Map();
function puffSprite(radius, tone) {
  const key = radius + tone[0];
  let c = puffCache.get(key);
  if (c) return c;
  const n = radius * 2 + 3;
  c = makeCanvas(n, n);
  const g = c.getContext('2d');
  const mid = (n - 1) / 2;
  const reach = radius + 0.35;
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const d = Math.hypot(x - mid, y - mid);
      if (d > reach) continue;
      g.fillStyle = x - mid + (y - mid) > radius * 0.7 ? tone[1] : tone[0];
      g.fillRect(x, y, 1, 1);
    }
  }
  puffCache.set(key, c);
  return c;
}

const snap = (v) => Math.round(v * view.dpr);

function draw() {
  const S = view.scale;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const order = [...toys].sort((a, b) => (a === active) - (b === active) || a.homeY - b.homeY);
  for (const toy of order) {
    const sx = snap(toy.homeX + toy.sway + 3 * view.unit) - (SHADOW_W * S >> 1);
    const sy = snap(toy.homeY + (toy.half + 11) * view.unit) - (SHADOW_H * S >> 1);
    ctx.drawImage(toy.shade, sx, sy, SHADOW_W * S, SHADOW_H * S);
  }
  for (const toy of order) {
    ctx.drawImage(toy.sprite, snap(toy.x) - (STAGE * S >> 1), snap(toy.y) - (STAGE * S >> 1), STAGE * S, STAGE * S);
    for (const p of puffs) {
      if (p.toy !== toy) continue;
      const k = p.age / p.life;
      const r = Math.round(p.size * Math.sin(Math.PI * Math.min(1, k * 0.9 + 0.1)));
      if (r < 2) continue;
      const c = puffSprite(r, p.tone);
      ctx.drawImage(c, snap(p.x) - (c.width * S >> 1), snap(p.y) - (c.height * S >> 1), c.width * S, c.height * S);
    }
  }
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

  toy.link.style.transform = `translate(${Math.round(toy.x - toy.boxW / 2)}px, ${Math.round(toy.y - toy.boxH / 2)}px)`;
}

function stepPuffs(dt) {
  for (const toy of toys) {
    const vent = VENTS[toy.id];
    if (!vent || energy < 0.5) continue;
    toy.nextPuff -= dt * (toy === active ? 1.8 : 1);
    if (toy.nextPuff > 0) continue;
    toy.nextPuff = vent.every * (0.75 + Math.random() * 0.5);
    const at = vent.at[Math.floor(Math.random() * vent.at.length)];
    const local = at.map((v, i) => v - toy.origin[i]);
    const [dx, dy] = projectPoint(toy, local, toy.yaw, toy.pitch, toy.roll);
    puffs.push({
      toy, tone: vent.tone, size: vent.size * (0.7 + Math.random() * 0.4), age: 0, life: 1.7 + Math.random() * 0.6,
      x: toy.x + dx * view.unit, y: toy.y + dy * view.unit, wobble: Math.random() * TAU,
    });
  }
  for (const p of puffs) {
    p.age += dt;
    p.y -= 11 * view.unit * dt;
    p.x += (Math.sin(p.wobble + p.age * 2.4) * 3 + 2) * view.unit * dt;
  }
  puffs = puffs.filter((p) => p.age < p.life);
}

let last = 0;
let frame = 0;
function tick(now) {
  requestAnimationFrame(tick);
  const dt = Math.min(0.04, (now - last) / 1000 || 0.016);
  last = now;
  frame++;
  energy += ((paused ? 0 : 1) - energy) * damp(4, dt);
  if (energy < 0.002) energy = 0;
  clock += dt * energy;
  let moved = puffs.length > 0;
  for (const toy of toys) {
    step(toy, dt);
    const pose = [toy.yaw, toy.pitch, toy.roll, toy.lift, toy.pullX, toy.pullY, energy, toy === active, view.scale];
    if (energy > 0 || !toy.pose || pose.some((v, i) => Math.abs(v - toy.pose[i]) > 1e-4)) toy.stale = 2;
    else if (toy.stale > 0) toy.stale--;
    if (!toy.stale) continue;
    moved = true;
    toy.pose = pose;
    // Position moves every frame; turning redraws on alternate frames unless you are holding it.
    if (toy === active || (frame + toy.index) % 2 === 0) {
      renderSprite(toy);
      renderShadow(toy, toy.height);
    }
  }
  stepPuffs(dt);
  // A paused shelf costs nothing: no redraw until something changes.
  if (moved || redraw) draw();
  redraw = false;
  if (active) placeTip(active);
}

/* ---------- Tooltip ---------- */

function showTip(toy) {
  tip.querySelector('strong').textContent = toy.name;
  tip.querySelector('p').textContent = toy.about;
  tip.querySelector('small').textContent = `${noHover.matches ? 'Tap' : 'Click'} for ${toy.opens} · drag to spin`;
  tip.classList.add('on');
  tipBox = { w: tip.offsetWidth, h: tip.offsetHeight };
}

function placeTip(toy) {
  const reach = (toy.half + 14) * view.unit;
  let y = toy.homeY - 8 * view.unit - reach - tipBox.h;
  if (y < 8) y = toy.homeY + reach + 8 * view.unit;
  y = Math.min(y, view.h - tipBox.h - 8);
  const x = Math.max(8, Math.min(view.w - tipBox.w - 8, toy.homeX - tipBox.w / 2));
  tip.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
}

/* ---------- Input ---------- */

function activate(toy) {
  if (active === toy) return;
  if (active) active.link.style.zIndex = '';
  active = toy;
  if (!toy) {
    tip.classList.remove('on');
    return;
  }
  toy.link.style.zIndex = '20';
  if (!calm.matches && !held) toy.vYaw += toy.dir * 5.5;
  showTip(toy);
  placeTip(toy);
}

function bind(toy) {
  const { link } = toy;
  link.draggable = false;
  link.addEventListener('pointerenter', (e) => {
    if (e.pointerType === 'mouse' && !held) activate(toy);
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
    activate(toy);
    toy.dragged = false;
    held = { toy, id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY, t: e.timeStamp, speed: 0, dragging: false };
  });
  link.addEventListener('pointermove', (e) => {
    if (held?.toy !== toy || held.id !== e.pointerId) return;
    if (!held.dragging) {
      if (Math.hypot(e.clientX - held.x0, e.clientY - held.y0) < DRAG_SLOP) return;
      held.dragging = true;
      toy.dragged = true;
      link.setPointerCapture(e.pointerId);
      link.classList.add('held');
      tip.classList.remove('on');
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
    held = null;
    link.classList.remove('held');
    if (dragging) {
      const fling = e.timeStamp - t < 90 ? Math.max(-22, Math.min(22, speed)) : 0;
      toy.vYaw = fling;
      toy.vPitch = 0;
      if (Math.abs(fling) > 1) toy.dir = Math.sign(fling);
    }
    const over = e.pointerType === 'mouse' && document.elementFromPoint(e.clientX, e.clientY)?.closest('.toy') === link;
    if (over) tip.classList.add('on');
    else activate(null);
  };
  link.addEventListener('pointerup', release);
  link.addEventListener('pointercancel', release);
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

const THEME = { lace: '#2a60c6', teal: '#409597', sky: '#86bff1', meadow: '#54a340' };

function setWall(name) {
  root.dataset.wall = name;
  document.querySelector('meta[name="theme-color"]').content = THEME[name];
  for (const b of document.querySelectorAll('.swatch')) b.setAttribute('aria-pressed', String(b.dataset.wall === name));
}

for (const b of document.querySelectorAll('.swatch')) {
  b.addEventListener('click', () => {
    setWall(b.dataset.wall);
    try {
      localStorage.setItem('toys-wall', b.dataset.wall);
    } catch {}
  });
}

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
  await Promise.all(toys.map((toy) => loadToy(toy, manifest)));
  const touch = () => root.classList.toggle('touch', noHover.matches);
  touch();
  root.classList.add('live');
  layout();
  toys.forEach(bind);
  noHover.addEventListener('change', () => { touch(); layout(); });
  window.addEventListener('resize', layout);
  requestAnimationFrame(tick);
}

// If anything fails to load, the page stays a plain list of links.
start().catch((err) => console.error(err));
