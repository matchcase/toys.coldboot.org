#!/usr/bin/env python3
"""Sculpts every toy and wallpaper tile on toys.coldboot.org.

    python3 scripts/build_sprites.py            # everything
    python3 scripts/build_sprites.py nom skid   # just these toys
    python3 scripts/build_sprites.py wallpapers # just the tiles

Each toy is sculpted in a 64x64x64 VoxelVolume (z up, +y is the front, x right) and saved as
one indexed PNG with three rows of the same horizontal slice strip, ground slice first:

    row 0  albedo
    row 1  surface normals
    row 2  R = material id * 85, B = 255 where the voxel glows

Transparent parts go to `<name>_glass.png` in the same format. `toys.json` lists the sizes.
Needs numpy and Pillow.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from more_toys import MORE_TOYS  # noqa: E402
from sculpt import *  # noqa: E402,F403
from voxel import VoxelVolume, compute_normals  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SPRITES = ROOT / "assets" / "sprites"
WALLPAPERS = ROOT / "assets" / "wallpapers"

# --------------------------------------------------------------------------- the toys


def memlambda():
    """Crystal lambda shield: gold rim, faceted indigo field, glowing lambda on both faces."""
    v = volume()
    x, z = X[:, 0, :], Z[:, 0, :]
    dx = np.abs(x - C)
    u = np.clip((31 - z) / 29, 0, 1)
    half = 23 * np.cos(np.pi / 2 * u**1.25)
    top = 54 - 3.4 * np.sin(np.pi * np.clip(dx / 23, 0, 1))
    face = (dx <= half) & (z <= top) & (z >= 2)
    d = inset(face, 16)
    thick = np.where(d <= 1, 4, np.where(d <= 4, 6, 3.6 + np.clip((d - 5) / 6, 0, 1) * 1.6))
    solid = face[:, None, :] & (np.abs(Y - C) <= thick[:, None, :])
    d3 = np.repeat(d[:, None, :], N, 1)
    fill(v, solid, (74, 70, 200), MAT_GLASS)
    # Cut-crystal facets: every quadrant catches a different tone.
    left, upper = X < C, Z > 31
    tint(v, left & upper, (112, 112, 240))
    tint(v, ~left & upper, (80, 78, 214))
    tint(v, left & ~upper, (66, 60, 184))
    tint(v, ~left & ~upper, (50, 44, 150))
    ridge = np.abs((np.abs(X - C) * 1.05) + np.abs(Z - 31) * 0.9 - 21) < 1.1
    tint(v, ridge, (150, 160, 255))
    tint(v, d3 <= 4, BRASS, MAT_CHROME)
    tint(v, d3 <= 1, BRASS_DK, MAT_SATIN)
    tint(v, (d3 == 5), (38, 32, 112), 0)
    lam = np.minimum.reduce([
        stroke(X, Z, (21.5, 45), (25.5, 45)),
        stroke(X, Z, (25.5, 45), (40.5, 14)),
        stroke(X, Z, (31.5, 32.5), (22, 14)),
        stroke(X, Z, (40.5, 14), (43, 14)),
    ])
    for front in (True, False):
        glyph = lam if front else lam[:, :, ::-1]
        side = (Y > C) if front else (Y < C)
        depth = np.abs(Y - C)
        fill(v, side & (glyph <= 3.3) & (depth <= 6.6) & (depth > 2), (206, 118, 36), MAT_SATIN)
        fill(v, side & (glyph <= 2.3) & (depth <= 7.6) & (depth > 2), (255, 222, 112), 0, True)
    return v, None


def plato_oversight():
    """Brass lantern with glass panes and a burning prism crystal inside."""
    v, g = volume(), volume()
    ax, ay = np.abs(X - C), np.abs(Y - C)
    sq = np.maximum(ax, ay)
    bronze, bronze_hi, bronze_dk = (156, 92, 52), (214, 142, 70), (104, 58, 46)
    # Feet, stepped plinth
    fill(v, (np.hypot(ax - 13, ay - 13) <= 3.2) & (Z <= 2), bronze_dk, MAT_SATIN)
    fill(v, (rrect(X, Y, 13, 50, 13, 50, 3) <= 0) & span(Z, 3, 6), bronze, MAT_SATIN)
    tint(v, (Z == 6) & (sq > 16), bronze_hi)
    fill(v, (rrect(X, Y, 16, 47, 16, 47, 2) <= 0) & span(Z, 7, 9), bronze_dk, MAT_SATIN)
    # Corner posts + mid rail
    fill(v, (ax >= 12) & (ay >= 12) & (sq <= 15) & span(Z, 10, 37), bronze_hi, MAT_CHROME)
    tint(v, (ax >= 12) & (ay >= 12) & (sq <= 15) & ((Z % 9) == 1), bronze_dk)
    # Roof: swept pyramid, eave, cap, carry ring
    fill(v, (rrect(X, Y, 12, 51, 12, 51, 3) <= 0) & span(Z, 38, 40), bronze_hi, MAT_CHROME)
    slope = 18 - (Z - 41) * 1.75 + np.maximum(0, Z - 46) * 0.7
    fill(v, (sq <= slope) & span(Z, 41, 50), bronze, MAT_SATIN)
    tint(v, (np.abs(ax - ay) <= 1.0) & span(Z, 41, 50), bronze_hi)
    # One vent per side leaks light
    tint(v, span(Z, 43, 44) & (np.minimum(ax, ay) <= 3.6) & (sq > slope - 2.2), (255, 196, 84), 0, True)
    fill(v, (np.hypot(ax, ay) <= 3.6) & span(Z, 50, 52), bronze_hi, MAT_CHROME)
    ring = np.hypot(np.hypot(X - C, Z - 57) - 5, Y - C)
    fill(v, (ring <= 1.5), bronze_hi, MAT_CHROME)
    # The prism: a double-ended hexagonal crystal, hotter towards its heart
    hexd = np.maximum(ax * 0.866 + ay * 0.5, ay)
    r = 7.4 * np.clip(np.minimum((Z - 10) / 8, (38 - Z) / 11), 0, 1)
    crystal = (hexd <= r) & span(Z, 10, 37)
    fill(v, crystal, (255, 150, 44), 0, True)
    facet = np.floor((np.arctan2(Y - C, X - C) + np.pi) / (np.pi / 3)).astype(int) % 6
    for k, tone in enumerate([(255, 214, 96), (238, 104, 48), (255, 176, 58), (255, 236, 160), (232, 92, 60), (255, 196, 76)]):
        tint(v, crystal & (facet == k), tone)
    tint(v, crystal & (hexd > r - 1.2) & (np.abs(np.mod(np.arctan2(Y - C, X - C) + np.pi / 6, np.pi / 3) - np.pi / 6) < 0.1), (255, 250, 220))
    tint(v, (sq <= 12) & (Z == 9), (96, 52, 48))
    tint(v, (np.hypot(ax, ay) <= 9.5) & (Z == 9), (214, 112, 48), 0, True)
    tint(v, (np.hypot(ax, ay) <= 6) & (Z == 9), (255, 196, 92), 0, True)
    # Panes
    pane = (sq >= 13.5) & (sq <= 14.5) & span(Z, 10, 37)
    fill(g, pane & ~v.occ, (255, 214, 140), MAT_GLASS)
    along = np.where(ax > ay, Y, X)
    glint = pane & ((np.abs((along - 20) - (Z - 22) * 0.8) < 1.1) | (np.abs((along - 25) - (Z - 22) * 0.8) < 0.6))
    tint(g, glint & span(Z, 16, 33), (255, 250, 226), 0, True)
    return v, g


def nom():
    """Beige CRT terminal with a glowing green (λ) prompt."""
    v = volume()
    beige, beige_dk, mint, mint_dk = (226, 210, 178), (184, 162, 134), (112, 208, 178), (60, 146, 132)
    # Foot and neck
    fill(v, (rrect(X, Y, 15, 48, 16, 49, 8) <= 0) & span(Z, 0, 2), beige_dk)
    fill(v, (rrect(X, Y, 17, 46, 18, 47, 8) <= 0) & (Z == 3), beige)
    fill(v, (np.hypot(X - C, Y - C) <= 8) & span(Z, 4, 7), beige_dk)
    # Tube housing tapers towards the back
    taper = np.clip((34 - Y) / 24, 0, 1) ** 1.3 * 9
    hump = rrect(X, Z, 0, 1, 0, 1, 0) * 0 + np.maximum(np.abs(X - C) - (21 - taper), np.abs(Z - 29.5) - (18.5 - taper))
    corner = (np.abs(X - C) - (21 - taper)) + (np.abs(Z - 29.5) - (18.5 - taper)) > -4
    fill(v, (hump <= 0) & ~corner & span(Y, 10, 34), beige_dk)
    tint(v, span(Y, 14, 30) & (Y % 3 == 0) & (np.abs(X - C) < 12) & (Z > 32), (112, 92, 88))
    tint(v, span(Y, 16, 29) & (Y % 3 == 0) & span(Z, 24, 38) & (np.abs(X - C) > 8), (112, 92, 88))
    tint(v, span(Y, 10, 12) & (np.abs(X - C) < 7) & span(Z, 24, 28), IRON_DK)
    # Front shell
    shell = rrect(X, Z, 7, 56, 8, 53, 5)
    fill(v, (shell <= 0) & span(Y, 33, 52), beige)
    fill(v, (shell <= -1.4) & (Y == 53), beige)
    tint(v, (shell <= 0) & span(Y, 36, 38), mint)
    tint(v, (shell <= 0) & (Y == 35), mint_dk)
    # Screen: recessed dark bezel, then the phosphor
    hole = rrect(X, Z, 12, 51, 19, 48, 4)
    carve(v, (hole <= 0) & (Y >= 51))
    tint(v, (hole <= 0) & (Y >= 48), (52, 54, 68))
    tint(v, (hole <= 1.2) & (hole > 0) & (Y >= 51), beige_dk)
    glass = rrect(X, Z, 14, 49, 21, 46, 4)
    fill(v, (glass <= 0) & (Y == 51), (12, 62, 48), 0, True)
    tint(v, (glass <= 0) & (Y == 51) & (Z % 2 == 0), (16, 76, 56))
    tint(v, (glass <= 0) & (glass > -1.4) & (Y == 51), (10, 44, 42))
    green = (140, 255, 160)
    prompt = np.minimum.reduce([
        stroke(X, Z, (25, 41), (27, 41)), stroke(X, Z, (27, 41), (34.5, 26)), stroke(X, Z, (30.6, 33.5), (24.5, 26)),
        np.where(X < 21.5, np.abs(np.hypot((X - 26.5) * 0.95, (Z - 33.5) * 0.72) - 8), 99),
        np.where(X > 37.5, np.abs(np.hypot((X - 32) * 0.95, (Z - 33.5) * 0.72) - 8), 99),
    ])
    tint(v, (Y == 51) & (prompt <= 1.3) & (glass <= -1.5), green)
    tint(v, (Y == 51) & span(X, 43, 46) & span(Z, 25, 27), green)
    # Control strip
    tint(v, (rrect(X, Z, 12, 30, 12, 15, 1) <= 0) & (Y >= 52), beige_dk)
    for bx, col in ((38, mint), (43, mint), (48, (236, 104, 86))):
        fill(v, (rrect(X, Z, bx, bx + 3, 12, 15, 1) <= 0) & span(Y, 52, 54), col)
    tint(v, span(X, 14, 19) & span(Z, 13, 14) & (Y >= 52), (255, 96, 80))
    tint(v, span(X, 21, 28) & span(Z, 13, 14) & (Y >= 52), mint)
    return v, None


def buildq():
    """Rust-orange steam locomotive with brass trim."""
    v = volume()
    rust, rust_dk, teal, teal_hi = (232, 98, 42), (178, 60, 40), (40, 96, 112), (64, 140, 148)
    ax = np.abs(X - C)
    boiler = np.hypot(X - C, Z - 25)
    fill(v, (ax <= 10) & span(Y, 5, 56) & span(Z, 9, 13), IRON)
    fill(v, (ax <= 12.5) & span(Y, 6, 57) & span(Z, 13, 14), rust_dk)
    # Boiler, bands, smokebox and door
    fill(v, (boiler <= 10.6) & span(Y, 26, 50), rust, MAT_SATIN)
    for by in (30, 38, 46):
        fill(v, (boiler <= 11.4) & span(Y, by, by + 1), BRASS, MAT_CHROME)
    fill(v, (boiler <= 11.4) & span(Y, 49, 56), IRON, MAT_SATIN)
    fill(v, (boiler <= 9) & (Y == 57), IRON_DK)
    tint(v, (boiler <= 11.4) & (boiler > 9.4) & (Y == 56), BRASS, MAT_CHROME)
    fill(v, (np.hypot(X - C, Z - 23) <= 3.2) & span(Y, 57, 58), BRASS, MAT_CHROME)
    # Headlamp
    fill(v, (np.hypot(X - C, Z - 33) <= 4.4) & span(Y, 54, 58), BRASS_DK, MAT_SATIN)
    fill(v, (np.hypot(X - C, Z - 33) <= 3.2) & (Y == 59), (255, 244, 180), 0, True)
    # Funnel, steam dome, whistle
    funnel = np.hypot(X - C, Y - 50)
    fill(v, (funnel <= 3.8) & span(Z, 35, 44), IRON_DK)
    fill(v, (funnel <= 4 + (Z - 42) * 0.62) & span(Z, 43, 48), IRON, MAT_SATIN)
    fill(v, (funnel <= 8) & span(Z, 49, 50), BRASS, MAT_CHROME)
    carve(v, (funnel <= 5) & (Z >= 48))
    tint(v, (funnel <= 5) & (Z == 47), (24, 22, 32), 0)
    dome = np.hypot(X - C, Y - 37)
    fill(v, (dome <= 5.2) & span(Z, 34, 38), BRASS, MAT_CHROME)
    fill(v, ((dome / 5.2) ** 2 + ((Z - 38) / 4.6) ** 2 <= 1) & (Z >= 38), BRASS, MAT_CHROME)
    # Cab with glowing windows and an arched roof
    fill(v, (rrect(X, Y, 18, 45, 5, 26, 2) <= 0) & span(Z, 14, 42), rust)
    tint(v, span(Z, 20, 21) & (Y <= 26), BRASS)
    tint(v, span(Z, 14, 15) & (Y <= 26), rust_dk)
    warm = (255, 208, 108)
    side = (rrect(Y, Z, 10, 21, 26, 37, 2) <= 0) & (ax >= 12)
    tint(v, (rrect(Y, Z, 9, 22, 25, 38, 2) <= 0) & (ax >= 12), BRASS)
    tint(v, side, warm, 0, True)
    tint(v, side & span(Y, 15, 16), BRASS, 0, False)
    for s in (-1, 1):
        front = rrect(X, Z, C + s * 9.5 - 2, C + s * 9.5 + 2, 32, 38, 1) <= 0
        tint(v, front & (Y >= 25), warm, 0, True)
    back = rrect(X, Z, 24, 39, 26, 37, 2) <= 0
    tint(v, back & (Y <= 6), warm, 0, True)
    roof = 46.5 - (ax / 17) ** 2 * 4
    fill(v, (ax <= 17) & span(Y, 2, 29) & (Z <= roof) & (Z >= roof - 3), teal, MAT_SATIN)
    tint(v, (Z >= 40) & span(Y, 2, 3) & (ax <= 17), teal_hi)
    tint(v, (Z >= 40) & span(Y, 28, 29) & (ax <= 17), teal_hi)
    # Wheels, spokes, coupling rods
    for wy, r in ((13, 7.4), (30, 7.4), (46, 7.4)):
        d = np.hypot(Y - wy, Z - 7.4)
        rim = (d <= r) & (ax >= 11.5) & (ax <= 15.5)
        fill(v, rim, IRON_DK)
        ang = np.arctan2(Z - 7.4, Y - wy)
        tint(v, (d <= r - 2) & (ax >= 14), rust_dk)
        tint(v, (d <= r - 2) & (ax >= 14) & (np.cos(ang * 4) > 0.2), (244, 142, 70))
        fill(v, (d <= 2) & (ax >= 14) & (ax <= 16.5), BRASS, MAT_CHROME)
    fill(v, span(Y, 13, 46) & span(Z, 5, 6) & (ax >= 16) & (ax <= 17), STEEL, MAT_CHROME)
    # Pilot (cowcatcher)
    reach = 57 + (13 - Z) * 0.42
    wedge = (Y <= reach - ax * 0.32) & (Y >= 55) & span(Z, 1, 12) & (ax <= 13)
    fill(v, wedge, rust_dk)
    tint(v, wedge & (np.floor(ax / 2) % 2 == 0), BRASS)
    fill(v, (ax <= 13) & span(Y, 56, 58) & span(Z, 12, 14), rust)
    return v, None


def perpetual_stew():
    """Cast-iron cauldron of amber stew over a small fire."""
    v = volume()
    r = np.hypot(X - C, Y - C)
    ang = np.arctan2(Y - C, X - C)
    iron, iron_hi = (72, 76, 98), (108, 114, 140)
    # Crossed logs and flames
    for a in (0.5, 0.5 + np.pi / 3, 0.5 + 2 * np.pi / 3):
        ux, uy = np.cos(a), np.sin(a)
        s = (X - C) * ux + (Y - C) * uy
        t = -(X - C) * uy + (Y - C) * ux
        log = (np.hypot(t, Z - 3) <= 2.9) & (np.abs(s) <= 17)
        fill(v, log, (124, 74, 46))
        tint(v, log & (np.abs(s) > 15.6), (222, 170, 104))
        tint(v, log & (np.abs(s) < 9), (74, 44, 44))
    flame = 9.5 * np.clip(1 - (Z - 4) / 13, 0, 1) * (1 + 0.28 * np.sin(ang * 5 + Z * 0.35))
    fill(v, (r <= flame) & span(Z, 4, 15), (255, 122, 40), 0, True)
    tint(v, (r <= flame) & span(Z, 4, 9) & (np.sin(ang * 5) > 0), (255, 206, 84))
    # Pot
    pot = ((r / 22) ** 2 + ((Z - 29) / 17.5) ** 2) <= 1
    fill(v, pot & (Z <= 41), iron, MAT_SATIN)
    tint(v, pot & span(Z, 28, 29), iron_hi)
    tint(v, pot & (Z <= 16), IRON_DK)
    for a in (np.pi / 2, np.pi / 2 + 2 * np.pi / 3, np.pi / 2 - 2 * np.pi / 3):
        px, py = C + 15.5 * np.cos(a), C + 15.5 * np.sin(a)
        v.tapered_limb((px, py, 19), (px + 3.5 * np.cos(a), py + 3.5 * np.sin(a), 2), 3.4, 2.4, iron, material=MAT_SATIN)
    rim = np.hypot(r - 18.5, (Z - 42) * 0.9)
    fill(v, rim <= 2.9, iron_hi, MAT_SATIN)
    carve(v, (r <= 16.4) & (Z >= 40))
    # Stew: swirl, bubbles, carrots, greens
    top = (r <= 17) & span(Z, 37, 40)
    fill(v, top, (238, 138, 34), 0, True)
    swirl = np.sin(ang * 2 + r * 0.42)
    tint(v, top & (swirl > 0.45), (255, 176, 58))
    tint(v, top & (swirl < -0.72), (212, 104, 28))
    for bx, by, br in ((-7, 6, 4.2), (5, 9, 2.8), (9, -2, 3.8), (-3, -8, 3.0)):
        b = np.sqrt((X - C - bx) ** 2 + (Y - C - by) ** 2 + (Z - 40.5) ** 2)
        fill(v, b <= br, (255, 204, 92), 0, True)
        tint(v, (b <= br) & (Z >= 40.5 + br * 0.55), (255, 242, 180))
    for cx, cy in ((0, 1), (-11, -3), (12, 6)):
        c = (np.hypot(X - C - cx, Y - C - cy) <= 2.6) & span(Z, 39, 42)
        fill(v, c, (255, 96, 48))
    for cx, cy in ((2, -4), (-5, 12), (-12, 3), (7, 3)):
        fill(v, (np.hypot(X - C - cx, Y - C - cy) <= 1.6) & span(Z, 40, 42), (112, 200, 78))
    # Ring handles
    for s in (-1, 1):
        hx = C + s * 24
        d = np.hypot(np.hypot(X - hx, Z - 34) - 4.4, Y - C)
        fill(v, (d <= 1.5) & ((X - C) * s > 19), BRASS, MAT_CHROME)
        fill(v, (np.abs(Y - C) <= 2.6) & (np.abs(X - (C + s * 21)) <= 1.6) & span(Z, 36, 40), iron_hi, MAT_SATIN)
    # Wooden ladle
    v.tapered_limb((25, 26, 40), (13, 16, 61), 1.9, 2.3, (198, 130, 70))
    v.tapered_limb((13.6, 16.5, 60), (12.6, 15.6, 61.5), 2.8, 2.8, (232, 172, 100))
    return v, None


def skid():
    """Cobalt tool tote: yellow trim, wrench badge, tools poking out."""
    v = volume()
    cobalt, cobalt_dk, yellow = (44, 92, 224), (30, 58, 160), (255, 204, 48)
    ax = np.abs(X - C)
    # Tray
    fill(v, (rrect(X, Y, 5, 58, 15, 48, 3) <= 0) & span(Z, 1, 22), cobalt, MAT_SATIN)
    carve(v, (rrect(X, Y, 8, 55, 18, 45, 2) <= 0) & (Z >= 17))
    tint(v, (rrect(X, Y, 8, 55, 18, 45, 2) <= 0) & (Z == 16), (26, 34, 82), 0)
    fill(v, (rrect(X, Y, 4, 59, 14, 49, 3) <= 0) & span(Z, 0, 3), yellow)
    tint(v, span(Z, 20, 22), yellow)
    tint(v, (Z == 19), cobalt_dk)
    for fx in (9, 53):
        fill(v, (np.hypot(X - fx, np.abs(Y - C) - 13) <= 2.4) & (Z <= 0), RUBBER)
    # Gable ends and carry bar
    gable = 16 - np.maximum(0, Z - 22) * 0.62
    end = (ax >= 23.5) & (ax <= 26.5) & (np.abs(Y - C) <= gable) & span(Z, 18, 44)
    fill(v, end & (gable >= 5), cobalt, MAT_SATIN)
    top = (ax >= 23.5) & (ax <= 26.5) & (np.hypot(Y - C, Z - 41) <= 5)
    fill(v, top, cobalt, MAT_SATIN)
    fill(v, (ax <= 28.5) & (np.hypot(Y - C, Z - 41) <= 2.7), yellow, MAT_SATIN)
    tint(v, (ax <= 13) & (np.hypot(Y - C, Z - 41) <= 3), (48, 50, 66), 0)
    fill(v, (ax <= 13) & (np.hypot(Y - C, Z - 41) <= 3.3), (60, 62, 82))
    tint(v, (ax <= 13) & (Z >= 38) & (X % 4 == 0) & (np.abs(Y - C) <= 4), (38, 40, 56))
    # Badge: a double-ended wrench on both long sides
    for front in (True, False):
        side = (Y > C) if front else (Y < C)
        xx = X if front else (N - 1 - X)
        ends = np.hypot(np.abs(xx - C) - 9, Z - 11.5)
        jaw = (np.abs(Z - 11.5) <= 1.3) & (np.abs(xx - C) > 9)
        wrench = ((ends <= 4.6) & ~jaw) | ((np.abs(xx - C) <= 8) & (np.abs(Z - 11.5) <= 1.7))
        fill(v, side & wrench & (np.abs(Y - C) <= 17.6) & (np.abs(Y - C) >= 14), yellow)
        for cx in (12, 51):  # latches
            fill(v, side & (rrect(xx, Z, cx - 2, cx + 2, 9, 18, 1) <= 0) & (np.abs(Y - C) <= 17.6) & (np.abs(Y - C) >= 14), STEEL, MAT_CHROME)
            tint(v, side & span(xx, cx - 1, cx + 1) & span(Z, 11, 12) & (np.abs(Y - C) >= 16.4), STEEL_DK)
    # Screwdriver, handle up
    sx, sy = 17, 40
    d = np.hypot(X - sx, Y - sy)
    fill(v, (d <= 1.5) & span(Z, 17, 31), STEEL, MAT_CHROME)
    fill(v, (d <= 3.7) & span(Z, 31, 47), (238, 66, 62), MAT_SATIN)
    tint(v, (d <= 3.7) & span(Z, 35, 36), yellow)
    tint(v, (d > 2.6) & (d <= 3.7) & span(Z, 38, 45) & (np.cos(np.arctan2(Y - sy, X - sx) * 5) > 0.55), (172, 34, 58))
    fill(v, (d <= 2.6) & (Z == 48), (238, 66, 62))
    # Open-ended wrench
    wx = 45
    flat = span(Y, 38, 41)
    fill(v, flat & (np.abs(X - wx) <= 2.4) & span(Z, 17, 46), STEEL, MAT_CHROME)
    fill(v, span(Y, 37, 42) & (np.hypot(X - wx, Z - 49) <= 7), STEEL, MAT_CHROME)
    carve(v, span(Y, 36, 43) & (np.abs(X - wx) <= 2.4) & (Z >= 48))
    tint(v, flat & (np.abs(X - wx) <= 0.9) & span(Z, 28, 42), STEEL_DK)
    # Hammer
    hx, hy = 23, 22
    fill(v, (np.hypot(X - hx, Y - hy) <= 2) & span(Z, 17, 47), (216, 146, 78))
    fill(v, span(X, hx - 5, hx + 8) & (np.hypot(Y - hy, Z - 49) <= 3.6), STEEL_DK, MAT_SATIN)
    fill(v, span(X, hx - 8, hx - 5) & (np.hypot(Y - hy, Z - 49) <= 4.4), STEEL, MAT_CHROME)
    # Pencil
    px, py = 42, 23
    fill(v, (np.hypot(X - px, Y - py) <= 2.3) & span(Z, 17, 44), (255, 150, 40))
    fill(v, (np.hypot(X - px, Y - py) <= 2.3 * (51 - Z) / 7) & span(Z, 45, 50), (250, 214, 160))
    tint(v, (np.hypot(X - px, Y - py) <= 2.3) & span(Z, 49, 50), (48, 44, 60))
    return v, None


def joyce():
    """Crimson typewriter mid-sentence, ivory keys and a fresh page."""
    v = volume()
    red, red_dk, ivory, ink = (206, 44, 66), (138, 26, 60), (252, 240, 210), (70, 66, 92)
    ax = np.abs(X - C)
    # Body: tall carriage deck at the back, sloping keyboard at the front
    deck = np.where(Y <= 31, 24.0, 24.0 - (Y - 31) * 0.62)
    shape = rrect(X, Y, 7, 56, 9, 56, 6)
    fill(v, (shape <= 0) & (Z >= 2) & (Z <= deck), red, MAT_SATIN)
    tint(v, (shape <= 0) & (shape > -1.5) & (Z > deck - 1.2), (244, 104, 102))
    fill(v, (shape <= 0) & span(Z, 2, 4), red_dk)
    for fx in (12, 51):
        for fy in (14, 50):
            fill(v, (np.hypot(X - fx, Y - fy) <= 3) & (Z <= 1), RUBBER)
    tint(v, (Y <= 10) & (ax <= 15) & span(Z, 9, 18) & (Z % 3 == 0), red_dk)
    # Type basket
    basket = (np.hypot(X - C, (Y - 25) * 1.05) <= 12) & (Y >= 25)
    carve(v, basket & (Z >= 20))
    tint(v, basket & span(Z, 17, 19), (48, 44, 62), 0)
    spoke = np.cos(np.arctan2(Y - 23, X - C) * 22) > 0.35
    fill(v, basket & (Z == 20) & spoke & (np.hypot(X - C, Y - 25) <= 11), STEEL_DK, MAT_SATIN)
    # Ribbon spools
    for s in (-1, 1):
        d = np.hypot(X - (C + s * 17.5), Y - 28)
        fill(v, (d <= 4.6) & span(Z, 24, 26), IRON, MAT_SATIN)
        fill(v, (d <= 2) & span(Z, 26, 28), BRASS, MAT_CHROME)
    # Key bed and four rows of keys
    bed = (rrect(X, Y, 10, 53, 38, 54, 2) <= 0)
    carve(v, bed & (Z > deck - 2.4))
    tint(v, bed & (Z > deck - 3.6), (58, 36, 58), 0)
    for i, ky in enumerate((40, 44, 48, 52)):
        base = 24 - (ky - 31) * 0.62 - 2.4
        for k in range(9 if i % 2 else 10):
            kx = 13.5 + k * 4 + (2 if i % 2 else 0)
            key = (np.abs(X - kx) <= 1.1) & (np.abs(Y - ky) <= 1.1)
            col = (255, 176, 60) if (i, k) in ((1, 0), (2, 9)) else ivory
            fill(v, key & (Z >= base - 1) & (Z <= base + 2.4), col)
    fill(v, span(X, 20, 43) & span(Y, 55, 57) & span(Z, 7, 9), ivory)
    # Carriage: platen, knobs, rail, return lever
    fill(v, (ax <= 23) & span(Y, 13, 23) & span(Z, 24, 27), IRON, MAT_SATIN)
    fill(v, (ax <= 26) & (np.hypot(Y - 18, Z - 30) <= 4.6), (54, 54, 74), MAT_SATIN)
    fill(v, (ax >= 26) & (ax <= 29.5) & (np.hypot(Y - 18, Z - 30) <= 4.2), BRASS, MAT_CHROME)
    v.tapered_limb((8, 21, 32), (4, 31, 38), 1.5, 1.5, STEEL, material=MAT_CHROME)
    v.tapered_limb((4, 31, 38), (4, 32, 38.5), 2.2, 2.2, ivory)
    # Page, curling back over the platen
    curl = 15.5 - np.clip((Z - 44) / 17, 0, 1) ** 2 * 6
    page = span(X, 15, 48) & (Y <= curl + 1) & (Y >= curl - 0.8) & span(Z, 31, 61)
    fill(v, page, PAPER)
    front = page & (Y > curl)
    fill(v, (ax <= 20) & (np.hypot(Y - 18, Z - 30) <= 5.4) & (np.hypot(Y - 18, Z - 30) > 4.4) & (Z >= 33), STEEL, MAT_CHROME)
    lines = {57: (19, 34, red), 53: (19, 44, ink), 50: (19, 41, ink), 47: (19, 44, ink), 44: (19, 38, ink), 41: (19, 43, ink), 38: (19, 30, ink)}
    for z, (a, b, col) in lines.items():
        words = np.ones_like(X, bool) if z == 57 else ((X * 7 + z * 3) % 19 > 3)
        tint(v, front & span(Z, z, z + (1 if z == 57 else 0)) & span(X, a, b) & words, col)
    return v, None


def tileex():
    """3x3x3 mosaic cube, top layer caught mid-twist."""
    v = volume()
    cell = 15
    half = cell * 1.5
    palette = [(238, 62, 70), (255, 148, 40), (255, 214, 60), (62, 190, 104), (50, 122, 236), (246, 246, 250)]
    faces = {
        "+y": [4, 4, 1, 2, 4, 0, 4, 3, 5], "-y": [3, 2, 3, 0, 3, 3, 1, 3, 4],
        "+x": [0, 5, 0, 0, 0, 2, 3, 0, 1], "-x": [1, 1, 4, 5, 1, 1, 1, 2, 0],
        "+z": [5, 2, 5, 3, 5, 0, 5, 4, 5], "-z": [2, 2, 2, 2, 2, 2, 2, 2, 2],
    }
    zc = (N - 1) * 0.5
    layer = np.clip(np.floor((Z - zc + half) / cell), 0, 2).astype(int)
    turn = np.where(layer == 2, np.radians(27), 0.0)
    lx = np.cos(turn) * (X - C) + np.sin(turn) * (Y - C)
    ly = -np.sin(turn) * (X - C) + np.cos(turn) * (Y - C)
    lz = Z - zc
    body = (np.maximum(np.maximum(np.abs(lx), np.abs(ly)), np.abs(lz)) <= half - 0.4)
    # Rounded cubies: cut the grooves between them
    def local(a):
        return np.mod(a + half, cell) - cell / 2

    gx, gy, gz = np.abs(local(lx)), np.abs(local(ly)), np.abs(local(lz))
    grooves = ((gx > 6.7).astype(int) + (gy > 6.7) + (gz > 6.7)) >= 2
    fill(v, body & ~grooves, (46, 46, 66), MAT_SATIN)

    def cell_of(a):
        return np.clip(np.floor((a + half) / cell), 0, 2).astype(int)

    for name, colours in faces.items():
        sign = 1 if name[0] == "+" else -1
        if name[1] == "y":
            depth, u, w = ly * sign, lx * sign, lz
        elif name[1] == "x":
            depth, u, w = lx * sign, -ly * sign, lz
        else:
            depth, u, w = lz * sign, lx, -ly
        on = body & ~grooves & (depth > half - 3.4)
        sticker = on & (rrect(np.abs(local(u)), np.abs(local(w)), -5.6, 5.6, -5.6, 5.6, 1.6) <= 0)
        cu, cw = cell_of(u), 2 - cell_of(w)
        idx = cw * 3 + cu
        for i, c in enumerate(colours):
            m = sticker & (idx == i)
            tint(v, m, palette[c], MAT_SATIN)
            # The centre tile of every face is a 2x2 checker, the smallest tiling there is.
            if i == 4:
                a, b = local(u), local(w)
                tint(v, m & (a * b > 0), palette[5] if c != 5 else palette[4])
    v.soft = True
    return v, None


def mirror():
    """Pepper's-ghost pyramid: a luminous portrait bust hovering in cyan glass over obsidian."""
    v, g = volume(), volume()
    ax, ay = np.abs(X - C), np.abs(Y - C)
    sq = np.maximum(ax, ay)
    cyan, obsidian = (88, 240, 255), (44, 40, 66)
    fill(v, (rrect(X, Y, 7, 56, 7, 56, 5) <= 0) & span(Z, 0, 2), (30, 28, 50), MAT_SATIN)
    fill(v, (rrect(X, Y, 6, 57, 6, 57, 5) <= 0) & span(Z, 3, 4), cyan, 0, True)
    fill(v, (rrect(X, Y, 6, 57, 6, 57, 5) <= 0) & span(Z, 5, 9), obsidian, MAT_GLASS)
    fill(v, (rrect(X, Y, 8, 55, 8, 55, 4) <= 0) & (Z == 10), (52, 46, 80), MAT_GLASS)
    r = np.hypot(X - C, Y - C)
    tint(v, (Z == 10) & (np.abs(r - 17) < 1.1), cyan, 0, True)
    tint(v, (Z == 10) & (r < 12), (38, 62, 140), 0, True)
    tint(v, (Z == 10) & (r < 7), (56, 122, 200), 0, True)
    # A clear frustum: glass faces, thin bright seams, and a lit rim where the tip is cut off
    top = 57
    edge = 21.5 - (Z - 11) * (16 / (top - 11))
    inside = (sq <= edge) & span(Z, 11, top)
    fill(g, inside & ((sq > edge - 1.4) | (Z == top)), (120, 226, 255), MAT_GLASS)
    along = np.where(ax > ay, Y, X) - C
    streak = (np.abs(along + 13 - (Z - 20) * 0.36) < 1.2) & span(Z, 14, 30)
    streak |= (np.abs(along + 10 - (Z - 20) * 0.36) < 0.6) & span(Z, 14, 21)
    tint(g, (sq > edge - 1.4) & streak, (236, 255, 255), 0, True)
    seam = inside & (ax > edge - 1.5) & (ay > edge - 1.5)
    fill(v, seam, (84, 206, 244), 0, True)
    fill(v, (sq <= edge + 0.4) & (sq > edge - 1.5) & (Z == 11), (64, 190, 230), 0, True)
    fill(v, inside & (sq > edge - 1.7) & (Z >= top - 1), (226, 255, 255), 0, True)
    # The portrait, lit from one side: every form gets a bright, a middle and a deep tone
    lit, mid, deep = (126, 226, 255), (48, 150, 228), (32, 84, 184)
    u, w = X - C, Y - C
    rise = np.clip((Z - 14) / 10, 0, 1)
    body = ((np.abs(u) / 12.6) ** 2.4 + (np.abs(w) / 6.8) ** 2 <= 1 - rise**2.6) & span(Z, 14, 24)
    neck = (np.hypot(u, w + 0.5) <= 3.9) & span(Z, 20, 29)
    fill(v, body | neck, mid, 0, True)
    glow = u * 0.6 + w * 0.3 + (Z - 19) * 0.9
    tint(v, (body | neck) & (glow > 3.5), lit)
    tint(v, (body | neck) & (glow < -3.5), deep)
    tint(v, body & (Z % 3 == 0) & (glow <= 3.5), (40, 116, 206))
    tint(v, neck & (Z >= 25), deep)
    # Head: an egg with a narrower jaw, under a banded cap of hair
    jaw = np.where(Z < 35, 1 - ((35 - Z) / 9.6) ** 2 * 0.4, 1)
    head = np.sqrt((u / (7.7 * jaw)) ** 2 + (w / (7.8 * jaw)) ** 2 + ((Z - 35.5) / 10.2) ** 2) <= 1
    fill(v, head, (178, 234, 255), 0, True)
    hair = head & ((Z >= 42) | (w < 0.4 - (Z - 35) * 0.1) | ((np.abs(u) > 5) & (Z > 31)))
    face = head & ~hair
    tint(v, face & (u < -2.6), (132, 206, 248))
    tint(v, face & (u > 0.6), (236, 252, 255))
    tint(v, hair, (20, 46, 124))
    tint(v, hair & (Z % 3 == 0) & (Z < 44), (40, 92, 188))
    # Eyes, nose, mouth
    front, dark = face & (w > 2), (18, 40, 104)
    tint(v, front & span(Z, 35, 36) & span(np.abs(u), 1.5, 3.5), dark)
    fill(v, (np.abs(u) <= 1) & span(Z, 32, 34) & (w > 4) & (w <= 8.4 - (Z - 32) * 0.4), (250, 255, 255), 0, True)
    tint(v, front & (np.abs(u) <= 2) & span(Z, 28, 29), (52, 98, 184))
    return v, g


def gazer():
    """Midnight book on a brass easel, gilt edges, with an amber iris hovering over the line being read."""
    v = volume()
    ink, slate, slate_hi, slate_dk = (28, 34, 66), (72, 88, 146), (112, 132, 196), (44, 54, 98)
    ivory, dim, gold, amber = (244, 236, 212), (112, 124, 170), (255, 204, 84), (255, 168, 44)
    # The book leans back two up, one along, so every row of print is a whole slice.
    cz, lean = 31, np.sqrt(5)
    col, dx = X - C, np.abs(X - C)
    n = (2 * (Y - C) + (Z - cz)) / lean  # out of the page
    up = (2 * (Z - cz) - (Y - C)) / lean  # up the page
    # Boards, spine and gilt page block
    fill(v, (dx <= 27) & (np.abs(up) <= 24) & span(n, -3.4, -0.6), slate, MAT_SATIN)
    tint(v, ((dx > 25) | (np.abs(up) > 22)) & (n < 0), slate_hi)
    fill(v, (dx <= 3) & (np.abs(up) <= 24) & span(n, -4.9, -0.6), slate_hi, MAT_SATIN)
    swell = 2.2 + 2.8 * np.sin(np.pi * np.clip(dx / 25, 0, 1) ** 0.62)
    block = (dx <= 24.5) & (np.abs(up) <= 21.5) & (n > -0.8) & (n <= swell)
    fill(v, block, (226, 168, 66), MAT_SATIN)
    leaf = block & (n > swell - 2.2) & (dx <= 23.5) & (np.abs(up) <= 20)
    tint(v, leaf, ink, 0)
    tint(v, leaf & (dx < 1), (14, 18, 40))
    # Print: two slices on, two off. The anchored line burns gold right across the spread.
    lines = (  # runs for the left page, then the right
        (46, ((-21, -9, dim), (-6, -4, dim)), ((4, 12, dim), (15, 21, dim))),
        (42, ((-21, -16, dim), (-13, -4, dim)), ((4, 21, dim),)),
        (38, ((-21, -11, dim), (-8, -4, ivory)), ((4, 8, ivory), (11, 21, ivory))),
        (34, ((-21, -4, gold),), ((4, 21, gold),)),
        (30, ((-21, -14, ivory), (-11, -4, ivory)), ((4, 14, ivory), (17, 21, dim))),
        (26, ((-21, -7, dim),), ((4, 21, dim),)),
        (22, ((-21, -14, dim), (-11, -4, dim)), ((4, 9, dim), (12, 21, dim))),
        (18, ((-21, -10, dim),), ((4, 16, dim),)),
    )
    for z0, *pages in lines:
        for x0, x1, tone in (run for runs in pages for run in runs):
            tint(v, leaf & span(Z, z0, z0 + 1) & span(col, x0, x1), tone, 0, tone != dim)
    # The iris: a thin gold ring and a pupil, floating level with the page, just above that line
    out = np.hypot(col - 12.5, up - 10)
    hover = n - 11
    tint(v, leaf & (out <= 10) & (Z >= 38), (62, 46, 66), 0, False)
    ring = np.hypot(out - 7.4, hover)
    fill(v, ring <= 1.35, gold, 0, True)
    tint(v, (ring <= 1.35) & (up < 8), amber)
    pupil = np.hypot(out, hover) <= 2.1
    fill(v, pupil, (255, 240, 176), 0, True)
    # The same eye, stamped in gilt on the back boards
    back = (n < -2) & (dx < 25)
    lens = np.maximum(np.hypot(col, up + 8), np.hypot(col, up - 8))
    tint(v, back & (lens <= 17.4), slate_dk, 0)
    tint(v, back & (np.abs(lens - 17.4) <= 1.2), BRASS, MAT_SATIN)
    tint(v, back & (np.hypot(col, up) <= 4.4), BRASS, MAT_SATIN)
    tint(v, back & (np.hypot(col, up) <= 1.6), slate_dk, 0)
    # Easel: foot, ledge and two props behind
    foot = rrect(X, Y, 10, 53, 14, 53, 4)
    fill(v, (foot <= 0) & span(Z, 0, 2), slate_dk, MAT_SATIN)
    tint(v, (Z == 2) & (foot > -1.6), BRASS)
    for s in (-1, 1):
        beside = np.abs(X - (C + s * 20)) <= 1.6
        fill(v, beside & (stroke(Y, Z, (18, 3), (24, 34)) <= 1.7) & (n < -0.6), BRASS, MAT_CHROME)
        fill(v, beside & span(Y, 40, 43) & span(Z, 3, 11) & (n < -0.6), BRASS, MAT_CHROME)
    fill(v, (dx <= 22) & span(Z, 5, 6) & span(Y, 39, 49), BRASS_DK, MAT_SATIN)
    fill(v, (dx <= 22) & span(Z, 5, 8) & span(Y, 48, 49), BRASS, MAT_SATIN)
    return v, None


def blog():
    """Cobalt 3.5-inch floppy with a handwritten label."""
    v = volume()
    cobalt, cobalt_hi, cobalt_dk = (38, 84, 214), (86, 136, 246), (24, 48, 146)
    dy = np.abs(Y - C)
    slab = rrect(X, Z, 7, 56, 4, 55, 3)
    cut = (X - 56) + (Z - 55) > -5
    fill(v, (slab <= 0) & ~cut & (dy <= 4.6), cobalt, MAT_SATIN)
    tint(v, (slab > -1.4) & (dy <= 4.6) & (dy > 3.4), cobalt_hi)
    for front in (True, False):
        side = (Y > C) if front else (Y < C)
        xx = X  # physical part, so the back sees the same shutter mirrored
        proud = side & (dy <= 5.6) & (dy >= 3)
        track = side & (rrect(xx, Z, 15, 48, 37, 56, 1) <= 0) & (dy >= 4)
        carve(v, track & (dy > 4))
        tint(v, side & (rrect(xx, Z, 15, 48, 37, 55, 1) <= 0) & (dy >= 3), cobalt_dk)
        fill(v, proud & (rrect(xx, Z, 20, 45, 38, 55, 1) <= 0), STEEL, MAT_CHROME)
        tint(v, proud & (rrect(xx, Z, 20, 45, 38, 55, 1) <= 0) & (Z <= 39), STEEL_DK)
        slot = side & (rrect(xx, Z, 36, 41, 42, 52, 1) <= 0)
        carve(v, slot & (dy > 4))
        tint(v, slot & (dy >= 3), (34, 34, 52), 0)
    # Label
    label = rrect(X, Z, 12, 51, 6, 32, 2)
    fill(v, (Y > C) & (label <= 0) & (dy <= 5.6) & (dy >= 3), PAPER)
    tint(v, (Y > C) & (label <= 0) & span(Z, 28, 33) & (dy > 4.6), (240, 84, 84))
    tint(v, (Y > C) & (label <= 0) & (Z == 27) & (dy > 4.6), (255, 196, 84))
    def bowl(cx):
        return np.abs(np.hypot(X - cx, Z - 17) - 3.4)

    word = np.minimum.reduce([
        stroke(X, Z, (15, 25), (15, 13.5)), bowl(19), stroke(X, Z, (26, 25), (26, 13.5)), bowl(33.5),
        bowl(43.5), stroke(X, Z, (47.5, 20.5), (47.5, 12)), stroke(X, Z, (47.5, 12), (46, 10.4)), stroke(X, Z, (46, 10.4), (41, 10.4)),
    ])
    tint(v, (Y > C) & (word <= 1.25) & (dy > 4.6) & (label <= -1), (44, 52, 120))
    # Drive hub on the back, write-protect window
    hub = np.hypot(X - C, Z - 20)
    fill(v, (Y < C) & (hub <= 8.6) & (dy <= 5.6) & (dy >= 3), STEEL, MAT_CHROME)
    tint(v, (Y < C) & (hub <= 8.6) & (hub > 6.8) & (dy > 4.6), STEEL_DK)
    tint(v, (Y < C) & (rrect(X, Z, 30, 33, 18, 21, 0) <= 0), IRON_DK, 0)
    tint(v, (Y < C) & (rrect(X, Z, 34, 36, 23, 25, 0) <= 0), IRON_DK, 0)
    carve(v, rrect(X, Z, 9, 11, 7, 10, 0) <= 0)
    return v, None


TOYS = {
    "memlambda": memlambda,
    "plato-oversight": plato_oversight,
    "nom": nom,
    "buildq": buildq,
    "perpetual-stew": perpetual_stew,
    "skid": skid,
    "joyce": joyce,
    "tileex": tileex,
    "mirror": mirror,
    "gazer": gazer,
    "blog": blog,
    **MORE_TOYS,
}


# --------------------------------------------------------------------------- export


NORMAL_TONES = 128


def quantize(rgb):
    """Snap to a 6-value step so AO and gradients stay in flat pixel-art clusters."""
    return np.clip(np.round(rgb / 6.0) * 6, 0, 255).astype(np.uint8)


def broad_normals(occ, normals):
    """Normals from a blurred solid, for flat faces that sit off-axis and would show their steps."""
    f = np.pad(occ.astype(np.float32), 4)
    for axis in (0, 1, 2):
        for _ in range(2):
            f = (np.roll(f, 2, axis) + np.roll(f, 1, axis) + f + np.roll(f, -1, axis) + np.roll(f, -2, axis)) / 5
    grad = np.stack([np.roll(f, 1, a) - np.roll(f, -1, a) for a in (2, 1, 0)], -1)[4:-4, 4:-4, 4:-4]
    grad /= np.maximum(np.linalg.norm(grad, axis=-1, keepdims=True), 1e-5)
    out = normals.copy()
    out[..., :3] = np.where(occ[..., None], np.round(grad * 127.5 + 127.5), 0)
    return out


def skin(layers, buried):
    """Copy surface colour two voxels inwards and blank the core.

    Diagonal views sample just below the surface, so those voxels must match it; anything
    deeper is never drawn and compresses to nothing.
    """
    todo = buried.copy()
    steps = [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (-1, 0, 0), (1, 0, 0)]
    for _ in range(2):
        ready = ~todo & (layers[0][..., 3] > 0)
        for step in steps:
            src = np.roll(ready, step, (0, 1, 2)) & todo
            for layer in layers:
                moved = np.roll(layer, step, (0, 1, 2))
                layer[src, :3] = moved[src, :3]
            todo &= ~src
    for layer in layers:
        layer[todo, :3] = 0


def group_normals(rows, limit):
    """Merge similar normals until a sheet needs at most `limit` of them (weighted k-means)."""
    solid = rows[..., 3] > 0
    tones, index, count = np.unique(rows[solid][:, :3], axis=0, return_inverse=True, return_counts=True)
    if len(tones) <= limit:
        return
    pts, weight = tones.astype(np.float32), np.sqrt(count.astype(np.float32))
    centre = pts[[int(weight.argmax())]]
    gap = ((pts - centre[0]) ** 2).sum(1)
    while len(centre) < limit:  # start from well-spread, well-used directions
        centre = np.vstack([centre, pts[int((gap * weight).argmax())]])
        gap = np.minimum(gap, ((pts - centre[-1]) ** 2).sum(1))
    for _ in range(12):
        near = ((pts[:, None] - centre[None]) ** 2).sum(-1).argmin(1)
        for k in range(limit):
            if (near == k).any():
                centre[k] = np.average(pts[near == k], axis=0, weights=weight[near == k])
    near = ((pts[:, None] - centre[None]) ** 2).sum(-1).argmin(1)
    rows[solid, :3] = np.round(centre).astype(np.uint8)[near][index.reshape(-1)]


def save_indexed(sheet, path):
    """One 256-colour palette per sheet, with real alpha in it."""
    flat = sheet.reshape(-1, 4).copy()
    flat[flat[:, 3] == 0] = 0
    colours, index = np.unique(flat, axis=0, return_inverse=True)
    if len(colours) > 256:
        raise ValueError(f"{path.name}: {len(colours)} colours do not fit one palette")
    img = Image.fromarray(index.reshape(sheet.shape[:2]).astype(np.uint8), "P")
    img.putpalette(colours[:, :3].astype(np.uint8).tobytes())
    img.save(path, optimize=True, transparency=colours[:, 3].astype(np.uint8).tobytes())


def export(v: VoxelVolume, name: str, pivot_z: float) -> dict:
    zs, ys, xs = np.nonzero(v.occ)
    lo = [int(a.min()) for a in (xs, ys, zs)]
    hi = [int(a.max()) + 1 for a in (xs, ys, zs)]
    box = (slice(lo[2], hi[2]), slice(lo[1], hi[1]), slice(lo[0], hi[0]))
    normals = compute_normals(v.to_rgba_volume())
    soft = getattr(v, "soft", False)  # True for the whole toy, or a mask of its round parts
    if soft is not False:
        normals = np.where(np.broadcast_to(soft, v.occ.shape)[..., None], broad_normals(v.occ, normals), normals)
    normals = normals[box]
    occ = v.occ
    p = np.pad(occ, 1)
    buried = occ & p[:-2, 1:-1, 1:-1] & p[2:, 1:-1, 1:-1] & p[1:-1, :-2, 1:-1] & p[1:-1, 2:, 1:-1] & p[1:-1, 1:-1, :-2] & p[1:-1, 1:-1, 2:]
    rgba = v.to_rgba_volume()
    rgba[..., :3] = np.where(occ[..., None], quantize(rgba[..., :3].astype(np.float32)), 0)
    rgba = rgba[box]
    normals = normals.copy()
    normals[..., :3] = np.round(normals[..., :3] / 15.0) * 15
    info = np.zeros_like(rgba)
    info[..., 0] = np.where(occ[box], v.mat[box] * 85, 0)
    info[..., 2] = np.where(occ[box] & v.emi[box], 255, 0)
    info[..., 3] = 255
    skin((rgba, normals, info), buried[box])
    rows = [np.concatenate(list(a), axis=1) for a in (rgba, normals, info)]
    fixed = len(np.unique(np.concatenate([rows[0], rows[2]]).reshape(-1, 4), axis=0))
    group_normals(rows[1], min(NORMAL_TONES, 255 - fixed))
    save_indexed(np.concatenate(rows, axis=0), SPRITES / f"{name}.png")
    return {
        "name": name,
        "w": hi[0] - lo[0], "l": hi[1] - lo[1], "h": hi[2] - lo[2],
        "pivot": [C - lo[0], C - lo[1], pivot_z - lo[2]],
        "origin": lo,
    }


def build_toy(name: str) -> dict:
    v, g = TOYS[name]()
    if getattr(v, "soft", False) is not True:
        v.compute_cavity_ao(0.24)
    zs = np.nonzero(v.occ.any(axis=(1, 2)))[0]
    z0, z1 = int(zs.min()), int(zs.max())
    # Gentle ground-up value ramp in three flat steps.
    ramp = np.select([Z < z0 + (z1 - z0) * 0.14, Z < z0 + (z1 - z0) * 0.32], [0.86, 0.94], 1.0)
    lit = v.occ & ~v.emi
    v.rgb[lit] = (v.rgb[lit] * ramp[lit][:, None]).astype(np.uint8)
    pivot_z = (z0 + z1) * 0.5
    meta = {"body": export(v, name, pivot_z)}
    if g is not None:
        meta["glass"] = export(g, f"{name}_glass", pivot_z)
    return meta


# --------------------------------------------------------------------------- wallpapers


def pick(level, colours):
    """Map an integer level field to a small fixed palette."""
    return np.array(colours, np.uint8)[np.clip(level, 0, len(colours) - 1).astype(int)]


def stamp(img, rows, x0, y0, palette):
    """Paste a character bitmap, wrapping at the tile edge so it stays seamless."""
    n = img.shape[0]
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in palette:
                img[(y0 + r) % n, (x0 + c) % n] = palette[ch]


def wall_lace(n=32):
    """XP-blue basket weave: two-strand bands passing over and under each other."""
    y, x = np.mgrid[0:n, 0:n]
    horizontal = ((x // 8) + (y // 8)) % 2 == 0
    across = np.where(horizontal, y, x) % 8
    along = np.where(horizontal, x, y) % 8
    level = np.array([3, 5, 4, 2, 3, 5, 4, 1])[across]
    level = np.where(along == 7, level - 2, np.where(along == 0, level - 1, level))
    level = np.where((across == 7) | ((across == 3) & (along > 0) & (along < 7)), np.minimum(level, 1), level)
    level = np.where((along == 7) & (across == 7), 0, level)
    # A brighter knot on alternate crossings gives the tile its lattice.
    knot = ((x // 16 + y // 16) % 2 == 0) & horizontal
    level = level + (knot & (across != 7) & (along > 0) & (along < 7))
    return pick(level, [(29, 72, 163), (37, 86, 184), (42, 94, 195), (47, 101, 204), (53, 109, 212), (61, 119, 221), (75, 133, 230)])


def wall_teal(n=32):
    """Soft teal bevelled tiles, the control-panel classic."""
    y, x = np.mgrid[0:n, 0:n]
    u, w = x % 16, y % 16
    level = np.full((n, n), 2)
    level[(u == 0) | (w == 0)] = 4
    level[(u == 1) & (w > 0) | (w == 1) & (u > 0)] = 3
    level[(u == 15) | (w == 15)] = 0
    level[((u == 14) & (w > 0) & (w < 15)) | ((w == 14) & (u > 0) & (u < 15))] = 1
    d = np.abs(u - 7.5) + np.abs(w - 7.5)
    level[(d == 4)] = np.where((u + w)[d == 4] < 15, 1, 3)
    level[((x // 16 + y // 16) % 2 == 1) & (d < 4)] = 3
    return pick(level, [(44, 122, 128), (54, 136, 140), (64, 149, 151), (77, 162, 162), (96, 180, 176)])


def wall_sky(n=64):
    """Pastel checker sky with small pixel clouds."""
    y, x = np.mgrid[0:n, 0:n]
    img = pick((x // 16 + y // 16) % 2, [(126, 184, 238), (142, 197, 244)])
    img[(x % 16 == 0) | (y % 16 == 0)] = (134, 191, 241)
    cloud = [
        "......hhhh........",
        "....hhwwwwhh......",
        "...hwwwwwwwwhhh...",
        ".hhwwwwwwwwwwwwh..",
        "hwwwwwwwwwwwwwwwh.",
        "wwwwwwwwwwwwwwwwww",
        ".swwwwsswwwwwssws.",
        "...ssss..sssss....",
    ]
    shades = {"h": (238, 247, 255), "w": (216, 235, 252), "s": (174, 210, 246)}
    stamp(img, cloud, 7, 12, shades)
    stamp(img, cloud, 39, 44, shades)
    small = ["..hhh...", ".hwwwhh.", "hwwwwwwh", ".sswwss."]
    stamp(img, small, 46, 9, shades)
    stamp(img, small, 14, 42, shades)
    return img


def wall_meadow(n=48):
    """Green meadow weave with clover and daisies."""
    y, x = np.mgrid[0:n, 0:n]
    a, b = (x + y) % 8, (x - y) % 8
    level = np.where(((x + y) // 8 + (x - y) // 8) % 2 == 0, np.array([1, 2, 3, 3, 2, 2, 1, 1])[a], np.array([1, 2, 2, 3, 2, 2, 1, 1])[b])
    img = pick(level, [(66, 140, 52), (74, 152, 58), (84, 163, 64), (96, 174, 72)])
    blade = {"l": (126, 198, 88), "d": (56, 126, 50)}
    for bx, by in ((6, 9), (29, 4), (17, 27), (40, 22), (4, 38), (33, 40)):
        stamp(img, ["l..l", "l.ld", "dld.", ".d.."], bx, by, blade)
    daisy = {"w": (250, 250, 236), "y": (255, 208, 70), "d": (58, 130, 52)}
    for bx, by in ((14, 14), (38, 34)):
        stamp(img, [".w.", "wyw", ".wd"], bx, by, daisy)
    return img


def wall_gingham(n=32):
    """Apricot picnic gingham in a two-tone twill, with a cross-stitch on every other dark check."""
    y, x = np.mgrid[0:n, 0:n]
    bands = (x % 16 < 8).astype(int) + (y % 16 < 8)
    level = bands * 2 + ((x + y) % 4 < 2)
    img = pick(level, [(255, 226, 188), (253, 220, 179), (250, 200, 150), (247, 192, 140), (238, 168, 110), (233, 159, 101)])
    for x0, y0 in ((1, 1), (17, 17)):
        stamp(img, ["c...c", ".c.c.", "..c..", ".c.c.", "c...c"], x0, y0, {"c": (255, 236, 206)})
    return img


def wall_damask(n=32):
    """Dusty lavender diamonds, each holding a small brocade cross."""
    y, x = np.mgrid[0:n, 0:n]
    d = np.abs(x - 16) + np.abs(y - 16)
    level = np.where(d < 16, 2, 1)
    level[(d == 15) | (d == 17)] = 3
    level[d == 16] = 0
    shades = [(132, 112, 180), (156, 136, 202), (165, 146, 210), (178, 160, 219), (202, 188, 234)]
    img = pick(level, shades)
    cross = ["......o......", ".....ooo.....", "....ooooo....", "..o..ooo..o..", ".ooo..o..ooo.", "..oooo.oooo.."]
    cross += ["ooo.ooooo.ooo"] + cross[::-1]
    stamp(img, cross, 11, 11, {"o": shades[1]})
    stamp(img, cross, 10, 10, {"o": shades[4]})
    stamp(img, cross, 27, 27, {"o": shades[0]})
    stamp(img, cross, 26, 26, {"o": shades[3]})
    return img


def wall_midnight(n=64):
    """Royal navy night: dithered drifts of cloud, twinkling stars and a crescent moon."""
    y, x = np.mgrid[0:n, 0:n]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[y % 4, x % 4] / 16
    t = 2 * np.pi / n
    drift = np.sin(t * (x + 2 * y) + 1.4 * np.sin(t * (x - y))) + 0.6 * np.sin(t * (2 * x - y) + 2)
    img = pick(np.floor(drift * 0.9 + 0.6 + bayer), [(45, 56, 122), (52, 64, 134), (60, 73, 146)])
    light = {"w": (250, 246, 220), "m": (176, 188, 238), "d": (112, 128, 200)}
    moon = ["...www...", "..ww.....", ".ww......", ".ww......", ".www...w.", "..wwwwww.", "...wwww.."]
    stamp(img, moon, 9, 11, {"w": (255, 232, 160)})
    for sx, sy in ((45, 7), (30, 46)):
        stamp(img, ["...d...", "...m...", "..mwm..", "dmwwwmd", "..mwm..", "...m...", "...d..."], sx, sy, light)
    for sx, sy in ((31, 20), (56, 31), (8, 40), (50, 54)):
        stamp(img, [".m.", "mwm", ".m."], sx, sy, light)
    for i, (sx, sy) in enumerate(((3, 4), (25, 6), (36, 30), (18, 32), (60, 18), (44, 42), (14, 56), (61, 46), (24, 60), (2, 26), (40, 61))):
        stamp(img, ["wm"[i % 2]], sx, sy, light)
    return img


def wall_parquet(n=48):
    """Butterscotch herringbone floor, 8x24 planks with a little grain."""
    y, x = np.mgrid[0:n, 0:n]
    k = (x // 8 - y // 8) % 6  # which third of a plank: 0..2 lie flat, 5..3 stand up
    flat = k < 3
    along = np.where(flat, k * 8 + x % 8, (5 - k) * 8 + y % 8)
    across = np.where(flat, y, x) % 8
    plank = np.where(flat, y // 8, 6 + x // 8)
    level = np.array([2, 3, 2, 3, 2, 3, 3, 2, 3, 2, 2, 3])[plank]
    grain = ((across == 2) & ((along + plank * 5) % 24 < 11)) | ((across == 5) & ((along + plank * 7) % 24 > 12))
    level = level - grain
    level[across == 0] = 4
    level[(across == 7) | (along == 23)] = 0
    return pick(level, [(178, 118, 50), (206, 146, 68), (218, 160, 80), (226, 170, 90), (238, 190, 112)])


def wall_sakura(n=64):
    """Dusty rose with five-petal cherry blossoms and a few loose petals."""
    y, x = np.mgrid[0:n, 0:n]
    img = pick((x + y) % 8 + (x - y) % 8 == 0, [(216, 142, 166), (226, 158, 180)])
    tone = {"w": (255, 236, 241), "p": (248, 206, 220), "r": (204, 92, 128), "y": (255, 218, 120)}
    shadow = dict.fromkeys("wpry", (192, 116, 144))
    bloom = [
        "....w.w....",
        "...wwwww...",
        ".ww.www.ww.",
        "wwwwwpwwwww",
        "wwwpprppwww",
        ".wwwryrwww.",
        "..wwprpww..",
        ".wwwpwpwww.",
        ".wwww.wwww.",
        ".w.ww.ww.w.",
        "..ww...ww..",
    ]
    for bx, by in ((8, 7), (40, 39)):
        stamp(img, bloom, bx + 1, by + 1, shadow)
        stamp(img, bloom, bx, by, tone)
    small = ["..w..", "ww.ww", "wwrww", ".www.", ".w.w."]
    for bx, by in ((43, 12), (11, 44)):
        stamp(img, small, bx + 1, by + 1, shadow)
        stamp(img, small, bx, by, tone)
    for bx, by, petal in ((29, 25, [".ww", "wwp", "wp."]), (57, 28, ["ww.", "pww", ".pw"]), (27, 57, ["ww.", "pww", ".pw"]), (59, 60, [".ww", "wwp", "wp."])):
        stamp(img, petal, bx, by, tone)
    return img


def wall_terracotta(n=32):
    """Sun-baked octagon tiles with cream cabochons at the corners."""
    y, x = np.mgrid[0:n, 0:n]
    u, w = x % 16, y % 16
    corner = np.minimum(u, 16 - u) + np.minimum(w, 16 - w)
    level = np.where((x // 16 + y // 16) % 2 == 0, 2, 3)
    level[(u == 1) | (w == 1) | ((corner == 6) & (u + w < 16))] = 4
    level[(u == 15) | (w == 15) | ((corner == 6) & (u + w > 16))] = 1
    level[(u == 0) | (w == 0) | (corner == 5)] = 0
    level[corner < 5] = 5
    level[(corner == 4) & (u < 8) & (w < 8)] = 6  # lower right edge of each cabochon, in shade
    return pick(level, [(168, 84, 62), (190, 99, 72), (206, 112, 82), (216, 124, 92), (228, 140, 105), (238, 184, 136), (218, 156, 112)])


def wall_seigaiha(n=32):
    """Periwinkle seigaiha, the Edo wave scales: each row of arcs tucks under the next."""
    y, x = np.mgrid[0:n, 0:n]
    level = np.zeros((n, n), int)
    rings = np.array([2, 2, 2, 3, 3, 1, 1, 1, 3, 3, 2, 2, 2, 3, 3, 0])
    for row in range(-1, 7):
        cx = 15.5 + 16 * (row % 2)
        dx = (x - cx + n / 2) % n - n / 2
        r = np.hypot(dx, y - (row * 8 - 0.5)).astype(int)
        level = np.where(r < 16, rings[np.minimum(r, 15)], level)
    return pick(level, [(92, 109, 186), (106, 125, 201), (115, 134, 208), (148, 166, 230)])


def wall_circuit(n=64):
    """Sage circuit board: etched traces, solder pads and one sleepy chip."""
    y, x = np.mgrid[0:n, 0:n]
    img = pick((x % 8 == 4) & (y % 8 == 4), [(142, 176, 154), (130, 164, 143)])
    etch, trace, pad, chip = (120, 154, 134), (174, 204, 181), (210, 228, 204), (98, 131, 117)

    def walk(points):
        """Every pixel along a run of straight or 45 degree segments."""
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            for i in range(steps := max(abs(x1 - x0), abs(y1 - y0))):
                yield x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps
        yield points[-1]

    routes = [
        [(28, 20), (28, 12), (20, 4), (4, 4)],
        [(36, 20), (36, 8), (44, 0), (44, -12), (36, -20), (36, -24)],
        [(20, 28), (12, 28), (4, 20), (4, 12)],
        [(20, 36), (-12, 36)],
        [(44, 28), (52, 28), (60, 20), (60, 4)],
        [(44, 36), (52, 36)],
        [(28, 44), (28, 52), (20, 60), (12, 60)],
        [(12, 44), (12, 48), (4, 56), (-8, 56), (-12, 52), (-12, 44)],
    ]
    for shift, colour in ((1, etch), (0, trace)):
        for route in routes:
            for px, py in walk(route):
                img[(py + shift) % n, (px + shift) % n] = colour
    ends = [(4, 4), (4, 12), (52, 36), (60, 4), (12, 60), (12, 44), (52, 44)]
    for px, py in ends:
        stamp(img, [".ooo.", "oo.oo", "o...o", "oo.oo", ".ooo."], px - 1, py - 1, {"o": etch})
        stamp(img, [".ooo.", "ooooo", "ooxoo", "ooooo", ".ooo."], px - 2, py - 2, {"o": pad, "x": chip})
    img[24:42, 24:42] = etch
    img[23:41, 23:41] = chip
    img[24:40, 24:40] = (112, 146, 130)
    stamp(img, ["oo", "oo"], 26, 26, {"o": trace})
    for i in (28, 36):
        for py, px in ((i, 21), (i, 41), (21, i), (41, i)):
            img[py, px] = img[py + (px == i), px + (py == i)] = pad
    return img


WALLS = {
    "lace": wall_lace, "teal": wall_teal, "sky": wall_sky, "meadow": wall_meadow,
    "gingham": wall_gingham, "damask": wall_damask, "midnight": wall_midnight, "parquet": wall_parquet,
    "sakura": wall_sakura, "terracotta": wall_terracotta, "seigaiha": wall_seigaiha, "circuit": wall_circuit,
}


def build_wallpapers() -> None:
    WALLPAPERS.mkdir(parents=True, exist_ok=True)
    for name, fn in WALLS.items():
        img = Image.fromarray(fn().astype(np.uint8)).quantize(32)
        img.save(WALLPAPERS / f"{name}.png", optimize=True)
        print(f"wallpaper {name:10} {img.width}x{img.height}")


def main() -> None:
    names = sys.argv[1:] or [*TOYS, "wallpapers"]
    unknown = [n for n in names if n not in TOYS and n != "wallpapers"]
    if unknown:
        sys.exit(f"unknown: {', '.join(unknown)} (pick from {', '.join(TOYS)}, wallpapers)")
    if "wallpapers" in names:
        names.remove("wallpapers")
        build_wallpapers()
    SPRITES.mkdir(parents=True, exist_ok=True)
    manifest_path = SPRITES / "toys.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for name in names:
        manifest[name] = build_toy(name)
        b = manifest[name]["body"]
        print(f"{name:16} {b['w']}x{b['l']}x{b['h']}  {(SPRITES / (name + '.png')).stat().st_size / 1024:.0f} KB")
    manifest = {k: manifest[k] for k in TOYS if k in manifest}
    manifest_path.write_text(json.dumps(manifest, indent=1) + "\n")
    # Sheets of toys that no longer exist
    wanted = {f"{part['name']}.png" for parts in manifest.values() for part in parts.values()}
    if manifest.keys() == TOYS.keys():
        for old in SPRITES.glob("*.png"):
            if old.name not in wanted:
                old.unlink()
                print(f"removed {old.name}")


if __name__ == "__main__":
    main()
