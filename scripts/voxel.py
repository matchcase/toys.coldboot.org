"""Voxel sculpting canvas for the toy sprite stacks (VoxelVolume + smoothed normals)."""
from __future__ import annotations

import math

import numpy as np

MAT_MATTE = 0   # matte plastic, rubber, wood, stone, foliage (diffuse only)
MAT_SATIN = 1   # brushed aluminum, painted chassis, anodized metal (soft specular)
MAT_CHROME = 2  # polished stainless bezel, rims, lens rings (sharp metallic glint)
MAT_GLASS = 3   # CRT/LCD glass, windshields, lenses (sharp dielectric glint)

_MAT_LUT = np.array(
    [
        [0, 235, 0],     # MAT_MATTE
        [85, 120, 170],  # MAT_SATIN
        [170, 24, 255],  # MAT_CHROME
        [255, 16, 40],   # MAT_GLASS
    ],
    dtype=np.uint8,
)


def _hash3(x: np.ndarray, y: np.ndarray, z: np.ndarray, seed: int) -> np.ndarray:
    """Deterministic [0, 1) uint32 spatial hash for organic pixel-art variation."""
    s_term = np.uint32((int(seed) * 1442695041) & 0xFFFFFFFF)
    with np.errstate(over="ignore"):
        n = (
            x.astype(np.uint32) * np.uint32(374761393)
            + y.astype(np.uint32) * np.uint32(668265263)
            + z.astype(np.uint32) * np.uint32(2147483647)
            + s_term
        )
        n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177)
        n = n ^ (n >> np.uint32(16))
    return (n & np.uint32(0xFFFF)).astype(np.float32) / 65535.0


def _sdf_rrect(x: np.ndarray, y: np.ndarray, x0: float, x1: float, y0: float, y1: float, r: float) -> np.ndarray:
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    r_clamped = max(0.0, min(float(r), 0.5 * (x1 - x0), 0.5 * (y1 - y0)))
    hx = 0.5 * (x1 - x0) - r_clamped
    hy = 0.5 * (y1 - y0) - r_clamped
    qx = np.abs(x - cx) - hx
    qy = np.abs(y - cy) - hy
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - r_clamped


class VoxelVolume:
    """Typed 3D pixel-art canvas [H, L, W] (z up, y front = +y, x right) with emissive & material channels."""

    def __init__(self, W: int, L: int, H: int):
        self.W, self.L, self.H = int(W), int(L), int(H)
        self.occ = np.zeros((self.H, self.L, self.W), dtype=bool)
        self.rgb = np.zeros((self.H, self.L, self.W, 3), dtype=np.uint8)
        self.emi = np.zeros((self.H, self.L, self.W), dtype=bool)
        self.mat = np.zeros((self.H, self.L, self.W), dtype=np.uint8)

    def set(self, x: float, y: float, z: float, col, emissive: bool = False, material: int = MAT_MATTE):
        xi, yi, zi = int(round(x)), int(round(y)), int(round(z))
        if 0 <= xi < self.W and 0 <= yi < self.L and 0 <= zi < self.H:
            self.occ[zi, yi, xi] = True
            self.rgb[zi, yi, xi] = col
            self.emi[zi, yi, xi] = bool(emissive)
            self.mat[zi, yi, xi] = int(material) & 3

    def clear(self, x: float, y: float, z: float):
        xi, yi, zi = int(round(x)), int(round(y)), int(round(z))
        if 0 <= xi < self.W and 0 <= yi < self.L and 0 <= zi < self.H:
            self.occ[zi, yi, xi] = False
            self.emi[zi, yi, xi] = False
            self.mat[zi, yi, xi] = MAT_MATTE

    def box(
        self,
        x0,
        x1,
        y0,
        y1,
        z0,
        z1,
        col=(0, 0, 0),
        fill: bool = True,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        xa = max(0, int(math.floor(min(x0, x1))))
        xb = min(self.W - 1, int(math.ceil(max(x0, x1))))
        ya = max(0, int(math.floor(min(y0, y1))))
        yb = min(self.L - 1, int(math.ceil(max(y0, y1))))
        za = max(0, int(math.floor(min(z0, z1))))
        zb = min(self.H - 1, int(math.ceil(max(z0, z1))))
        if xa > xb or ya > yb or za > zb:
            return
        if fill:
            self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1] = True
            self.rgb[za : zb + 1, ya : yb + 1, xa : xb + 1] = col
            self.emi[za : zb + 1, ya : yb + 1, xa : xb + 1] = bool(emissive)
            self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1] = int(material) & 3
        else:
            self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1] = False
            self.emi[za : zb + 1, ya : yb + 1, xa : xb + 1] = False
            self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1] = MAT_MATTE

    def cyl_x(
        self,
        cy,
        cz,
        r,
        x0,
        x1,
        col=(0, 0, 0),
        fill: bool = True,
        r_in: float = 0.0,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        xa = max(0, int(math.floor(min(x0, x1))))
        xb = min(self.W - 1, int(math.ceil(max(x0, x1))))
        ya = max(0, int(math.floor(cy - r)))
        yb = min(self.L - 1, int(math.ceil(cy + r)))
        za = max(0, int(math.floor(cz - r)))
        zb = min(self.H - 1, int(math.ceil(cz + r)))
        if xa > xb or ya > yb or za > zb:
            return
        zz, yy = np.mgrid[za : zb + 1, ya : yb + 1]
        d2 = (yy - cy) ** 2 + (zz - cz) ** 2
        m = (d2 <= r * r) & (d2 >= r_in * r_in)
        for x in range(xa, xb + 1):
            if fill:
                self.occ[za : zb + 1, ya : yb + 1, x][m] = True
                self.rgb[za : zb + 1, ya : yb + 1, x][m] = col
                self.emi[za : zb + 1, ya : yb + 1, x][m] = bool(emissive)
                self.mat[za : zb + 1, ya : yb + 1, x][m] = int(material) & 3
            else:
                self.occ[za : zb + 1, ya : yb + 1, x][m] = False
                self.emi[za : zb + 1, ya : yb + 1, x][m] = False
                self.mat[za : zb + 1, ya : yb + 1, x][m] = MAT_MATTE

    def cyl_y(
        self,
        cx,
        cz,
        r,
        y0,
        y1,
        col=(0, 0, 0),
        fill: bool = True,
        r_in: float = 0.0,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        ya = max(0, int(math.floor(min(y0, y1))))
        yb = min(self.L - 1, int(math.ceil(max(y0, y1))))
        xa = max(0, int(math.floor(cx - r)))
        xb = min(self.W - 1, int(math.ceil(cx + r)))
        za = max(0, int(math.floor(cz - r)))
        zb = min(self.H - 1, int(math.ceil(cz + r)))
        if xa > xb or ya > yb or za > zb:
            return
        zz, xx = np.mgrid[za : zb + 1, xa : xb + 1]
        d2 = (xx - cx) ** 2 + (zz - cz) ** 2
        m = (d2 <= r * r) & (d2 >= r_in * r_in)
        for y in range(ya, yb + 1):
            if fill:
                self.occ[za : zb + 1, y, xa : xb + 1][m] = True
                self.rgb[za : zb + 1, y, xa : xb + 1][m] = col
                self.emi[za : zb + 1, y, xa : xb + 1][m] = bool(emissive)
                self.mat[za : zb + 1, y, xa : xb + 1][m] = int(material) & 3
            else:
                self.occ[za : zb + 1, y, xa : xb + 1][m] = False
                self.emi[za : zb + 1, y, xa : xb + 1][m] = False
                self.mat[za : zb + 1, y, xa : xb + 1][m] = MAT_MATTE

    def cyl_z(
        self,
        cx,
        cy,
        r,
        z0,
        z1,
        col=(0, 0, 0),
        fill: bool = True,
        r_in: float = 0.0,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        za = max(0, int(math.floor(min(z0, z1))))
        zb = min(self.H - 1, int(math.ceil(max(z0, z1))))
        xa = max(0, int(math.floor(cx - r)))
        xb = min(self.W - 1, int(math.ceil(cx + r)))
        ya = max(0, int(math.floor(cy - r)))
        yb = min(self.L - 1, int(math.ceil(cy + r)))
        if xa > xb or ya > yb or za > zb:
            return
        yy, xx = np.mgrid[ya : yb + 1, xa : xb + 1]
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        m = (d2 <= r * r) & (d2 >= r_in * r_in)
        for z in range(za, zb + 1):
            if fill:
                self.occ[z, ya : yb + 1, xa : xb + 1][m] = True
                self.rgb[z, ya : yb + 1, xa : xb + 1][m] = col
                self.emi[z, ya : yb + 1, xa : xb + 1][m] = bool(emissive)
                self.mat[z, ya : yb + 1, xa : xb + 1][m] = int(material) & 3
            else:
                self.occ[z, ya : yb + 1, xa : xb + 1][m] = False
                self.emi[z, ya : yb + 1, xa : xb + 1][m] = False
                self.mat[z, ya : yb + 1, xa : xb + 1][m] = MAT_MATTE

    def tube(
        self,
        p0,
        p1,
        r: float,
        col=(0, 0, 0),
        fill: bool = True,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        """Vectorized rounded 3D capsule segment from `p0` to `p1` with radius `r`."""
        self.tapered_limb(p0, p1, r, r, col, fill=fill, emissive=emissive, material=material)

    def ellipsoid(
        self,
        cx: float,
        cy: float,
        cz: float,
        rx: float,
        ry: float,
        rz: float,
        col=(0, 0, 0),
        *,
        fill: bool = True,
        wall: float = 0.0,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        """Sculpt a smooth 3D ellipsoid (or hollow shell when `wall > 0`, or carve with `fill=False`)."""
        rx, ry, rz = max(0.5, float(rx)), max(0.5, float(ry)), max(0.5, float(rz))
        xa = max(0, int(math.floor(cx - rx)))
        xb = min(self.W - 1, int(math.ceil(cx + rx)))
        ya = max(0, int(math.floor(cy - ry)))
        yb = min(self.L - 1, int(math.ceil(cy + ry)))
        za = max(0, int(math.floor(cz - rz)))
        zb = min(self.H - 1, int(math.ceil(cz + rz)))
        if xa > xb or ya > yb or za > zb:
            return
        zz, yy, xx = np.mgrid[za : zb + 1, ya : yb + 1, xa : xb + 1].astype(np.float32)
        d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 + ((zz - cz) / rz) ** 2
        m = d2 <= 1.0
        if wall > 0.0:
            irx = max(0.25, rx - wall)
            iry = max(0.25, ry - wall)
            irz = max(0.25, rz - wall)
            m &= (((xx - cx) / irx) ** 2 + ((yy - cy) / iry) ** 2 + ((zz - cz) / irz) ** 2) > 1.0
        sl_occ = self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_rgb = self.rgb[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_emi = self.emi[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_mat = self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1]
        if fill:
            sl_occ[m] = True
            sl_rgb[m] = col
            sl_emi[m] = bool(emissive)
            sl_mat[m] = int(material) & 3
        else:
            sl_occ[m] = False
            sl_emi[m] = False
            sl_mat[m] = MAT_MATTE

    def tapered_limb(
        self,
        p0,
        p1,
        r0: float,
        r1: float,
        col=(0, 0, 0),
        *,
        bands: int = 0,
        band_col=None,
        joint_r: float = 0.0,
        fill: bool = True,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        """Vectorized tapered 3D capsule segment (legs, barrels, booms, branches) with optional bands."""
        a = np.asarray(p0, dtype=np.float32)
        b = np.asarray(p1, dtype=np.float32)
        r0f, r1f = max(0.4, float(r0)), max(0.4, float(r1))
        rmax = max(r0f, r1f, float(joint_r)) + 0.5
        lo = np.minimum(a, b) - rmax
        hi = np.maximum(a, b) + rmax
        xa, xb = max(0, int(math.floor(lo[0]))), min(self.W - 1, int(math.ceil(hi[0])))
        ya, yb = max(0, int(math.floor(lo[1]))), min(self.L - 1, int(math.ceil(hi[1])))
        za, zb = max(0, int(math.floor(lo[2]))), min(self.H - 1, int(math.ceil(hi[2])))
        if xa > xb or ya > yb or za > zb:
            return
        zz, yy, xx = np.mgrid[za : zb + 1, ya : yb + 1, xa : xb + 1].astype(np.float32)
        ab = b - a
        ab_len2 = float(np.dot(ab, ab))
        if ab_len2 < 1e-6:
            t = np.zeros_like(xx)
        else:
            t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1] + (zz - a[2]) * ab[2]) / ab_len2, 0.0, 1.0)
        px = a[0] + t * ab[0]
        py = a[1] + t * ab[1]
        pz = a[2] + t * ab[2]
        d2 = (xx - px) ** 2 + (yy - py) ** 2 + (zz - pz) ** 2
        rad = r0f + (r1f - r0f) * t
        m = d2 <= (rad + 0.15) ** 2
        if joint_r > 0.0:
            jr2 = (float(joint_r) + 0.15) ** 2
            m |= ((xx - a[0]) ** 2 + (yy - a[1]) ** 2 + (zz - a[2]) ** 2) <= jr2
            m |= ((xx - b[0]) ** 2 + (yy - b[1]) ** 2 + (zz - b[2]) ** 2) <= jr2
        sl_occ = self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_rgb = self.rgb[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_emi = self.emi[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_mat = self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1]
        if not fill:
            sl_occ[m] = False
            sl_emi[m] = False
            sl_mat[m] = MAT_MATTE
            return
        sl_occ[m] = True
        sl_rgb[m] = col
        if bands > 0 and band_col is not None:
            bm = m & ((np.floor(t * float(bands * 2)).astype(np.int32) & 1) == 1)
            sl_rgb[bm] = band_col
        sl_emi[m] = bool(emissive)
        sl_mat[m] = int(material) & 3

    def loft(
        self,
        profile_fn,
        s0: int,
        s1: int,
        *,
        axis: str = "y",
        center: float | None = None,
        col=(140, 146, 156),
        wall: float = 0.0,
        fill: bool = True,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        """Sweep a cross-section callback along `axis` ('y' or 'x') to sculpt streamlined hulls/trunks.

        `profile_fn(u)` for `u in [0, 1]` returns `(half_w, z_bot, z_top)` or
        `(half_w, z_bot, z_top, chine_bot, chine_top)` where `chine_*` softly bevels bottom/top edges.
        """
        if axis not in ("x", "y"):
            raise ValueError(f"axis must be 'x' or 'y', got {axis!r}")
        lo = max(0, int(min(s0, s1)))
        hi = min((self.L if axis == "y" else self.W) - 1, int(max(s0, s1)))
        if lo > hi:
            return
        lat_max = self.W if axis == "y" else self.L
        c_lat = (lat_max - 1) * 0.5 if center is None else float(center)
        span = max(1.0, float(hi - lo))
        lat_idx = np.arange(lat_max, dtype=np.float32)

        for s in range(lo, hi + 1):
            u = (s - lo) / span
            res = profile_fn(u)
            if res is None:
                continue
            if len(res) == 3:
                hw, z_bot, z_top = float(res[0]), float(res[1]), float(res[2])
                ch_bot, ch_top = 0.22, 0.22
            else:
                hw, z_bot, z_top, ch_bot, ch_top = (float(res[i]) for i in range(5))
            if hw <= 0.1 or z_top < z_bot:
                continue
            za = max(0, int(math.floor(z_bot)))
            zb = min(self.H - 1, int(math.ceil(z_top)))
            if za > zb:
                continue
            z_span = max(1.0, z_top - z_bot)
            for z in range(za, zb + 1):
                zn = (z - z_bot) / z_span
                ch = 1.0
                if ch_bot > 0.0 and zn < 0.22:
                    ch = (1.0 - ch_bot) + ch_bot * (zn / 0.22)
                elif ch_top > 0.0 and zn > 0.76:
                    ch = 1.0 - ch_top * ((zn - 0.76) / 0.24)
                rx = max(0.5, hw * ch)
                dist = np.abs(lat_idx - c_lat)
                m = dist <= rx + 0.15
                if wall > 0.0 and (z - za) >= wall and (zb - z) >= wall:
                    m &= dist > max(0.0, rx - wall)
                if not m.any():
                    continue
                if axis == "y":
                    if fill:
                        self.occ[z, s, m] = True
                        self.rgb[z, s, m] = col
                        self.emi[z, s, m] = bool(emissive)
                        self.mat[z, s, m] = int(material) & 3
                    else:
                        self.occ[z, s, m] = False
                        self.emi[z, s, m] = False
                        self.mat[z, s, m] = MAT_MATTE
                else:
                    if fill:
                        self.occ[z, m, s] = True
                        self.rgb[z, m, s] = col
                        self.emi[z, m, s] = bool(emissive)
                        self.mat[z, m, s] = int(material) & 3
                    else:
                        self.occ[z, m, s] = False
                        self.emi[z, m, s] = False
                        self.mat[z, m, s] = MAT_MATTE

    def mirror_x(self, cx: float | None = None, *, src: str = "left"):
        """Mirror one half of the volume cleanly across X = cx for guaranteed bilateral symmetry."""
        mid = (self.W - 1) * 0.5 if cx is None else float(cx)
        for x in range(self.W):
            if (src == "left" and x <= mid) or (src == "right" and x >= mid):
                mx = int(round(2.0 * mid - x))
                if 0 <= mx < self.W and mx != x:
                    self.occ[:, :, mx] = self.occ[:, :, x]
                    self.rgb[:, :, mx] = self.rgb[:, :, x]
                    self.emi[:, :, mx] = self.emi[:, :, x]
                    self.mat[:, :, mx] = self.mat[:, :, x]
        return self

    def compute_cavity_ao(self, strength: float = 0.18):
        """Gently darken concave 3D pockets & crevices (cabins, wheel arches, joint sockets)."""
        if strength <= 0.0 or not self.occ.any():
            return self
        p = np.pad(self.occ.astype(np.uint8), 1, mode="constant", constant_values=0)
        # Count occupied neighbors in 3x3x3 neighborhood excluding self (0..26)
        n26 = np.zeros_like(self.occ, dtype=np.uint8)
        for dz in (0, 1, 2):
            for dy in (0, 1, 2):
                for dx in (0, 1, 2):
                    if dz == 1 and dy == 1 and dx == 1:
                        continue
                    n26 += p[dz : dz + self.H, dy : dy + self.L, dx : dx + self.W]
        # Exposed outer surface voxels have <= 17 neighbors; recessed cavities have 18..25
        cavity = np.clip((n26.astype(np.float32) - 16.0) / 8.0, 0.0, 1.0)
        target = self.occ & ~self.emi & (cavity > 0.0)
        if target.any():
            factor = 1.0 - float(strength) * cavity[target]
            rgb = self.rgb.astype(np.float32)
            rgb[target] = np.clip(rgb[target] * factor[:, None], 0.0, 255.0)
            self.rgb = rgb.astype(np.uint8)
        return self

    def rrect_prism(
        self,
        x0,
        x1,
        y0,
        y1,
        z0,
        z1,
        r: float,
        col=(0, 0, 0),
        *,
        fill: bool = True,
        wall: float = 0.0,
        taper_bottom: float = 0.0,
        taper_top: float = 0.0,
        bevel_z: float = 0.0,
        emissive: bool = False,
        material: int = MAT_MATTE,
    ):
        """Sculpt a rounded-rectangle prism (or hollow bezel when `wall > 0`) with optional curved
        pebble tapers (`taper_bottom`, `taper_top`) and top/bottom edge bevels (`bevel_z`).
        """
        xa = max(0, int(math.floor(min(x0, x1))))
        xb = min(self.W - 1, int(math.ceil(max(x0, x1))))
        ya = max(0, int(math.floor(min(y0, y1))))
        yb = min(self.L - 1, int(math.ceil(max(y0, y1))))
        za = max(0, int(math.floor(min(z0, z1))))
        zb = min(self.H - 1, int(math.ceil(max(z0, z1))))
        if xa > xb or ya > yb or za > zb:
            return
        yy, xx = np.mgrid[ya : yb + 1, xa : xb + 1].astype(np.float32)
        span_z = max(1.0, float(zb - za))
        for z in range(za, zb + 1):
            inset = 0.0
            if taper_bottom > 0.0:
                u = max(0.0, 1.0 - (z - za) / max(1.0, min(span_z, taper_bottom * 1.6)))
                inset += taper_bottom * (1.0 - math.sqrt(max(0.0, 1.0 - (u * 0.96) ** 2)))
            if taper_top > 0.0:
                u = max(0.0, 1.0 - (zb - z) / max(1.0, min(span_z, taper_top * 1.6)))
                inset += taper_top * (1.0 - math.sqrt(max(0.0, 1.0 - (u * 0.96) ** 2)))
            if bevel_z > 0.0:
                d_edge = min(z - za, zb - z)
                if d_edge < bevel_z:
                    inset += (bevel_z - d_edge) * 0.65
            rx0, rx1 = min(x0, x1) + inset, max(x0, x1) - inset
            ry0, ry1 = min(y0, y1) + inset, max(y0, y1) - inset
            if rx0 >= rx1 or ry0 >= ry1:
                continue
            rz = max(0.0, r - inset * 0.8)
            d = _sdf_rrect(xx, yy, rx0, rx1, ry0, ry1, rz)
            m = d <= 0.0
            if wall > 0.0:
                d_in = _sdf_rrect(xx, yy, rx0 + wall, rx1 - wall, ry0 + wall, ry1 - wall, max(0.0, rz - wall * 0.85))
                m &= d_in > 0.0
            if fill:
                self.occ[z, ya : yb + 1, xa : xb + 1][m] = True
                self.rgb[z, ya : yb + 1, xa : xb + 1][m] = col
                self.emi[z, ya : yb + 1, xa : xb + 1][m] = bool(emissive)
                self.mat[z, ya : yb + 1, xa : xb + 1][m] = int(material) & 3
            else:
                self.occ[z, ya : yb + 1, xa : xb + 1][m] = False
                self.emi[z, ya : yb + 1, xa : xb + 1][m] = False
                self.mat[z, ya : yb + 1, xa : xb + 1][m] = MAT_MATTE

    def foliage_tuft(
        self,
        cx: float,
        cy: float,
        cz: float,
        rx: float,
        ry: float,
        rz: float,
        col_main,
        col_hi=None,
        col_sh=None,
        *,
        seed: int = 1,
        jitter: float = 0.36,
        material: int = MAT_MATTE,
    ):
        """Sculpt an organic notched pixel-art leaf, moss, or canopy cluster (never a rigid sphere)."""
        xa = max(0, int(math.floor(cx - rx)))
        xb = min(self.W - 1, int(math.ceil(cx + rx)))
        ya = max(0, int(math.floor(cy - ry)))
        yb = min(self.L - 1, int(math.ceil(cy + ry)))
        za = max(0, int(math.floor(cz - rz)))
        zb = min(self.H - 1, int(math.ceil(cz + rz)))
        if xa > xb or ya > yb or za > zb:
            return
        if col_hi is None:
            col_hi = tuple(min(255, int(c * 1.24 + 12)) for c in col_main)
        if col_sh is None:
            col_sh = tuple(max(0, int(c * 0.68 - 6)) for c in col_main)
        zz, yy, xx = np.mgrid[za : zb + 1, ya : yb + 1, xa : xb + 1]
        dx = (xx - cx) / max(1.0, float(rx))
        dy = (yy - cy) / max(1.0, float(ry))
        dz = (zz - cz) / max(1.0, float(rz))
        j = (_hash3(xx, yy, zz, seed) - 0.5) * jitter
        m = (dx * dx + dy * dy + dz * dz + j) <= 0.92
        hi = m & (zz >= zb - 1) & (yy <= cy)
        sh = m & ~hi & ((yy > cy + ry * 0.3) | (zz < cz))
        mid = m & ~hi & ~sh

        sl_occ = self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_rgb = self.rgb[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_emi = self.emi[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_mat = self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1]
        sl_occ[m] = True
        sl_rgb[mid] = col_main
        sl_rgb[hi] = col_hi
        sl_rgb[sh] = col_sh
        sl_emi[m] = False
        sl_mat[m] = int(material) & 3

    def engrave(
        self,
        x0,
        x1,
        y0,
        y1,
        z0,
        z1,
        col,
        *,
        axis: str = "x",
        step: int = 3,
        width: int = 1,
        material: int | None = None,
    ):
        """Paint repeating vents, speaker grilles, or etched lines onto occupied voxels in a region."""
        xa = max(0, int(math.floor(min(x0, x1))))
        xb = min(self.W - 1, int(math.ceil(max(x0, x1))))
        ya = max(0, int(math.floor(min(y0, y1))))
        yb = min(self.L - 1, int(math.ceil(max(y0, y1))))
        za = max(0, int(math.floor(min(z0, z1))))
        zb = min(self.H - 1, int(math.ceil(max(z0, z1))))
        if xa > xb or ya > yb or za > zb:
            return
        step = max(1, int(step))
        width = max(1, int(width))
        zz, yy, xx = np.mgrid[za : zb + 1, ya : yb + 1, xa : xb + 1]
        if axis == "x":
            stripe = ((xx - xa) % step) < width
        elif axis == "y":
            stripe = ((yy - ya) % step) < width
        else:
            stripe = ((zz - za) % step) < width
        sl_occ = self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1]
        m = sl_occ & stripe
        self.rgb[za : zb + 1, ya : yb + 1, xa : xb + 1][m] = col
        if material is not None:
            self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1][m] = int(material) & 3

    def apply_patina(
        self,
        col,
        *,
        x0=None,
        x1=None,
        y0=None,
        y1=None,
        z0=None,
        z1=None,
        scale: float = 0.14,
        threshold: float = 0.64,
        seed: int = 1,
        material: int | None = None,
    ):
        """Apply smooth organic weathering/patina patches onto occupied voxels (zero boxy noise)."""
        xa = 0 if x0 is None else max(0, int(math.floor(x0)))
        xb = self.W - 1 if x1 is None else min(self.W - 1, int(math.ceil(x1)))
        ya = 0 if y0 is None else max(0, int(math.floor(y0)))
        yb = self.L - 1 if y1 is None else min(self.L - 1, int(math.ceil(y1)))
        za = 0 if z0 is None else max(0, int(math.floor(z0)))
        zb = self.H - 1 if z1 is None else min(self.H - 1, int(math.ceil(z1)))
        if xa > xb or ya > yb or za > zb:
            return
        zz, yy, xx = np.mgrid[za : zb + 1, ya : yb + 1, xa : xb + 1].astype(np.float32)
        ph = float(seed) * 1.37
        field = (
            np.sin(xx * scale + yy * scale * 0.55 + ph) * 0.38
            + np.sin(xx * scale * 0.45 - yy * scale * 0.82 + zz * scale * 0.6 + ph * 1.7) * 0.34
            + np.cos(xx * scale * 1.65 + yy * scale * 1.35 - zz * scale * 0.9 - ph) * 0.28
        ) * 0.5 + 0.5
        sl_occ = self.occ[za : zb + 1, ya : yb + 1, xa : xb + 1]
        m = sl_occ & (field >= threshold)
        self.rgb[za : zb + 1, ya : yb + 1, xa : xb + 1][m] = col
        if material is not None:
            self.mat[za : zb + 1, ya : yb + 1, xa : xb + 1][m] = int(material) & 3

    def bevel_edges(self, passes: int = 1):
        """Trim sharp exposed outer box corners into crisp pixel chamfers without eroding thin parts."""
        for _ in range(max(1, int(passes))):
            occ = self.occ
            p = np.pad(occ, 1, mode="constant", constant_values=False)
            nx = p[1:-1, 1:-1, :-2].astype(np.uint8) + p[1:-1, 1:-1, 2:].astype(np.uint8)
            ny = p[1:-1, :-2, 1:-1].astype(np.uint8) + p[1:-1, 2:, 1:-1].astype(np.uint8)
            nz = p[:-2, 1:-1, 1:-1].astype(np.uint8) + p[2:, 1:-1, 1:-1].astype(np.uint8)
            # Only trim true 3-axis outer corners (one neighbor on each of x, y, z -> total 3)
            # so flat faces, edges, and thin 2px posts stay completely intact.
            corner = occ & (nx == 1) & (ny == 1) & (nz == 1)
            self.occ[corner] = False
            self.emi[corner] = False
            self.mat[corner] = MAT_MATTE

    def shade_surface(self, warm_top: float = 1.14, cool_shadow: float = 0.76, z_ao_min: float = 0.85):
        """Apply crisp 3-tone hue-shifted directional shading while respecting emissive & chrome/glass."""
        occ = self.occ & ~self.emi
        H, L, W = self.H, self.L, self.W
        top_open = np.zeros_like(self.occ)
        top_open[-1] = True
        top_open[:-1] = ~self.occ[1:]
        left_open = np.zeros_like(self.occ)
        left_open[:, :, 0] = True
        left_open[:, :, 1:] = ~self.occ[:, :, :-1]
        right_open = np.zeros_like(self.occ)
        right_open[:, :, -1] = True
        right_open[:, :, :-1] = ~self.occ[:, :, 1:]
        bot_open = np.zeros_like(self.occ)
        bot_open[0] = True
        bot_open[1:] = ~self.occ[:-1]

        rgb = self.rgb.astype(np.float32)
        gloss = (self.mat == MAT_CHROME) | (self.mat == MAT_GLASS)
        m_top = occ & top_open
        top_boost = np.where(gloss[m_top], warm_top + 0.08, warm_top)
        rgb[m_top, 0] = np.clip(rgb[m_top, 0] * top_boost + 9, 0, 255)
        rgb[m_top, 1] = np.clip(rgb[m_top, 1] * (top_boost - 0.02) + 7, 0, 255)
        rgb[m_top, 2] = np.clip(rgb[m_top, 2] * (top_boost - 0.07) + 3, 0, 255)

        m_sh = occ & ~top_open & (right_open | bot_open) & ~left_open
        rgb[m_sh, 0] = np.clip(rgb[m_sh, 0] * cool_shadow - 4, 0, 255)
        rgb[m_sh, 1] = np.clip(rgb[m_sh, 1] * (cool_shadow + 0.03) - 3, 0, 255)
        rgb[m_sh, 2] = np.clip(rgb[m_sh, 2] * (cool_shadow + 0.11) + 2, 0, 255)

        m_left = occ & ~top_open & left_open & ~right_open
        rgb[m_left, 0] = np.clip(rgb[m_left, 0] * 1.05 + 3, 0, 255)
        rgb[m_left, 1] = np.clip(rgb[m_left, 1] * 1.04 + 2, 0, 255)

        z_ao = np.linspace(z_ao_min, 1.02, H, dtype=np.float32)[:, None, None]
        rgb[occ] = np.clip(rgb[occ] * z_ao.repeat(L, axis=1).repeat(W, axis=2)[occ, None], 0, 255)
        self.rgb = rgb.astype(np.uint8)

    def to_rgba_volume(self) -> np.ndarray:
        vol = np.zeros((self.H, self.L, self.W, 4), dtype=np.uint8)
        vol[self.occ, :3] = self.rgb[self.occ]
        vol[self.occ, 3] = 255
        return vol

    def to_emissive_volume(self) -> np.ndarray:
        vol = np.zeros((self.H, self.L, self.W, 4), dtype=np.uint8)
        m = self.occ & self.emi
        vol[m, :3] = self.rgb[m]
        vol[m, 3] = 255
        return vol

    def to_material_volume(self) -> np.ndarray:
        vol = np.zeros((self.H, self.L, self.W, 4), dtype=np.uint8)
        vol[self.occ, :3] = _MAT_LUT[self.mat[self.occ]]
        vol[self.occ, 3] = 255
        return vol


def compute_normals(vol: np.ndarray) -> np.ndarray:
    """Estimate crisp outward 3D unit normals per occupied voxel, packed as RGBA uint8.

    Blends immediate 6-neighbor gradients with a 3x3x3 Sobel kernel so curved hulls stay
    smooth while crisp edges stay sharp, and falls back to exposed-face orientation on
    thin 1-voxel-thick plates/fins where opposite empty sides would otherwise cancel out.
    """
    occ = (vol[..., 3] > 0).astype(np.float32)
    p = np.pad(occ, 1, mode="constant", constant_values=0.0)

    def smooth_x(a: np.ndarray) -> np.ndarray:
        return a[:, :, :-2] + 2.0 * a[:, :, 1:-1] + a[:, :, 2:]

    def smooth_y(a: np.ndarray) -> np.ndarray:
        return a[:, :-2, :] + 2.0 * a[:, 1:-1, :] + a[:, 2:, :]

    def smooth_z(a: np.ndarray) -> np.ndarray:
        return a[:-2, :, :] + 2.0 * a[1:-1, :, :] + a[2:, :, :]

    # Smooth 3x3x3 Sobel gradient (range [-16, +16]) + crisp immediate 6-neighbor gradient
    snz = smooth_x(smooth_y(p[:-2, :, :] - p[2:, :, :]))
    sny = smooth_x(smooth_z(p[:, :-2, :] - p[:, 2:, :]))
    snx = smooth_y(smooth_z(p[:, :, :-2] - p[:, :, 2:]))

    gnz = p[:-2, 1:-1, 1:-1] - p[2:, 1:-1, 1:-1]
    gny = p[1:-1, :-2, 1:-1] - p[1:-1, 2:, 1:-1]
    gnx = p[1:-1, 1:-1, :-2] - p[1:-1, 1:-1, 2:]

    nx = snx * 0.125 + gnx * 0.75
    ny = sny * 0.125 + gny * 0.75
    nz = snz * 0.125 + gnz * 0.75

    mag = np.sqrt(nx * nx + ny * ny + nz * nz)
    zero = mag < 1e-4
    # On symmetric 1-voxel-thick vertical fins/blades where opposite empty faces cancel out,
    # detect which axis is open on both sides so thin parts keep a directional rim normal.
    if zero.any():
        open_x = (p[1:-1, 1:-1, :-2] == 0) & (p[1:-1, 1:-1, 2:] == 0)
        open_y = (p[1:-1, :-2, 1:-1] == 0) & (p[1:-1, 2:, 1:-1] == 0)
        open_z = (p[:-2, 1:-1, 1:-1] == 0) & (p[2:, 1:-1, 1:-1] == 0)
        nx = np.where(zero & open_x & ~open_z, 0.7071, nx)
        ny = np.where(zero & open_y & ~open_x & ~open_z, 0.7071, ny)
        nz = np.where(zero, np.where((open_x | open_y) & ~open_z, 0.7071, 1.0), nz)
        mag = np.sqrt(nx * nx + ny * ny + nz * nz)
        mag = np.where(mag < 1e-5, 1.0, mag)
    nx /= mag
    ny /= mag
    nz /= mag

    out = np.zeros_like(vol)
    solid = vol[..., 3] > 0
    out[solid, 0] = np.clip(np.round((nx[solid] * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    out[solid, 1] = np.clip(np.round((ny[solid] * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    out[solid, 2] = np.clip(np.round((nz[solid] * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    out[solid, 3] = 255
    return out
