"""Shared grid, palette and mask helpers for sculpting toys (see build_sprites.py)."""
from __future__ import annotations

import numpy as np

from voxel import MAT_CHROME, MAT_GLASS, MAT_SATIN, VoxelVolume  # noqa: F401

N = 64
C = (N - 1) * 0.5  # every toy spins about x = y = 31.5
Z, Y, X = np.mgrid[0:N, 0:N, 0:N].astype(np.float32)

BRASS = (232, 176, 62)
BRASS_DK = (176, 118, 40)
STEEL = (196, 206, 222)
STEEL_DK = (120, 130, 152)
IRON = (62, 66, 84)
IRON_DK = (40, 42, 58)
RUBBER = (44, 46, 60)
PAPER = (250, 246, 232)


def volume() -> VoxelVolume:
    return VoxelVolume(N, N, N)


def fill(v, mask, col, mat=0, glow=False):
    v.occ |= mask
    tint(v, mask, col, mat, glow)


def tint(v, mask, col, mat=None, glow=None):
    """Recolour voxels that are already solid."""
    m = mask & v.occ
    v.rgb[m] = col
    if mat is not None:
        v.mat[m] = mat
    if glow is not None:
        v.emi[m] = glow


def carve(v, mask):
    v.occ &= ~mask
    v.emi &= ~mask
    v.mat[mask] = 0


def rrect(u, w, u0, u1, w0, w1, r):
    """Signed distance to a rounded rectangle in any two axes."""
    r = min(r, (u1 - u0) / 2, (w1 - w0) / 2)
    qu = np.abs(u - (u0 + u1) / 2) - (u1 - u0) / 2 + r
    qw = np.abs(w - (w0 + w1) / 2) - (w1 - w0) / 2 + r
    return np.hypot(np.maximum(qu, 0), np.maximum(qw, 0)) + np.minimum(np.maximum(qu, qw), 0) - r


def stroke(u, w, a, b):
    """Distance to the segment a-b in any two axes."""
    ab = np.array(b, float) - np.array(a, float)
    t = np.clip(((u - a[0]) * ab[0] + (w - a[1]) * ab[1]) / float(ab @ ab), 0, 1)
    return np.hypot(u - a[0] - t * ab[0], w - a[1] - t * ab[1])


def span(a, lo, hi):
    return (a >= lo) & (a <= hi)


def inset(mask2d, steps):
    """How many erosions each cell of a 2D mask survives (a cheap interior distance)."""
    depth = np.zeros(mask2d.shape, np.float32)
    cur = mask2d.copy()
    for i in range(steps):
        depth += cur
        p = np.pad(cur, 1)
        cur = cur & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        if i % 2:
            cur &= p[:-2, :-2] & p[2:, 2:] & p[:-2, 2:] & p[2:, :-2]
    return depth


def stroke_path(u, w, points):
    """Distance to a polyline in any two axes, for lettering."""
    return np.minimum.reduce([stroke(u, w, a, b) for a, b in zip(points, points[1:])])


def rod(a, b):
    """Distance to the 3D segment a-b."""
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1] + (Z - a[2]) * ab[2]) / float(ab @ ab), 0, 1)
    return np.sqrt((X - a[0] - t * ab[0]) ** 2 + (Y - a[1] - t * ab[1]) ** 2 + (Z - a[2] - t * ab[2]) ** 2)


def ball(cx, cy, cz):
    return np.sqrt((X - cx) ** 2 + (Y - cy) ** 2 + (Z - cz) ** 2)


def turned(u, w, angle, cu=C, cw=C):
    """Coordinates of any two axes rotated by `angle` about (cu, cw)."""
    c, s = np.cos(angle), np.sin(angle)
    return c * (u - cu) + s * (w - cw), -s * (u - cu) + c * (w - cw)
