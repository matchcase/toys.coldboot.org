// Renders one toy (opaque stack + optional glass stack) into a 1x art-pixel stage.
// DOM-free on purpose: the site and the sprite check sheet share this exact code path.
import { createStage, decodeStripVolume, drawVolumeInverse, makeLight, packRgba } from './stack-runtime.js';

export const STAGE = 112;
// Camera elevation of 30 degrees: squash = sin(e), lift = cos(e).
export const SQUASH = 0.5;
export const LIFT = Math.sqrt(1 - SQUASH * SQUASH);

const KEY_LIGHT = [-0.56, 0.4, 0.73];
const INK = packRgba(16, 20, 46);
const HALO = packRgba(255, 255, 255);

export function createToyStage() {
  return { solid: createStage(STAGE, STAGE), glass: createStage(STAGE, STAGE) };
}

// A sheet holds three stacked rows of the same strip: albedo, normals, material/emissive.
export function decodeToySheet(image, meta) {
  const { w, l, h, name } = meta;
  if (image.width % h !== 0 || image.width / h !== w || image.height !== l * 3) {
    throw new Error(`${name}: sheet is ${image.width}x${image.height}, expected ${w * h}x${l * 3} for ${h} slices`);
  }
  const rowBytes = image.width * l * 4;
  const row = (i) => ({ width: image.width, height: l, data: image.data.subarray(rowBytes * i, rowBytes * (i + 1)) });
  const emissive = row(2);
  // Material row: R = material id * 85, B = 255 where emissive.
  const glow = new Uint8ClampedArray(rowBytes);
  for (let i = 0; i < rowBytes; i += 4) glow[i + 3] = emissive.data[i + 2] > 127 ? 255 : 0;
  return decodeStripVolume(row(0), meta, {
    normals: row(1),
    materials: emissive,
    emissive: { width: image.width, height: l, data: glow },
  });
}

// yaw spins about the toy's own axis; pitch/roll then tilt it in world space.
function orient(yaw, pitch, roll) {
  const cz = Math.cos(yaw), sz = Math.sin(yaw);
  const cy = Math.cos(roll), sy = Math.sin(roll);
  const cx = Math.cos(pitch), sx = Math.sin(pitch);
  const a = [cy * cz, -cy * sz, sy, sz, cz, 0, -sy * cz, sy * sz, cy];
  return [
    a[0], a[1], a[2],
    cx * a[3] - sx * a[6], cx * a[4] - sx * a[7], cx * a[5] - sx * a[8],
    sx * a[3] + cx * a[6], sx * a[4] + cx * a[7], sx * a[5] + cx * a[8],
  ];
}

function drawPart(stage, vol, M, light) {
  const [px, py, pz] = vol.pivot;
  drawVolumeInverse(stage, vol, {
    M,
    bx: -(M[0] * px + M[1] * py + M[2] * pz),
    by: -(M[3] * px + M[4] * py + M[5] * pz),
    bz: -(M[6] * px + M[7] * py + M[8] * pz),
  }, { originX: (STAGE - 1) * 0.5, originY: (STAGE - 1) * 0.5, squash: SQUASH, lift: LIFT, light });
}

const mixPx = (a, b, k) => packRgba(
  (a & 255) + ((b & 255) - (a & 255)) * k,
  (a >>> 8 & 255) + ((b >>> 8 & 255) - (a >>> 8 & 255)) * k,
  (a >>> 16 & 255) + ((b >>> 16 & 255) - (a >>> 16 & 255)) * k,
);

function compositeGlass(solid, glass) {
  const { buf32, zBuf, idBuf } = solid;
  for (let i = 0; i < buf32.length; i++) {
    if (!glass.idBuf[i] || glass.zBuf[i] <= zBuf[i]) continue;
    const g = glass.buf32[i];
    const glint = glass.emiBuf[i] !== 0;
    if (idBuf[i]) {
      buf32[i] = mixPx(buf32[i], g, glint ? 0.75 : 0.2);
    } else {
      buf32[i] = ((g & 0xffffff) | (glint ? 225 : 120) << 24) >>> 0;
      idBuf[i] = glass.idBuf[i];
      zBuf[i] = glass.zBuf[i];
    }
  }
}

// Contact lines where one part passes in front of another, then one outline around the stack.
function ink(stage, halo) {
  const { aw, ah, buf32, zBuf, idBuf } = stage;
  for (let y = 1; y < ah - 1; y++) {
    for (let x = 1; x < aw - 1; x++) {
      const i = y * aw + x;
      if (idBuf[i]) {
        if (stage.emiBuf[i]) continue;
        const near = Math.max(
          idBuf[i - 1] ? zBuf[i - 1] : -1e9, idBuf[i + 1] ? zBuf[i + 1] : -1e9,
          idBuf[i + aw] ? zBuf[i + aw] : -1e9, idBuf[i - aw] ? zBuf[i - aw] : -1e9,
        );
        if (near - zBuf[i] > 5) buf32[i] = ((mixPx(buf32[i], INK, 0.42) & 0xffffff) | (buf32[i] & 0xff000000)) >>> 0;
      } else if (idBuf[i - 1] || idBuf[i + 1] || idBuf[i - aw] || idBuf[i + aw]) {
        buf32[i] = INK;
      }
    }
  }
  if (!halo) return;
  for (let y = 1; y < ah - 1; y++) {
    for (let x = 1; x < aw - 1; x++) {
      const i = y * aw + x;
      if (buf32[i] === 0 && (buf32[i - 1] === INK || buf32[i + 1] === INK || buf32[i - aw] === INK || buf32[i + aw] === INK)) {
        buf32[i] = HALO;
      }
    }
  }
}

const lights = new Map();
function lightFor(level) {
  let light = lights.get(level);
  if (!light) lights.set(level, light = makeLight(KEY_LIGHT, SQUASH, { emissiveBoost: level }));
  return light;
}

export function renderToy(stage, toy, { yaw = 0, pitch = 0, roll = 0, glow = 1, halo = false } = {}) {
  const M = orient(yaw, pitch, roll);
  const light = lightFor(Math.round(glow * 20) / 20);
  stage.solid.clearFull(0);
  drawPart(stage.solid, toy.body, M, light);
  if (toy.glass) {
    stage.glass.clearFull(0);
    drawPart(stage.glass, toy.glass, M, light);
    compositeGlass(stage.solid, stage.glass);
  }
  ink(stage.solid, halo);
  return stage.solid.buf32;
}

// Screen offset (in art pixels, from the toy centre) of a point given in voxel space.
export function projectPoint(toy, [x, y, z], yaw, pitch, roll) {
  const M = orient(yaw, pitch, roll);
  const [px, py, pz] = toy.body.pivot;
  const dx = x - px, dy = y - py, dz = z - pz;
  const wx = M[0] * dx + M[1] * dy + M[2] * dz;
  const wy = M[3] * dx + M[4] * dy + M[5] * dz;
  const wz = M[6] * dx + M[7] * dy + M[8] * dz;
  return [wx, wy * SQUASH - wz * LIFT];
}
