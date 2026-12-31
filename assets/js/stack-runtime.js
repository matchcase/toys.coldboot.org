// Watertight inverse-mapped sprite-stack rasterizer.
// Turns a horizontal slice strip into a depth-buffered 1x art-pixel sprite at any 3D angle.

var MAT_MATTE = 0;
var MAT_SATIN = 1;
var MAT_CHROME = 2;
var MAT_GLASS = 3;

var clamp = (x, lo = 0, hi = 1) => x < lo ? lo : x > hi ? hi : x;

var packRgba = (r, g, b, a = 255) => ((a & 255) << 24 | (b & 255) << 16 | (g & 255) << 8 | r & 255) >>> 0;

function createStage(aw, ah) {
  if (!Number.isInteger(aw) || !Number.isInteger(ah) || aw < 0 || ah < 0) {
    throw new RangeError(`Stage dimensions must be non-negative integers, got ${aw}x${ah}`);
  }
  const n = aw * ah;
  const buf32 = new Uint32Array(n);
  const zBuf = new Float32Array(n);
  const idBuf = new Uint16Array(n);
  const shBuf = new Uint8Array(n);
  const emiBuf = new Uint8Array(n);
  const stage = {
    aw,
    ah,
    buf32,
    zBuf,
    idBuf,
    shBuf,
    emiBuf,
    dirtyX0: 0,
    dirtyY0: 0,
    dirtyX1: aw - 1,
    dirtyY1: ah - 1,
    _dirtyAll: true,
    markDirty(x0, y0, x1, y1) {
      if (!(x0 <= x1 && y0 <= y1 && x1 >= 0 && y1 >= 0 && x0 < aw && y0 < ah)) return;
      const ix0 = Math.floor(x0), iy0 = Math.floor(y0);
      const ix1 = Math.ceil(x1), iy1 = Math.ceil(y1);
      if (ix0 < stage.dirtyX0) stage.dirtyX0 = ix0 < 0 ? 0 : ix0;
      if (iy0 < stage.dirtyY0) stage.dirtyY0 = iy0 < 0 ? 0 : iy0;
      if (ix1 > stage.dirtyX1) stage.dirtyX1 = ix1 >= aw ? aw - 1 : ix1;
      if (iy1 > stage.dirtyY1) stage.dirtyY1 = iy1 >= ah ? ah - 1 : iy1;
    },
    clear(bgCol = packRgba(255, 255, 255)) {
      buf32.fill(bgCol);
      const dw = stage.dirtyX1 - stage.dirtyX0 + 1;
      const dh = stage.dirtyY1 - stage.dirtyY0 + 1;
      if (stage._dirtyAll || dw > 0 && dh > 0 && dw * dh > n * 0.25) {
        zBuf.fill(-1e9);
        idBuf.fill(0);
        shBuf.fill(0);
        emiBuf.fill(0);
      } else if (dw > 0 && dh > 0) {
        const x0 = stage.dirtyX0, x1 = stage.dirtyX1 + 1;
        for (let y = stage.dirtyY0; y <= stage.dirtyY1; y++) {
          const r = y * aw;
          zBuf.fill(-1e9, r + x0, r + x1);
          idBuf.fill(0, r + x0, r + x1);
          shBuf.fill(0, r + x0, r + x1);
          emiBuf.fill(0, r + x0, r + x1);
        }
      }
      stage.dirtyX0 = aw;
      stage.dirtyY0 = ah;
      stage.dirtyX1 = -1;
      stage.dirtyY1 = -1;
      stage._dirtyAll = false;
    },
    clearFull(bgCol = 0) {
      buf32.fill(bgCol);
      zBuf.fill(-1e9);
      idBuf.fill(0);
      shBuf.fill(0);
      emiBuf.fill(0);
      stage.dirtyX0 = aw;
      stage.dirtyY0 = ah;
      stage.dirtyX1 = -1;
      stage.dirtyY1 = -1;
      stage._dirtyAll = false;
    },
    setPixel(x, y, col, depth, rawId = 0, emissive = 0) {
      const ix = x | 0, iy = y | 0;
      if (ix < 0 || ix >= aw || iy < 0 || iy >= ah) return false;
      const i = iy * aw + ix;
      if (!(depth > zBuf[i])) return false;
      zBuf[i] = depth;
      buf32[i] = col >>> 0;
      idBuf[i] = rawId;
      emiBuf[i] = emissive ? 1 : 0;
      if (ix < stage.dirtyX0) stage.dirtyX0 = ix;
      if (ix > stage.dirtyX1) stage.dirtyX1 = ix;
      if (iy < stage.dirtyY0) stage.dirtyY0 = iy;
      if (iy > stage.dirtyY1) stage.dirtyY1 = iy;
      return true;
    },
    pick(x, y) {
      const ix = Math.floor(x), iy = Math.floor(y);
      if (ix < 0 || ix >= aw || iy < 0 || iy >= ah) return null;
      const i = iy * aw + ix;
      const rawId = idBuf[i];
      if (rawId === 0) return null;
      return {
        partId: rawId >> 7,
        sliceId: rawId & 127,
        rawId,
        depth: zBuf[i],
        emissive: emiBuf[i] !== 0,
        x: ix,
        y: iy
      };
    }
  };
  return stage;
}


function decodeStripVolume(slices, meta, { normals = null, materials = null, emissive = null, yOffset = 0, isAtlas = false } = {}) {
  const { w, l, h } = meta;
  const label = meta.name || "part";
  if (!Number.isInteger(w) || !Number.isInteger(l) || !Number.isInteger(h) || w < 0 || l < 0 || h < 0) {
    throw new RangeError(`Invalid volume dimensions for ${label}: ${w}x${l}x${h}`);
  }
  if (!Number.isInteger(yOffset) || yOffset < 0) {
    throw new RangeError(`Invalid yOffset for ${label}: ${yOffset}`);
  }
  if (!isAtlas && yOffset === 0 && (slices.width !== w * h || slices.height !== l)) {
    throw new Error(`Strip mismatch for ${label}: got ${slices.width}x${slices.height}, expected ${w * h}x${l}`);
  }
  if (!(slices.width >= w * h) || !(yOffset + l <= slices.height)) {
    throw new Error(`Atlas row out of bounds for ${label}: need ${w * h}x(${yOffset}+${l}), atlas is ${slices.width}x${slices.height}`);
  }
  const n = w * l * h;
  const sw = slices.width;
  const minBytes = n > 0 ? (yOffset + l) * sw * 4 : 0;
  const maps = [
    [slices, "slices"],
    [normals, "normals"],
    [materials, "materials"],
    [emissive, "emissive"]
  ];
  for (const [img, tag] of maps) {
    if (!img) continue;
    if (img.width !== sw || !(img.height >= yOffset + l)) {
      throw new Error(`${tag} mismatch for ${label}: got ${img.width}x${img.height}`);
    }
    if (minBytes > 0 && !(img.data && img.data.length >= minBytes)) {
      throw new RangeError(`${tag} buffer too short for ${label}`);
    }
  }
  const sD = slices.data;
  const nD = normals ? normals.data : null;
  const mD = materials ? materials.data : null;
  const eD = emissive ? emissive.data : null;
  const strideZ = l * w;
  const sliceBounds = new Int16Array(h * 4);
  const sliceNonEmpty = new Uint8Array(h);
  const boundsXZ = new Int16Array(l * 4);
  const nonEmptyXZ = new Uint8Array(l);
  const boundsYZ = new Int16Array(w * 4);
  const nonEmptyYZ = new Uint8Array(w);
  for (let y = 0; y < l; y++) {
    const o = y * 4;
    boundsXZ[o] = w;
    boundsXZ[o + 1] = -1;
    boundsXZ[o + 2] = h;
    boundsXZ[o + 3] = -1;
  }
  for (let x = 0; x < w; x++) {
    const o = x * 4;
    boundsYZ[o] = l;
    boundsYZ[o + 1] = -1;
    boundsYZ[o + 2] = h;
    boundsYZ[o + 3] = -1;
  }
  let voxId = new Uint16Array(n);
  let cap = Math.min(n + 1, Math.max(256, (n >> 2) + 16));
  let vPalBuf = new Uint32Array(cap);
  let vNormBuf = nD ? new Int8Array(cap * 3) : null;
  let vMetaBuf = mD || eD ? new Uint8Array(cap) : null;
  const grow = () => {
    const nCap = Math.min(n + 1, cap * 2);
    const np = new Uint32Array(nCap);
    np.set(vPalBuf);
    vPalBuf = np;
    if (vNormBuf) {
      const nn = new Int8Array(nCap * 3);
      nn.set(vNormBuf);
      vNormBuf = nn;
    }
    if (vMetaBuf) {
      const nm = new Uint8Array(nCap);
      nm.set(vMetaBuf);
      vMetaBuf = nm;
    }
    cap = nCap;
  };
  const palMap = /* @__PURE__ */ new Map();
  const palList = [];
  let lastKey = -1, lastPid = 0;
  let nextId = 1;
  let hasSpec = false;
  let hasEmi = false;
  const nScale = 127 / 127.5;
  for (let z = 0; z < h; z++) {
    let x0 = w, x1 = -1, y0 = l, y1 = -1;
    const xOff = z * w, zB = z * strideZ;
    for (let y = 0; y < l; y++) {
      const rImg = (yOffset + y) * sw + xOff, rVol = zB + y * w;
      const xzO = y * 4;
      let rx0 = boundsXZ[xzO], rx1 = boundsXZ[xzO + 1];
      let rz0 = boundsXZ[xzO + 2], rz1 = boundsXZ[xzO + 3];
      for (let x = 0; x < w; x++) {
        const pi = (rImg + x) * 4;
        if (!(sD[pi + 3] > 127)) continue;
        if (nextId === 65535 && voxId instanceof Uint16Array) {
          const wide = new Int32Array(n);
          wide.set(voxId);
          voxId = wide;
        }
        if (nextId >= cap) grow();
        const sid = nextId++;
        voxId[rVol + x] = sid;
        const r8 = sD[pi], g8 = sD[pi + 1], b8 = sD[pi + 2];
        const key = r8 << 16 | g8 << 8 | b8;
        let pid;
        if (key === lastKey) {
          pid = lastPid;
        } else {
          const found = palMap.get(key);
          if (found === void 0) {
            pid = palList.length / 3;
            palMap.set(key, pid);
            palList.push(r8, g8, b8);
          } else {
            pid = found;
          }
          lastKey = key;
          lastPid = pid;
        }
        vPalBuf[sid] = pid;
        if (vNormBuf && nD) {
          const ni = sid * 3;
          vNormBuf[ni] = Math.round(nD[pi] * nScale - 127);
          vNormBuf[ni + 1] = Math.round(nD[pi + 1] * nScale - 127);
          vNormBuf[ni + 2] = Math.round(nD[pi + 2] * nScale - 127);
        }
        if (vMetaBuf) {
          const mv = mD ? mD[pi] < 43 ? 0 : mD[pi] < 128 ? 1 : mD[pi] < 213 ? 2 : 3 : 0;
          const ev = eD && eD[pi + 3] > 127 ? 1 : 0;
          if (mv > 0) hasSpec = true;
          if (ev) hasEmi = true;
          vMetaBuf[sid] = mv | ev << 2;
        }
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
        if (x < rx0) rx0 = x;
        if (x > rx1) rx1 = x;
        if (z < rz0) rz0 = z;
        if (z > rz1) rz1 = z;
        const yzO = x * 4;
        if (y < boundsYZ[yzO]) boundsYZ[yzO] = y;
        if (y > boundsYZ[yzO + 1]) boundsYZ[yzO + 1] = y;
        if (z < boundsYZ[yzO + 2]) boundsYZ[yzO + 2] = z;
        if (z > boundsYZ[yzO + 3]) boundsYZ[yzO + 3] = z;
      }
      boundsXZ[xzO] = rx0;
      boundsXZ[xzO + 1] = rx1;
      boundsXZ[xzO + 2] = rz0;
      boundsXZ[xzO + 3] = rz1;
    }
    const zO = z * 4;
    sliceBounds[zO] = x0;
    sliceBounds[zO + 1] = x1;
    sliceBounds[zO + 2] = y0;
    sliceBounds[zO + 3] = y1;
    sliceNonEmpty[z] = x1 >= x0 ? 1 : 0;
  }
  for (let y = 0; y < l; y++) nonEmptyXZ[y] = boundsXZ[y * 4 + 1] >= boundsXZ[y * 4] ? 1 : 0;
  for (let x = 0; x < w; x++) nonEmptyYZ[x] = boundsYZ[x * 4 + 1] >= boundsYZ[x * 4] ? 1 : 0;
  const occCount = nextId - 1;
  const palCount = palList.length / 3;
  const palRgb = new Uint8Array(palList);
  const vPal = palCount <= 255 ? new Uint8Array(nextId) : palCount <= 65535 ? new Uint16Array(nextId) : new Uint32Array(nextId);
  for (let i = 1; i < nextId; i++) vPal[i] = vPalBuf[i];
  const vNorm = vNormBuf ? vNormBuf.slice(0, nextId * 3) : null;
  const vMeta = vMetaBuf ? vMetaBuf.slice(0, nextId) : null;
  return attachLazyVolumeViews({
    name: meta.name || "part",
    w,
    l,
    h,
    strideZ,
    occCount,
    palCount,
    palRgb,
    offset: meta.offset ? [meta.offset[0], meta.offset[1], meta.offset[2]] : [0, 0, 0],
    pivot: meta.pivot ? [meta.pivot[0], meta.pivot[1], meta.pivot[2]] : [(w - 1) * 0.5, (l - 1) * 0.5, 0],
    voxId,
    vPal,
    vNorm,
    vMeta,
    hasSpec,
    hasEmi,
    sliceBounds,
    sliceNonEmpty,
    boundsXZ,
    nonEmptyXZ,
    boundsYZ,
    nonEmptyYZ,
    _celLut: null,
    _celAmb: NaN,
    _celEmi: NaN,
    _lazyOcc: null,
    _lazyRgb: null,
    _lazyNorm: null,
    _lazyMat: null,
    _lazyEmi: null,
    _lazySurf: null
  });
}
function attachLazyVolumeViews(raw) {
  const vol = raw;
  const { w, l, h, strideZ, voxId, vPal, vMeta, palRgb, sliceBounds, sliceNonEmpty } = vol;
  const n = w * l * h;
  Object.defineProperties(vol, {
    surf: {
      enumerable: true,
      configurable: true,
      get() {
        if (!vol._lazySurf) {
          const sxL = [], syL = [], szL = [], viL = [];
          for (let z = 0; z < h; z++) {
            if (!sliceNonEmpty[z]) continue;
            const zB = z * strideZ, zO = z * 4;
            const x0 = sliceBounds[zO], x1 = sliceBounds[zO + 1], y0 = sliceBounds[zO + 2], y1 = sliceBounds[zO + 3];
            for (let y = y0; y <= y1; y++) {
              const rVol = zB + y * w;
              for (let x = x0; x <= x1; x++) {
                const vi = rVol + x;
                if (!voxId[vi]) continue;
                if (x === 0 || x === w - 1 || y === 0 || y === l - 1 || z === 0 || z === h - 1 || !voxId[vi - 1] || !voxId[vi + 1] || !voxId[vi - w] || !voxId[vi + w] || !voxId[vi - strideZ] || !voxId[vi + strideZ]) {
                  sxL.push(x);
                  syL.push(y);
                  szL.push(z);
                  viL.push(vi);
                }
              }
            }
          }
          vol._lazySurf = { count: sxL.length, x: new Float32Array(sxL), y: new Float32Array(syL), z: new Float32Array(szL), vi: new Int32Array(viL) };
        }
        return vol._lazySurf;
      }
    },
    occ: {
      enumerable: true,
      configurable: true,
      get() {
        if (!vol._lazyOcc) {
          const out = new Uint8Array(n);
          for (let i = 0; i < n; i++) if (voxId[i]) out[i] = 1;
          vol._lazyOcc = out;
        }
        return vol._lazyOcc;
      }
    },
    rgb: {
      enumerable: true,
      configurable: true,
      get() {
        if (!vol._lazyRgb) {
          const out = new Uint8Array(n * 3);
          for (let i = 0; i < n; i++) {
            const sid = voxId[i];
            if (!sid) continue;
            const po = vPal[sid] * 3, ri = i * 3;
            out[ri] = palRgb[po];
            out[ri + 1] = palRgb[po + 1];
            out[ri + 2] = palRgb[po + 2];
          }
          vol._lazyRgb = out;
        }
        return vol._lazyRgb;
      }
    },
    norm: {
      enumerable: true,
      configurable: true,
      get() {
        if (!vol._lazyNorm) {
          const out = new Float32Array(n * 3);
          const vNorm = vol.vNorm;
          for (let i = 0; i < n; i++) {
            const sid = voxId[i];
            if (!sid) continue;
            const ri = i * 3;
            if (vNorm) {
              const ni = sid * 3;
              out[ri] = vNorm[ni] / 127;
              out[ri + 1] = vNorm[ni + 1] / 127;
              out[ri + 2] = vNorm[ni + 2] / 127;
            } else {
              out[ri + 2] = 1;
            }
          }
          vol._lazyNorm = out;
        }
        return vol._lazyNorm;
      }
    },
    mat: {
      enumerable: true,
      configurable: true,
      get() {
        if (!vol._lazyMat) {
          const out = new Uint8Array(n);
          if (vMeta) for (let i = 0; i < n; i++) {
            const sid = voxId[i];
            if (sid) out[i] = vMeta[sid] & 3;
          }
          vol._lazyMat = out;
        }
        return vol._lazyMat;
      }
    },
    emi: {
      enumerable: true,
      configurable: true,
      get() {
        if (!vol._lazyEmi) {
          const out = new Uint8Array(n);
          if (vMeta) for (let i = 0; i < n; i++) {
            const sid = voxId[i];
            if (sid) out[i] = vMeta[sid] >> 2 & 1;
          }
          vol._lazyEmi = out;
        }
        return vol._lazyEmi;
      }
    }
  });
  return vol;
}

// src/raster.ts
// [r, g, b multipliers, r, g, b lift] per light band, darkest first.
var CEL_RAMP = [
  [0.56, 0.6, 0.78, 0, 0, 8],
  [0.8, 0.82, 0.92, 0, 0, 4],
  [1, 1, 1, 0, 0, 0],
  [1.14, 1.11, 1.02, 12, 9, 3]
];
function buildCelLut(vol, amb, emiBoost) {
  const { palRgb, palCount } = vol;
  const lut = vol._celLut && vol._celLut.length === palCount * 5 ? vol._celLut : new Uint32Array(palCount * 5);
  // Hue-shifted cel ramp: cool deep shadow -> cool half-tone -> true mid -> warm highlight.
  for (let p = 0; p < palCount; p++) {
    const o = p * 5;
    for (let b = 0; b < 4; b++) {
      const k = CEL_RAMP[b];
      lut[o + b] = packRgba(
        clamp(Math.round(palRgb[p * 3] * k[0] * amb + k[3]), 0, 255),
        clamp(Math.round(palRgb[p * 3 + 1] * k[1] * amb + k[4]), 0, 255),
        clamp(Math.round(palRgb[p * 3 + 2] * k[2] * amb + k[5]), 0, 255)
      );
    }
    lut[o + 4] = packRgba(
      Math.min(255, Math.round(palRgb[p * 3] * emiBoost)),
      Math.min(255, Math.round(palRgb[p * 3 + 1] * emiBoost)),
      Math.min(255, Math.round(palRgb[p * 3 + 2] * emiBoost))
    );
  }
  vol._celLut = lut;
  vol._celAmb = amb;
  vol._celEmi = emiBoost;
  return lut;
}
function defaultShadeVoxel(r8, g8, b8, wnx, wny, wnz, matId, isEmi, light) {
  if (isEmi) {
    const boost = light.emissiveBoost ?? 1.12;
    return packRgba(
      Math.min(255, Math.round(r8 * boost + 16)),
      Math.min(255, Math.round(g8 * boost + 12)),
      Math.min(255, Math.round(b8 * boost + 8))
    );
  }
  const ndl = clamp(wnx * light.lx + wny * light.ly + wnz * light.lz, -1, 1);
  const amb = light.ambient ?? 1;
  const cel = (ndl > 0.52 ? 1.14 : ndl > 0.12 ? 1.01 : ndl > -0.34 ? 0.87 : 0.73) * amb;
  const ndh = clamp(wnx * light.hx + wny * light.hy + wnz * light.hz, 0, 1);
  let spec = 0;
  if (matId === MAT_SATIN && ndh > 0.85) spec = 18;
  else if (matId === MAT_CHROME && ndh > 0.8) spec = ndh > 0.9 ? 50 : 22;
  else if (matId === MAT_GLASS && ndh > 0.88) spec = 48;
  return packRgba(
    clamp(Math.round(r8 * cel + spec), 0, 255),
    clamp(Math.round(g8 * cel + spec * 0.98), 0, 255),
    clamp(Math.round(b8 * cel + spec * 1.02), 0, 255)
  );
}
function makeLight(keyDir = [-0.52, -0.4, 0.75], squash = 0.68, { ambient = 1, emissiveBoost = 1.12 } = {}) {
  const elev = Math.asin(clamp(squash, 0.2, 1));
  const sinE = Math.sin(elev), cosE = Math.cos(elev);
  const kl = Math.hypot(keyDir[0], keyDir[1], keyDir[2]) || 1;
  const lx = keyDir[0] / kl, ly = keyDir[1] / kl, lz = keyDir[2] / kl;
  const hx0 = lx, hy0 = ly + cosE, hz0 = lz + sinE;
  const hl = Math.hypot(hx0, hy0, hz0) || 1;
  return { lx, ly, lz, hx: hx0 / hl, hy: hy0 / hl, hz: hz0 / hl, sinE, cosE, ambient, emissiveBoost };
}
function rasterSlicePlane(stage, vol, M, bx, by, bz, partId, originX, originY, squash, lift, light, shadeFn, uCol, vCol, sCol, sLen, sStep, strideU, strideV, strideS, boundsArr, nonEmptyArr, isSpread, spreadZ0, sliceSpread, hasSway, swayX, swayY, swayPow) {
  const { aw, ah, buf32, zBuf, idBuf, emiBuf } = stage;
  const { voxId, vPal, vNorm, vMeta, palRgb, hasSpec, hasEmi } = vol;
  const { sinE, cosE } = light;
  const A11 = M[uCol], A12 = M[vCol];
  const A21 = M[3 + uCol] * squash - M[6 + uCol] * lift;
  const A22 = M[3 + vCol] * squash - M[6 + vCol] * lift;
  const det = A11 * A22 - A12 * A21;
  if (Math.abs(det) < 0.08) return;
  const invDet = 1 / det;
  const duDx = A22 * invDet, duDy = -A12 * invDet;
  const dvDx = -A21 * invDet, dvDy = A11 * invDet;
  const ddDu = M[3 + uCol] * cosE + M[6 + uCol] * sinE;
  const ddDv = M[3 + vCol] * cosE + M[6 + vCol] * sinE;
  const ddDx = ddDu * duDx + ddDv * dvDx;
  const ddDy = ddDu * duDy + ddDv * dvDy;
  const ddDs = M[3 + sCol] * cosE + M[6 + sCol] * sinE;
  const duDxFp = Math.round(duDx * 65536);
  const dvDxFp = Math.round(dvDx * 65536);
  const steps = Math.floor((sLen - 0.01) / sStep);
  const reverse = ddDs >= 0;
  const sStart = reverse ? steps : 0;
  const sEnd = reverse ? -1 : steps + 1;
  const sDir = reverse ? -1 : 1;
  const invS = 1 / Math.max(1, sLen - 1);
  const isDefaultShade = shadeFn === defaultShadeVoxel;
  const amb = light.ambient ?? 1;
  const emiBoost = light.emissiveBoost ?? 1.12;
  const celLut = isDefaultShade ? vol._celAmb === amb && vol._celEmi === emiBoost && vol._celLut ? vol._celLut : buildCelLut(vol, amb, emiBoost) : null;
  const inv127 = 1 / 127;
  const llx = (M[0] * light.lx + M[3] * light.ly + M[6] * light.lz) * inv127;
  const lly = (M[1] * light.lx + M[4] * light.ly + M[7] * light.lz) * inv127;
  const llz = (M[2] * light.lx + M[5] * light.ly + M[8] * light.lz) * inv127;
  const lhx = (M[0] * light.hx + M[3] * light.hy + M[6] * light.hz) * inv127;
  const lhy = (M[1] * light.hx + M[4] * light.hy + M[7] * light.hz) * inv127;
  const lhz = (M[2] * light.hx + M[5] * light.hy + M[8] * light.hz) * inv127;
  const flatNdl = M[2] * light.lx + M[5] * light.ly + M[8] * light.lz;
  const flatNdh = M[2] * light.hx + M[5] * light.hy + M[8] * light.hz;
  const flatBand = flatNdl > 0.52 ? 3 : flatNdl > 0.12 ? 2 : flatNdl > -0.34 ? 1 : 0;
  const padX = 0.5 * (Math.abs(A11) + Math.abs(A12));
  const padY = 0.5 * (Math.abs(A21) + Math.abs(A22));
  let dMinX = aw, dMinY = ah, dMaxX = -1, dMaxY = -1;
  const fastFlatMatte = isDefaultShade && !vNorm && !hasSpec && !hasEmi && celLut !== null;
  const fastMatte = isDefaultShade && !hasSpec && !hasEmi && vNorm !== null && celLut !== null;
  const mS0 = M[sCol], mS1 = M[3 + sCol], mS2 = M[6 + sCol];
  for (let si = sStart; si !== sEnd; si += sDir) {
    const sf = si * sStep;
    const s = Math.min(sLen - 1, Math.floor(sf));
    if (!nonEmptyArr[s]) continue;
    const bOff = s * 4;
    const u0 = boundsArr[bOff], u1 = boundsArr[bOff + 1];
    const v0 = boundsArr[bOff + 2], v1 = boundsArr[bOff + 3];
    const sBase = s * strideS;
    const depthBias = sStep < 0.9 && sf - s > 0.25 ? -0.25 : 0;
    let swDx = 0, swDy = 0;
    if (hasSway) {
      const kSw = Math.pow(sf * invS, swayPow);
      swDx = swayX * kSw;
      swDy = swayY * kSw;
    }
    const wx0 = bx + mS0 * sf + swDx;
    const wy0 = by + mS1 * sf + swDy;
    let wz0 = bz + mS2 * sf;
    if (isSpread) wz0 = spreadZ0 + (wz0 - spreadZ0) * sliceSpread;
    const sx0 = originX + wx0;
    const sy0 = originY + wy0 * squash - wz0 * lift;
    const d0 = wy0 * cosE + wz0 * sinE + depthBias;
    const c0x = sx0 + A11 * u0 + A12 * v0, c0y = sy0 + A21 * u0 + A22 * v0;
    const c1x = sx0 + A11 * u1 + A12 * v0, c1y = sy0 + A21 * u1 + A22 * v0;
    const c2x = sx0 + A11 * u0 + A12 * v1, c2y = sy0 + A21 * u0 + A22 * v1;
    const c3x = sx0 + A11 * u1 + A12 * v1, c3y = sy0 + A21 * u1 + A22 * v1;
    const minX = Math.max(1, Math.floor(Math.min(c0x, c1x, c2x, c3x) - padX));
    const maxX = Math.min(aw - 2, Math.ceil(Math.max(c0x, c1x, c2x, c3x) + padX));
    const minY = Math.max(1, Math.floor(Math.min(c0y, c1y, c2y, c3y) - padY));
    const maxY = Math.min(ah - 2, Math.ceil(Math.max(c0y, c1y, c2y, c3y) + padY));
    if (minX > maxX || minY > maxY) continue;
    if (minX < dMinX) dMinX = minX;
    if (minY < dMinY) dMinY = minY;
    if (maxX > dMaxX) dMaxX = maxX;
    if (maxY > dMaxY) dMaxY = maxY;
    const fullId = partId << 7 | (isSpread ? s & 127 : 0);
    const uLo = u0 - 0.5, uHi = u1 + 0.5;
    const vLo = v0 - 0.5, vHi = v1 + 0.5;
    const uMinFp = u0 * 65536, uMaxFp = (u1 + 1) * 65536 - 1;
    const vMinFp = v0 * 65536, vMaxFp = (v1 + 1) * 65536 - 1;
    let uRow = duDx * (minX - sx0) + duDy * (minY - sy0);
    let vRow = dvDx * (minX - sx0) + dvDy * (minY - sy0);
    let dRow = d0 + ddDx * (minX - sx0) + ddDy * (minY - sy0);
    for (let py = minY; py <= maxY; py++, uRow += duDy, vRow += dvDy, dRow += ddDy) {
      let xA = minX, xB = maxX;
      if (duDx > 1e-7) {
        const a = minX + Math.ceil((uLo - uRow) / duDx - 1e-9);
        const b = minX + Math.floor((uHi - uRow) / duDx + 1e-9);
        if (a > xA) xA = a;
        if (b < xB) xB = b;
      } else if (duDx < -1e-7) {
        const a = minX + Math.ceil((uHi - uRow) / duDx - 1e-9);
        const b = minX + Math.floor((uLo - uRow) / duDx + 1e-9);
        if (a > xA) xA = a;
        if (b < xB) xB = b;
      } else if (uRow < uLo || uRow > uHi) continue;
      if (xA > xB) continue;
      if (dvDx > 1e-7) {
        const a = minX + Math.ceil((vLo - vRow) / dvDx - 1e-9);
        const b = minX + Math.floor((vHi - vRow) / dvDx + 1e-9);
        if (a > xA) xA = a;
        if (b < xB) xB = b;
      } else if (dvDx < -1e-7) {
        const a = minX + Math.ceil((vHi - vRow) / dvDx - 1e-9);
        const b = minX + Math.floor((vLo - vRow) / dvDx + 1e-9);
        if (a > xA) xA = a;
        if (b < xB) xB = b;
      } else if (vRow < vLo || vRow > vHi) continue;
      if (xA > xB) continue;
      const skip = xA - minX;
      let uFp = Math.floor((uRow + duDx * skip + 0.5) * 65536);
      let vFp = Math.floor((vRow + dvDx * skip + 0.5) * 65536);
      let depth = dRow + ddDx * skip;
      if (!Number.isFinite(uFp) || !Number.isFinite(vFp)) continue;
      while (xA <= xB && (uFp < uMinFp || uFp > uMaxFp || vFp < vMinFp || vFp > vMaxFp)) {
        if (uFp < uMinFp && duDxFp <= 0 || uFp > uMaxFp && duDxFp >= 0 || vFp < vMinFp && dvDxFp <= 0 || vFp > vMaxFp && dvDxFp >= 0) {
          xA = xB + 1;
          break;
        }
        xA++;
        uFp += duDxFp;
        vFp += dvDxFp;
        depth += ddDx;
      }
      while (xB >= xA) {
        const span = xB - xA;
        const uE = uFp + duDxFp * span, vE = vFp + dvDxFp * span;
        if (uE >= uMinFp && uE <= uMaxFp && vE >= vMinFp && vE <= vMaxFp) break;
        xB--;
      }
      if (xA > xB) continue;
      const row = py * aw;
      const idxEnd = row + xB;
      if (fastFlatMatte) {
        for (let idx = row + xA; idx <= idxEnd; idx++, uFp += duDxFp, vFp += dvDxFp, depth += ddDx) {
          if (!(depth > zBuf[idx])) continue;
          const sid = voxId[sBase + (uFp >> 16) * strideU + (vFp >> 16) * strideV];
          if (!sid) continue;
          zBuf[idx] = depth;
          buf32[idx] = celLut[vPal[sid] * 5 + flatBand];
          idBuf[idx] = fullId;
          emiBuf[idx] = 0;
        }
      } else if (fastMatte) {
        for (let idx = row + xA; idx <= idxEnd; idx++, uFp += duDxFp, vFp += dvDxFp, depth += ddDx) {
          if (!(depth > zBuf[idx])) continue;
          const sid = voxId[sBase + (uFp >> 16) * strideU + (vFp >> 16) * strideV];
          if (!sid) continue;
          zBuf[idx] = depth;
          const ni = sid * 3;
          const ndl = vNorm[ni] * llx + vNorm[ni + 1] * lly + vNorm[ni + 2] * llz;
          const band = ndl > 0.52 ? 3 : ndl > 0.12 ? 2 : ndl > -0.34 ? 1 : 0;
          buf32[idx] = celLut[vPal[sid] * 5 + band];
          idBuf[idx] = fullId;
          emiBuf[idx] = 0;
        }
      } else if (isDefaultShade && celLut !== null) {
        for (let idx = row + xA; idx <= idxEnd; idx++, uFp += duDxFp, vFp += dvDxFp, depth += ddDx) {
          if (!(depth > zBuf[idx])) continue;
          const sid = voxId[sBase + (uFp >> 16) * strideU + (vFp >> 16) * strideV];
          if (!sid) continue;
          zBuf[idx] = depth;
          idBuf[idx] = fullId;
          const md = vMeta ? vMeta[sid] : 0;
          const pIdx = vPal[sid];
          if (md & 4) {
            buf32[idx] = celLut[pIdx * 5 + 4];
            emiBuf[idx] = 1;
            continue;
          }
          let band = flatBand;
          let ndh = flatNdh;
          if (vNorm) {
            const ni = sid * 3;
            const nx = vNorm[ni], ny = vNorm[ni + 1], nz = vNorm[ni + 2];
            const ndl = nx * llx + ny * lly + nz * llz;
            band = ndl > 0.52 ? 3 : ndl > 0.12 ? 2 : ndl > -0.34 ? 1 : 0;
            ndh = nx * lhx + ny * lhy + nz * lhz;
          }
          let spec = 0;
          const mv = md & 3;
          if (mv > 0) {
            if (mv === 1 && ndh > 0.85) spec = 18;
            else if (mv === 2 && ndh > 0.8) spec = ndh > 0.9 ? 50 : 22;
            else if (mv === 3 && ndh > 0.88) spec = 48;
          }
          if (spec === 0) {
            buf32[idx] = celLut[pIdx * 5 + band];
          } else {
            const lit = celLut[pIdx * 5 + band];
            const rr = Math.min(255, (lit & 255) + spec);
            const gg = Math.min(255, (lit >>> 8 & 255) + spec);
            const bb = Math.min(255, (lit >>> 16 & 255) + spec);
            buf32[idx] = (4278190080 | bb << 16 | gg << 8 | rr) >>> 0;
          }
          emiBuf[idx] = 0;
        }
      } else {
        for (let idx = row + xA; idx <= idxEnd; idx++, uFp += duDxFp, vFp += dvDxFp, depth += ddDx) {
          if (!(depth > zBuf[idx])) continue;
          const sid = voxId[sBase + (uFp >> 16) * strideU + (vFp >> 16) * strideV];
          if (!sid) continue;
          zBuf[idx] = depth;
          idBuf[idx] = fullId;
          const po = vPal[sid] * 3;
          let nx = 0, ny = 0, nz = 1;
          if (vNorm) {
            const ni = sid * 3;
            nx = vNorm[ni] * inv127;
            ny = vNorm[ni + 1] * inv127;
            nz = vNorm[ni + 2] * inv127;
          }
          const wnx = M[0] * nx + M[1] * ny + M[2] * nz;
          const wny = M[3] * nx + M[4] * ny + M[5] * nz;
          const wnz = M[6] * nx + M[7] * ny + M[8] * nz;
          const md = vMeta ? vMeta[sid] : 0;
          const ev = md >> 2 & 1;
          buf32[idx] = shadeFn(palRgb[po], palRgb[po + 1], palRgb[po + 2], wnx, wny, wnz, md & 3, ev, light);
          emiBuf[idx] = ev;
        }
      }
    }
  }
  if (dMaxX >= dMinX && stage.markDirty) stage.markDirty(dMinX - 1, dMinY - 1, dMaxX + 1, dMaxY + 1);
}
function drawVolumeInverse(stage, vol, inst, ctx) {
  const { w, l, h, strideZ, sliceBounds, sliceNonEmpty, boundsXZ, nonEmptyXZ, boundsYZ, nonEmptyYZ } = vol;
  const {
    M,
    bx,
    by,
    bz,
    partId = 1,
    sliceSpread = 1,
    spreadZ0 = 0,
    swayX = 0,
    swayY = 0,
    swayPow = 1.85
  } = inst;
  const { originX, originY, squash = 0.68, lift = 1, light, shadeFn = defaultShadeVoxel, planeHysteresis = 0 } = ctx;
  const isSpread = sliceSpread > 1.05;
  const hasSway = Math.abs(swayX) > 0.02 || Math.abs(swayY) > 0.02;
  const detXY = M[0] * (M[4] * squash - M[7] * lift) - M[1] * (M[3] * squash - M[6] * lift);
  const detXZ = M[0] * (M[5] * squash - M[8] * lift) - M[2] * (M[3] * squash - M[6] * lift);
  const detYZ = M[1] * (M[5] * squash - M[8] * lift) - M[2] * (M[4] * squash - M[7] * lift);
  const aXY = Math.abs(detXY), aXZ = Math.abs(detXZ), aYZ = Math.abs(detYZ);
  const preferXY = planeHysteresis > 0 && aXY >= planeHysteresis;
  if (isSpread || hasSway || preferXY || aXY >= aXZ && aXY >= aYZ && aXY >= 0.16) {
    const zStep = !isSpread && (preferXY || Math.abs(M[2]) > 0.3 || Math.abs(M[5] * squash - M[8] * lift) > 0.94) ? 0.5 : 1;
    rasterSlicePlane(
      stage,
      vol,
      M,
      bx,
      by,
      bz,
      partId,
      originX,
      originY,
      squash,
      lift,
      light,
      shadeFn,
      0,
      1,
      2,
      h,
      zStep,
      1,
      w,
      strideZ,
      sliceBounds,
      sliceNonEmpty,
      isSpread,
      spreadZ0,
      sliceSpread,
      hasSway,
      swayX,
      swayY,
      swayPow
    );
  } else if (aXZ >= aYZ && aXZ >= 0.16) {
    const yStep = Math.abs(M[1]) > 0.3 || Math.abs(M[4] * squash - M[7] * lift) > 0.94 ? 0.5 : 1;
    rasterSlicePlane(
      stage,
      vol,
      M,
      bx,
      by,
      bz,
      partId,
      originX,
      originY,
      squash,
      lift,
      light,
      shadeFn,
      0,
      2,
      1,
      l,
      yStep,
      1,
      strideZ,
      w,
      boundsXZ,
      nonEmptyXZ,
      false,
      0,
      1,
      false,
      0,
      0,
      1.85
    );
  } else if (aYZ >= 0.16) {
    const xStep = Math.abs(M[0]) > 0.3 || Math.abs(M[3] * squash - M[6] * lift) > 0.94 ? 0.5 : 1;
    rasterSlicePlane(
      stage,
      vol,
      M,
      bx,
      by,
      bz,
      partId,
      originX,
      originY,
      squash,
      lift,
      light,
      shadeFn,
      1,
      2,
      0,
      w,
      xStep,
      w,
      strideZ,
      1,
      boundsYZ,
      nonEmptyYZ,
      false,
      0,
      1,
      false,
      0,
      0,
      1.85
    );
  }
}

function applyOutlines(stage, {
  outlineCol = packRgba(22, 26, 32),
  creaseCol = packRgba(34, 40, 48),
  sliceRimCol = packRgba(52, 60, 74),
  creaseDepth = 3.5,
  isSpread = false
} = {}) {
  const { aw, ah, buf32, zBuf, idBuf } = stage;
  const full = !!stage._dirtyAll || stage.dirtyX0 === void 0;
  if (!full && (stage.dirtyX0 > stage.dirtyX1 || stage.dirtyY0 > stage.dirtyY1)) return;
  const y0 = full ? 1 : Math.max(1, stage.dirtyY0 - 1);
  const y1 = full ? ah - 2 : Math.min(ah - 2, stage.dirtyY1 + 1);
  const x0 = full ? 1 : Math.max(1, stage.dirtyX0 - 1);
  const x1 = full ? aw - 2 : Math.min(aw - 2, stage.dirtyX1 + 1);
  let oMinX = aw, oMinY = ah, oMaxX = -1, oMaxY = -1;
  for (let y = y0; y <= y1; y++) {
    const row = y * aw;
    for (let x = x0; x <= x1; x++) {
      const i = row + x, id = idBuf[i];
      if (id === 0) {
        if ((idBuf[i - 1] || idBuf[i + 1] || idBuf[i - aw] || idBuf[i + aw]) && buf32[i] !== outlineCol) {
          buf32[i] = outlineCol;
          if (x < oMinX) oMinX = x;
          if (x > oMaxX) oMaxX = x;
          if (y < oMinY) oMinY = y;
          if (y > oMaxY) oMaxY = y;
        }
      } else {
        const pid = id >> 7;
        const nr = idBuf[i + 1], nb = idBuf[i + aw];
        if (nr && nr >> 7 !== pid && zBuf[i] - zBuf[i + 1] > creaseDepth || nb && nb >> 7 !== pid && zBuf[i] - zBuf[i + aw] > creaseDepth) {
          buf32[i] = creaseCol;
        } else if (isSpread && nb && nb >> 7 === pid && nb !== id && zBuf[i] > zBuf[i + aw]) {
          buf32[i] = sliceRimCol;
        }
      }
    }
  }
  if (oMaxX >= oMinX && stage.markDirty) stage.markDirty(oMinX, oMinY, oMaxX, oMaxY);
}


export { createStage, decodeStripVolume, drawVolumeInverse, applyOutlines, makeLight, packRgba, clamp };
