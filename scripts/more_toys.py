"""The second shelf of toys: papers, older repos and the résumé (see build_sprites.py)."""
from __future__ import annotations

from sculpt import *  # noqa: F403

INK = (44, 42, 62)
CREAM = (250, 240, 214)


def bounded_reweighting():
    """Apothecary scale: one rare glowing key balanced against a heap of ordinary ones."""
    v = volume()
    r = np.hypot(X - C, Y - C)
    walnut, walnut_hi = (124, 72, 52), (178, 112, 68)
    fill(v, (r <= 16) & span(Z, 0, 3), walnut)
    tint(v, (r > 13) & (Z == 3), walnut_hi)
    fill(v, (r <= 11.5) & span(Z, 4, 6), BRASS, MAT_CHROME)
    fill(v, (r <= 7.5) & span(Z, 7, 9), BRASS_DK, MAT_SATIN)
    # Turned column with two knuckles
    col = 2.5 + 2.2 * np.exp(-(((Z - 15) / 2.6) ** 2)) + 1.7 * np.exp(-(((Z - 36) / 2.2) ** 2))
    fill(v, (r <= col) & span(Z, 9, 49), BRASS, MAT_CHROME)
    tint(v, (r <= col) & (np.isin(Z, (12, 18, 33, 39))), BRASS_DK, MAT_SATIN)
    # Beam, tipped a little towards the rare key
    left, right = (12, 47), (51, 52.5)
    beam = stroke(X, Z, left, right)
    fill(v, (beam <= 1.9 - np.abs(X - C) * 0.022) & (np.abs(Y - C) <= 1.6), BRASS, MAT_CHROME)
    fill(v, (np.hypot(X - C, Z - 49.7) <= 5) & (np.abs(Y - C) <= 2.6), BRASS_DK, MAT_SATIN)
    fill(v, (np.hypot(X - C, Z - 49.7) <= 3) & (np.abs(Y - C) <= 3.6), (64, 118, 232), MAT_GLASS)
    fill(v, (r <= 1.6) & span(Z, 54, 57), BRASS, MAT_CHROME)
    fill(v, ball(C, C, 59) <= 2.9, BRASS, MAT_CHROME)
    for (ex, ez) in (left, right):
        fill(v, ball(ex, C, ez) <= 2.6, BRASS_DK, MAT_SATIN)
        rim = ez - 28
        pr = np.hypot(X - ex, Y - C)
        for a in (np.pi / 2, np.pi / 2 + 2.094, np.pi / 2 - 2.094):
            foot = (ex + 9 * np.cos(a), C + 9 * np.sin(a), rim)
            fill(v, rod((ex, C, ez), foot) <= 0.95, (206, 150, 58), MAT_SATIN)
        bowl = 10.8 * np.sqrt(np.clip(1 - ((rim - Z) / 6.0) ** 2, 0, 1))
        fill(v, (pr <= bowl) & span(Z, rim - 6, rim), BRASS, MAT_CHROME)
        tint(v, (pr <= bowl) & span(Z, rim - 6, rim - 3), BRASS_DK, MAT_SATIN)
        carve(v, (pr <= 8.6) & span(Z, rim - 1, rim) & (rod((ex, C, ez), (ex, C, rim)) > 1))
        tint(v, (pr <= 8.6) & span(Z, rim - 3, rim - 2), (150, 92, 44), MAT_SATIN)
    # The rare key: a big violet crystal
    d = (np.abs(X - 12) + np.abs(Y - C)) / 7.6 + np.abs(Z - 26) / 8.4
    gem = d <= 1
    fill(v, gem, (196, 84, 240), 0, True)
    tint(v, gem & (X < 12) & (Z > 26), (246, 170, 255))
    tint(v, gem & (X >= 12) & (Z > 26), (214, 112, 250))
    tint(v, gem & (X >= 12) & (Z <= 26), (142, 56, 206))
    # The common ones: small cyan cubes
    base = 52.5 - 28
    cubes = ((-5, 3, 0), (0, 5, 0), (5, 2, 0), (-3, -4, 0), (3, -4, 0), (-2.5, 0.5, 5), (3, 1, 5), (0.5, 0.5, 10))
    for i, (cx, cy, cz) in enumerate(cubes):
        hit = (np.abs(X - 51 - cx) <= 2.1) & (np.abs(Y - C - cy) <= 2.1) & span(Z, base - 2 + cz, base + 2.6 + cz)
        fill(v, hit, ((64, 196, 246), (96, 224, 255), (44, 164, 232))[i % 3], 0, True)
        tint(v, hit & (Z > base + 1.6 + cz), (190, 248, 255))
    return v, None


def one_bit():
    """Two cinema seats: 0 is folded up and free, 1 is down and saved with popcorn."""
    v = volume()
    velvet, velvet_hi, velvet_dk = (46, 92, 220), (92, 142, 250), (30, 58, 160)
    shell = (66, 58, 96)
    for bx in (4.5, 31.5, 58.5):
        # Arm panel, foot and gilded armrest
        side = np.abs(X - bx) <= (2.6 if bx == 31.5 else 2.2)
        fill(v, side & (rrect(Y, Z, 16, 44, 3, 27, 5) <= 0), shell, MAT_SATIN)
        fill(v, side & (rrect(Y, Z, 20, 40, 8, 22, 4) <= 0), (92, 80, 130), MAT_SATIN)
        fill(v, (np.abs(X - bx) <= 3.1) & (rrect(Y, Z, 15, 48, 27, 30, 1.5) <= 0), BRASS, MAT_CHROME)
        fill(v, (np.abs(X - bx) <= 3.1) & span(Y, 14, 46) & span(Z, 0, 2), IRON, MAT_SATIN)
    for i, cx in enumerate((18, 45)):
        across = np.abs(X - cx)
        lean = 17 - (Z - 16) * 0.12
        back = (rrect(X, Z, cx - 11.4, cx + 11.4, 13, 59, 7) <= 0)
        deep = Y - lean
        fill(v, back & span(deep, -4.4, 4), velvet)
        tint(v, back & span(deep, -5, -2.6), shell, MAT_SATIN)
        edge = rrect(X, Z, cx - 11.4, cx + 11.4, 13, 59, 7) > -1.8
        fill(v, back & edge & span(deep, -4.4, 4.6), BRASS, MAT_CHROME)
        # Velvet channels
        tint(v, back & ~edge & (deep > 2.4) & (Z < 37) & (np.abs(np.mod(X - cx + 2.5, 5) - 2.5) > 2), velvet_dk)
        tint(v, back & ~edge & (deep > 2.4) & (Z >= 55), velvet_hi)
        # Gold number, front and a small plate behind
        if i == 0:
            mark = np.abs(np.hypot((X - cx) * 1.35, Z - 47) - 6.4)
        else:
            mark = np.minimum.reduce([stroke(X, Z, (cx + 0.5, 40.6), (cx + 0.5, 53.4)), stroke(X, Z, (cx + 0.5, 53.4), (cx - 3, 50.6)), stroke(X, Z, (cx - 3.4, 40.6), (cx + 4.4, 40.6))])
        fill(v, back & (mark <= 1.55) & span(deep, 2, 5.4), (255, 214, 92), 0, True)
        fill(v, (rrect(X, Z, cx - 5, cx + 5, 42, 50, 1.5) <= 0) & span(deep, -5.6, -4), BRASS, MAT_CHROME)
        if i == 0:
            # Folded: the cushion stands up against the back
            seat = rrect(X, Z, cx - 9.6, cx + 9.6, 13, 37, 5) <= 0
            fill(v, seat & span(Y, 21, 29), velvet)
            tint(v, seat & span(Y, 27, 29), velvet_dk)
            fill(v, (rrect(X, Z, cx - 6.4, cx + 6.4, 17, 33, 3) <= 0) & (Y == 30), shell, MAT_SATIN)
        else:
            seat = rrect(X, Y, cx - 9.6, cx + 9.6, 19, 47, 5)
            fill(v, (seat <= -1) & span(Z, 13, 15), shell, MAT_SATIN)
            fill(v, (seat <= 0) & span(Z, 16, 20), velvet)
            fill(v, (seat <= -1.6) & (Z == 21), velvet_hi)
            tint(v, (seat <= 0) & (Z == 16), BRASS, MAT_CHROME)
            # Popcorn bucket
            pr = np.hypot(X - cx, Y - 35)
            flare = 5.4 + (Z - 22) * 0.2
            tub = (pr <= flare) & span(Z, 22, 34)
            fill(v, tub, (252, 248, 240))
            tint(v, tub & (np.cos(np.arctan2(Y - 35, X - cx) * 6 + 0.5) > 0), (236, 62, 66))
            rng = np.random.default_rng(4)
            for k in range(26):
                a, q = rng.uniform(0, 2 * np.pi), 6.2 * np.sqrt(rng.uniform())
                px, py, pz = cx + q * np.cos(a), 35 + q * np.sin(a), 35 + (6.4 - q) * 0.55 + rng.uniform(-0.6, 0.8)
                fill(v, ball(px, py, pz) <= 1.9, ((255, 236, 168), (255, 218, 116), (255, 248, 214))[k % 3])
            # One escaped
            fill(v, ball(cx + 7.4, 43, 22.6) <= 1.5, (255, 236, 168))
    return v, None


def guix_parameters():
    """Pine crate with golden gnu horns, two parameter dials for eyes and a row of toggles."""
    v = volume()
    pine, pine_hi, pine_dk, gap = (222, 160, 92), (240, 188, 116), (170, 108, 66), (116, 70, 56)
    x0, x1, y0, y1 = 13, 50, 13, 50
    ax, ay = np.abs(X - C), np.abs(Y - C)
    box = span(X, x0 + 1, x1 - 1) & span(Y, y0 + 1, y1 - 1) & span(Z, 1, 34)
    fill(v, box, pine)
    tint(v, box & (np.floor((Z - 1) / 9) % 2 == 1), pine_hi)
    tint(v, box & (np.mod(Z - 1, 9) == 8), gap)
    # Corner posts, diagonal braces on the plain sides, lid
    fill(v, (ax >= 14.5) & (ay >= 14.5) & (ax <= 19) & (ay <= 19) & span(Z, 0, 34), pine_dk)
    for u, side in ((Y, ax >= 17), (X, Y < y0 + 2)):
        fill(v, box & side & (stroke(u, Z, (17, 5), (46, 30)) <= 2.6), pine_dk)
        fill(v, side & (stroke(u, Z, (17, 5), (46, 30)) <= 2.6) & (np.maximum(ax, ay) <= 18.9), pine_dk)
    lid = rrect(X, Y, x0 - 2, x1 + 2, y0 - 2, y1 + 2, 1.5) <= 0
    plank = np.mod(X - 11, 7)
    fill(v, lid & span(Z, 35, 39), pine)
    tint(v, lid & span(Z, 35, 39) & (np.floor((X - 11) / 7) % 2 == 1), pine_hi)
    tint(v, lid & (plank < 1) & (Z >= 35), gap)
    cap = (ax >= 15) & (ay >= 15)
    fill(v, cap & lid & span(Z, 34, 40), BRASS, MAT_CHROME)
    fill(v, cap & (ax <= 20) & (ay <= 20) & span(Z, 0, 5), BRASS, MAT_CHROME)
    # Horns: out of the lid, up, then curling in
    horn = [(13, 41), (21, 42), (26.4, 46.5), (27, 53), (22.6, 58.4), (16.5, 59.2)]
    for s in (-1, 1):
        fill(v, (np.hypot(X - C - s * 12, Y - C) <= 6) & span(Z, 40, 42), BRASS_DK, MAT_SATIN)
        for k, (a, b) in enumerate(zip(horn, horn[1:])):
            r0, r1 = 5 - k * 0.8, 5 - (k + 1) * 0.8
            v.tapered_limb((C + s * a[0], C, a[1]), (C + s * b[0], C, b[1]), r0, r1,
                           (255, 208, 78) if k % 2 == 0 else (242, 170, 48), material=MAT_SATIN)
    v.soft = Z > 42
    # Control plate: dials for eyes, toggles for teeth
    plate = rrect(X, Z, 16, 47, 5, 33, 3)
    fill(v, (plate <= 0) & span(Y, 49, 52), (54, 58, 86), MAT_SATIN)
    tint(v, (plate <= 0) & (plate > -1.4) & (Y >= 51), BRASS, MAT_CHROME)
    for s, ang in ((-1, 2.4), (1, 0.8)):
        cx = C + s * 7.5
        dial = np.hypot(X - cx, Z - 22.5)
        fill(v, (dial <= 6.6) & (Y == 53), (255, 190, 70), 0, True)
        fill(v, (dial <= 5.2) & span(Y, 53, 56), CREAM, MAT_SATIN)
        fill(v, (stroke(X, Z, (cx, 22.5), (cx + 4 * np.cos(ang), 22.5 + 4 * np.sin(ang))) <= 1.4) & span(Y, 56, 57), (222, 52, 62))
    for s, on in ((-1, True), (1, False)):
        cx = C + s * 7
        pill = rrect(X, Z, cx - 5.5, cx + 5.5, 7.5, 13.5, 3) <= 0
        fill(v, pill & (Y == 53), (72, 222, 124) if on else (240, 96, 84), 0, True)
        fill(v, pill & ((X - cx) * (1 if on else -1) > 0.6) & span(Y, 53, 55), (252, 250, 244), MAT_SATIN)
    return v, None


def plyppy():
    """Desk-lamp computer: a flat screen on a chrome neck, mid boot splash."""
    v = volume()
    white, white_dk = (242, 244, 250), (200, 208, 226)
    dome = np.sqrt(((X - C) / 16) ** 2 + ((Y - 29) / 16) ** 2 + ((Z - 1) / 13) ** 2)
    fill(v, (dome <= 1) & (Z >= 1), white)
    fill(v, (np.hypot(X - C, Y - 29) <= 16) & (Z <= 1), white_dk, MAT_SATIN)
    tint(v, (dome <= 1) & (Z == 3), (150, 162, 190))
    tint(v, (dome <= 1) & (rrect(X, Z, 25, 38, 5, 7, 1) <= 0) & (Y > 29), (72, 80, 104))
    tint(v, (dome <= 1) & (np.hypot(X - C - 10, Z - 5.5) <= 1.2) & (Y > 29), (96, 230, 128), 0, True)
    v.soft = dome <= 1.05
    # Neck
    joints = [(C, 28, 13), (C, 22, 24), (C, 24, 35), (C, 32, 40)]
    for a, b in zip(joints, joints[1:]):
        v.tapered_limb(a, b, 2, 2, STEEL, material=MAT_CHROME)
    fill(v, ball(C, 28, 13) <= 4, STEEL_DK, MAT_SATIN)
    fill(v, ball(C, 32, 40) <= 4.4, STEEL, MAT_CHROME)
    # Screen
    panel = rrect(X, Z, 3, 60, 21, 61, 5)
    fill(v, (panel <= 0) & span(Y, 34, 39), white, MAT_SATIN)
    fill(v, (panel <= -2) & (Y == 33), white_dk, MAT_SATIN)
    tint(v, (panel <= 0) & (Y == 36), (136, 196, 240))
    tint(v, (Y == 33) & (rrect(X, Z, 20, 43, 47, 55, 2) <= 0) & (np.mod(Z, 3) == 0), (140, 150, 180))
    lcd = rrect(X, Z, 7, 56, 25, 57, 2)
    tint(v, (lcd <= 1.2) & (Y == 39), (60, 66, 96), 0)
    face = (lcd <= 0) & (Y == 39)
    tint(v, face, (22, 24, 66), 0, True)
    tint(v, face & (np.mod(X + Z, 14) < 7) & (Z < 32), (26, 28, 74))
    # Splash: a ring of dots, brightest at the head, over a progress bar
    hues = [(255, 92, 104), (255, 150, 60), (255, 214, 72), (120, 228, 104), (56, 214, 196), (72, 160, 255), (150, 118, 255), (244, 112, 220)]
    for k, hue in enumerate(hues):
        a = np.pi / 2 - k * np.pi / 4
        tint(v, face & (np.hypot(X - C - 9.6 * np.cos(a), Z - 44 - 9.6 * np.sin(a)) <= 2.7), hue)
    star = np.abs(X - C) + np.abs(Z - 44)
    tint(v, face & (star <= 4), (255, 255, 255))
    tint(v, face & (star <= 1), (120, 176, 255))
    tint(v, face & span(X, 17, 46) & span(Z, 28, 30), (60, 64, 126))
    tint(v, face & span(X, 17, 36) & span(Z, 28, 30), (112, 222, 255))
    return v, None


def seergpt():
    """Crystal ball full of violet mist and one gold star, on a tasselled cushion."""
    v, g = volume(), volume()
    velvet, velvet_hi, velvet_dk, gold = (150, 48, 176), (182, 72, 206), (92, 32, 134), (255, 200, 78)
    qx, qy = np.abs(X - C) / 25, np.abs(Y - C) / 25
    puff = np.clip((1 - qx**3.2) * (1 - qy**3.2), 0, 1) ** 0.55
    # Cushion sides bow inwards between the corners
    bow = 0.13 * (1 - np.minimum(qx, qy) ** 2)
    plan = np.maximum(qx, qy) <= 1 - bow
    fill(v, plan & (np.abs(Z - 8) <= 8 * puff + 0.6), velvet)
    tint(v, plan & (Z < 7), velvet_dk)
    v.soft = plan & (Z <= 17)
    fill(v, plan & (np.abs(Z - 8) <= 1) & (np.maximum(qx, qy) > 0.92 - bow), gold, MAT_SATIN)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tx, ty = C + sx * 24, C + sy * 24
            tint(v, plan & (Z > 9) & (np.hypot(X - tx + sx * 5, Y - ty + sy * 5) <= 5), velvet_hi)
            fill(v, ball(tx, ty, 8.5) <= 3, gold, MAT_CHROME)
            v.tapered_limb((tx, ty, 7), (tx + sx * 1.6, ty + sy * 1.6, 1.5), 1.6, 2.7, (240, 158, 52))
    # Claw stand
    r = np.hypot(X - C, Y - C)
    fill(v, (r <= 13) & (r >= 8) & span(Z, 15, 18), (214, 146, 48), MAT_SATIN)
    fill(v, (r <= 13.8) & (r >= 8) & span(Z, 19, 21), gold, MAT_CHROME)
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2
        ux, uy = np.cos(a), np.sin(a)
        v.tapered_limb((C + 13 * ux, C + 13 * uy, 20), (C + 16.6 * ux, C + 16.6 * uy, 28), 2.2, 1.4, gold, material=MAT_CHROME)
    # Inside: banked mist and a star
    cz, R = 41, 19.5
    d = ball(C, C, cz)
    ang = np.arctan2(Y - C, X - C)
    top = 34 + 2.4 * np.sin(ang * 3 + r * 0.3)
    mist = (d <= R - 1.6) & (Z <= top)
    fill(v, mist, (150, 58, 224), 0, True)
    swirl = np.sin(ang * 2 + r * 0.42)
    tint(v, mist & (swirl > 0.35), (206, 88, 236))
    tint(v, mist & (swirl < -0.6), (96, 48, 204))
    tint(v, mist & (d > R - 4) & (Z < 27), (84, 40, 186))
    sx, sy, sz = np.abs(X - C), np.abs(Y - C), np.abs(Z - 45)
    core = ball(C, C, 45)
    star = ((sx**0.6 + sy**0.6 + sz**0.6) ** (1 / 0.6) <= 12.5) | (core <= 4.4)
    fill(v, star, (255, 184, 40), 0, True)
    tint(v, star & (core <= 5), (255, 214, 84))
    for px, py, pz in ((-10, 3, 41), (9, 6, 51), (3, -11, 40), (-6, -8, 52), (11, -4, 41), (-2, 11, 53)):
        fill(v, (np.abs(X - C - px) + np.abs(Y - C - py) + np.abs(Z - pz)) <= 1.6, (255, 232, 255), 0, True)
    # The glass is one solid ball: only its front face is ever drawn
    glass = d <= R
    fill(g, glass, (176, 140, 255))
    g.soft = True
    for k in range(3):  # curved glints, so one always faces you
        a = np.angle(np.exp(1j * (ang - 0.95 - k * 2.094)))
        curve = np.hypot(a * 0.9, (Z - 52) / 9.0)
        glint = glass & (d > R - 2.6) & (((np.abs(a) < 0.3 - (Z - 48) * 0.02) & span(Z, 49, 54)) | (np.hypot(a * 14, Z - 45) < 1.8))
        tint(g, glint & (curve < 1), (250, 244, 255), 0, True)
    return v, g


def yui():
    """Cherry sunburst guitar, leaning into the chorus."""
    v = volume()
    lean, bx, bz = 0.5, 22.5, 16.5
    c, s = np.cos(lean), np.sin(lean)
    u = (X - bx) * s + (Z - bz) * c    # along the neck
    w = (X - bx) * c - (Z - bz) * s    # across it, treble side positive
    d = Y - C
    lower = np.hypot(w / 15.8, (u + 2) / 13.8)
    upper = np.hypot(w / 11.8, (u - 11.5) / 9.2)
    # Smooth union keeps a soft waist
    k = 0.22
    blend = np.clip(0.5 + 0.5 * (upper - lower) / k, 0, 1)
    shape = upper * (1 - blend) + lower * blend - k * blend * (1 - blend)
    body = (shape <= 1) & ~((np.hypot(w - 10.6, u - 19.5) <= 6.2))
    flat = body[:, 31, :]
    depth = np.repeat(inset(flat, 12)[:, None, :], N, 1)
    fill(v, body & (np.abs(d) <= 4.6), (146, 30, 50), MAT_SATIN)
    fill(v, body & (depth >= 4) & span(d, 0, 5.6), (146, 30, 50), MAT_SATIN)
    front = body & (d > 3)
    tint(v, front & (depth >= 3), (200, 44, 46))
    tint(v, front & (depth >= 5), (234, 98, 40))
    tint(v, front & (depth >= 7), (250, 150, 48))
    tint(v, front & (depth >= 9), (255, 188, 72))
    tint(v, body & (depth <= 1) & (np.abs(d) >= 3), CREAM)
    # Neck, frets, inlays
    neck = (np.abs(w) <= 2.9) & span(u, 9, 42)
    fill(v, neck & span(d, 0, 7), (124, 60, 48))
    tint(v, neck & (d > 5.4), (84, 44, 46))
    tint(v, neck & (d > 5.4) & (np.mod(u, 5.2) < 1.05), (206, 160, 104), MAT_SATIN)
    tint(v, neck & (d > 5.4) & (np.abs(w) <= 1.1) & (np.mod(u - 2.6, 10.4) < 1.8), (250, 250, 240))
    # Headstock and tuners
    head = (np.abs(w) <= 3.6 + (u - 41) * 0.14) & span(u, 41, 53) & ~((np.abs(w) <= 1.4) & (u > 51.6))
    fill(v, head & span(d, 1, 5.4), (46, 40, 58), MAT_SATIN)
    tint(v, (np.abs(w) <= 3.4) & span(u, 40.4, 41.8) & (d > 0), (252, 248, 232))
    tint(v, head & (d > 4.4) & (np.hypot(w, u - 47) <= 1.7), BRASS, MAT_CHROME)
    for tu in (43.6, 47, 50.4):
        fill(v, (np.abs(np.abs(w) - 5.9) <= 1.4) & (np.abs(u - tu) <= 1) & span(d, 2, 4), (236, 240, 248), MAT_CHROME)
    # Pickups, bridge, tailpiece, knobs
    for pu in (7.4, 0):
        fill(v, (rrect(w, u, -5, 5, pu - 2.4, pu + 2.4, 1) <= 0) & span(d, 4, 6.4), (48, 40, 52))
        fill(v, (rrect(w, u, -4, 4, pu - 1.4, pu + 1.4, 0.6) <= 0) & span(d, 6, 7.4), STEEL, MAT_CHROME)
    fill(v, (rrect(w, u, -5, 5, -6.2, -4.4, 0.6) <= 0) & span(d, 4, 7.4), BRASS, MAT_CHROME)
    fill(v, (rrect(w, u, -4.4, 4.4, -9.6, -8, 0.6) <= 0) & span(d, 4, 7.4), BRASS, MAT_CHROME)
    for kw, ku in ((9.6, -4), (11, -8.4), (6.6, -11)):
        fill(v, (np.hypot(w - kw, u - ku) <= 1.8) & span(d, 4, 7.4), (255, 206, 84), MAT_SATIN)
    fill(v, (stroke(w, u, (-8.6, 13), (-11, 17)) <= 1) & span(d, 4, 7.4), CREAM)
    # Strap button and backplate
    tint(v, (d < -3.4) & (rrect(w, u, -4, 4, -4, 6, 2) <= 0), (70, 40, 54))
    return v, None


def plotter():
    """Manhattan plot as Manhattan: one tower per chromosome, peaks lit where the signal is."""
    v = volume()
    fill(v, (rrect(X, Y, 1, 62, 12, 51, 4) <= 0) & span(Z, 0, 3), (52, 56, 92), MAT_SATIN)
    fill(v, (rrect(X, Y, 2, 61, 13, 50, 4) <= 0) & (Z == 4), (92, 98, 142))
    tint(v, (Z == 4) & span(Y, 31, 32) & (np.mod(X, 5) < 3) & span(X, 5, 58), (250, 224, 120))
    hues = [(64, 128, 236), (255, 146, 56), (54, 190, 170), (240, 88, 120), (140, 104, 232), (120, 196, 84), (250, 196, 64), (72, 186, 240)]
    rows = (
        (16, 27, [24, 38, 28, 57, 34, 26, 47, 30]),
        (36, 46, [14, 20, 29, 17, 22, 34, 15, 20]),
    )
    for ri, (ya, yb, heights) in enumerate(rows):
        for i, h in enumerate(heights):
            hue = np.array(hues[(i + ri * 3) % 8])
            xa = 4 + i * 7
            xb = xa + 5 + (i == 7)
            tower = span(X, xa, xb) & span(Y, ya, yb) & span(Z, 5, h)
            if h > 44:  # peaks step in towards a spire
                tower &= ~((Z > h - 14) & ((Y < ya + 2) | (Y > yb - 2)))
                tower &= ~((Z > h - 7) & ((X < xa + 1) | (X > xb - 1) | (Y < ya + 4) | (Y > yb - 4)))
            fill(v, tower, tuple(hue), MAT_SATIN)
            tint(v, tower & (Z <= 6), tuple((hue * 0.62).astype(int)))
            pane = (np.mod(Z - 8, 4) < 2) & (Z >= 8) & (Z <= h - 3)
            on_y = (np.mod(X - xa, 3) >= 1) & ((Y == ya) | (Y == yb) | (Y == ya + 2) | (Y == yb - 2))
            on_x = (np.mod(Y - ya, 4) >= 2) & ((X == xa) | (X == xb))
            lit = (np.floor((Z - 8) / 4) * 5 + np.floor((X + Y) / 3) * 3 + i * 2) % 7 > 1.5
            dark = tuple((hue * 0.45 + np.array((10, 10, 34))).astype(int))
            tint(v, tower & pane & (on_y | on_x), dark, 0)
            tint(v, tower & pane & (on_y | on_x) & lit, (255, 236, 160), 0, True)
            if h > 44:
                # Genome-wide significant: the top glows
                cx, cy = (xa + xb) / 2, (ya + yb) / 2
                tint(v, tower & (Z > h - 7), (255, 92, 92), 0, True)
                fill(v, (np.hypot(X - cx, Y - cy) <= 1.2) & span(Z, h, h + 5), (255, 220, 120), 0, True)
            else:
                fill(v, span(X, xa + 1, xa + 3) & span(Y, ya + 3, ya + 6) & span(Z, h, h + 2), (214, 220, 236))
    return v, None


def rational():
    """Suanpan abacus: p above the golden bar, q below it."""
    v = volume()
    lacquer, lacquer_hi = (70, 44, 78), (112, 70, 116)
    d = np.abs(Y - C)
    outer = rrect(X, Z, 1, 62, 5, 60, 4)
    inner = rrect(X, Z, 7, 56, 11, 54, 1.5)
    frame = (outer <= 0) & (inner > 0)
    fill(v, frame & (d <= 5), lacquer, MAT_SATIN)
    tint(v, frame & (outer > -1.4) & (d <= 5), lacquer_hi)
    tint(v, frame & (inner <= 1.4) & (d >= 4), (236, 172, 74))
    # The bar between the decks is the fraction line
    fill(v, span(X, 6, 57) & span(Z, 38, 41) & (d <= 5), BRASS, MAT_CHROME)
    fill(v, span(X, 8, 55) & span(Z, 39, 40) & (d <= 6), (255, 224, 116), 0, True)
    ax, az = np.abs(X - C), np.abs(Z - 32.5)
    fill(v, (outer <= 0.4) & (ax + az > 48) & (d <= 6), BRASS, MAT_CHROME)
    for s in (-1, 1):
        foot = np.abs(X - C - s * 23) <= 4
        fill(v, foot & (rrect(Y, Z, 19, 44, 0, 4, 1.5) <= 0), lacquer, MAT_SATIN)
        fill(v, foot & (d <= 7 - (Z - 4)) & span(Z, 4, 6), lacquer_hi, MAT_SATIN)
    coral, coral_dk = (250, 100, 88), (222, 66, 76)
    jade, jade_dk = (78, 206, 158), (44, 166, 136)
    # Beads per rod: one up top and three below, some pushed against the bar
    up = [1, 0, 1, 0, 1]
    low = [1, 3, 0, 2, 1]
    round_parts = np.zeros_like(X, bool)
    for i in range(5):
        rx = 12.7 + i * 9.4
        q = np.hypot(X - rx, Y - C)
        fill(v, (q <= 1.1) & span(Z, 11, 54), (222, 190, 120), MAT_CHROME)
        round_parts |= (q <= 5.2) & (Z < 53) & (Z > 11) & ((Z < 37) | (Z > 42))

        def bead(z, col):
            fill(v, (q / 4.5) ** 2 + ((Z - z) / 3.1) ** 2 <= 1, col, MAT_SATIN)

        bead(50.6 if up[i] else 44.8, coral if i % 2 == 0 else coral_dk)
        for j in range(3):
            pushed = j >= 3 - low[i]
            bead(14.2 + j * 5.6 + (9.4 if pushed else 0), (jade, jade_dk, (120, 226, 178))[(i + j) % 3])
    v.soft = round_parts
    return v, None


LETTERS = {
    "S": [[(4, 4.4), (2.2, 6.2), (-2.2, 6.2), (-4, 4.4), (-4, 2.2), (-2.2, 0.4), (2.2, -0.4), (4, -2.2), (4, -4.4), (2.2, -6.2), (-2.2, -6.2), (-4, -4.4)]],
    "K": [[(-3.6, 6.4), (-3.6, -6.4)], [(4, 6.4), (-2.8, 0)], [(-1, 1.2), (4.2, -6.4)]],
    "I": [[(0, 6.2), (0, -6.2)], [(-3.6, 6.2), (3.6, 6.2)], [(-3.6, -6.2), (3.6, -6.2)]],
}


def combinators():
    """S and K holding up I: three painted alphabet blocks."""
    v = volume()
    blocks = (
        ("S", 16.6, 32.5, 0, 0.12, (238, 78, 84), (255, 206, 200)),
        ("K", 46.4, 30.5, 0, -0.1, (52, 128, 232), (196, 224, 255)),
        ("I", 31.5, 31.5, 27, 0.42, (250, 176, 40), (255, 236, 176)),
    )
    half = 13
    for letter, cx, cy, z0, turn, hue, wash in blocks:
        lx, ly = turned(X, Y, turn, cx, cy)
        lz = Z - z0 - half
        ax, ay, az = np.abs(lx), np.abs(ly), np.abs(lz)
        big = np.maximum(np.maximum(ax, ay), az)
        edges = (ax > half - 1.1).astype(int) + (ay > half - 1.1) + (az > half - 1.1)
        solid = (big <= half) & (edges < 3) & (Z >= z0) & (Z < z0 + 27)
        fill(v, solid, hue)
        for along, up, depth in ((lx * np.sign(ly), lz, ay), (-ly * np.sign(lx), lz, ax), (lx, -ly, az)):
            on = solid & (depth > half - 3) & (depth >= big - 0.01)
            field = rrect(along, up, -9.6, 9.6, -9.6, 9.6, 2) <= 0
            tint(v, on & field, wash)
            glyph = np.minimum.reduce([stroke_path(along, up, p) for p in LETTERS[letter]])
            tint(v, on & (glyph <= 1.6), hue)
        carve(v, solid & (big <= half - 6))
        v.occ |= solid
    v.soft = True
    return v, None


def lambda_tool():
    """Pocket knife in OCaml orange with a white lambda; blade, driver and spanner fanned out."""
    v = volume()
    orange, orange_hi, orange_dk = (242, 118, 34), (255, 160, 74), (196, 76, 34)
    d = Y - C
    ad = np.abs(d)
    grip = stroke(X, Z, (14, 12.5), (49, 12.5))
    fill(v, (grip <= 10.6) & (ad <= 4.6), STEEL_DK, MAT_SATIN)
    carve(v, (grip <= 11) & (Z > 14) & (((ad > 1.5) & (ad < 2.6))))
    fill(v, (grip <= 11.2) & span(ad, 4.4, 8.2), orange, MAT_SATIN)
    fill(v, (grip <= 9.4) & span(ad, 8, 9.2), orange, MAT_SATIN)
    tint(v, (grip > 9.6) & span(ad, 4.4, 8.2), orange_dk)
    tint(v, (grip <= 9.4) & (grip > 8) & (ad > 8.4), orange_hi)
    for px in (13, 50):
        fill(v, (np.hypot(X - px, Z - 12.5) <= 2.4) & (ad <= 9.8), BRASS, MAT_CHROME)
    for front in (True, False):
        side = d > 0 if front else d < 0
        xx = X if front else (N - 1 - X)
        lam = np.minimum.reduce([
            stroke(xx, Z, (25.6, 19.4), (28.4, 19.4)), stroke(xx, Z, (28.4, 19.4), (36.4, 5.6)),
            stroke(xx, Z, (31.6, 13.6), (26.4, 5.6)), stroke(xx, Z, (36.4, 5.6), (38, 5.6)),
        ])
        fill(v, side & (lam <= 1.6) & span(ad, 8, 10.2), (255, 252, 240), 0, True)

    def tool(px, angle):
        """u runs out along the tool from its hinge, w across it."""
        c, s = np.cos(angle), np.sin(angle)
        return (X - px) * c + (Z - 13) * s, -(X - px) * s + (Z - 13) * c

    # Blade
    u, w = tool(16, 1.74)
    blade = span(u, 4, 47) & (w <= 5) & (w >= -4.4 + np.maximum(0, (u - 32) / 15) ** 1.4 * 9.4) & span(d, 2.2, 4.4)
    fill(v, blade, STEEL, MAT_CHROME)
    tint(v, blade & (w > 3), (240, 246, 255))
    tint(v, blade & span(u, 24, 38) & span(w, 0.4, 2), STEEL_DK)
    # Spanner
    u, w = tool(47, 1.36)
    fill(v, span(u, 4, 32) & (np.abs(w) <= 2.8) & span(d, -4.4, -1.4), STEEL, MAT_CHROME)
    jaw = np.hypot(u - 36, w)
    fill(v, (jaw <= 8) & ~((np.abs(w) <= 2.9) & (u > 35)) & span(d, -4.4, -1.4), STEEL, MAT_CHROME)
    tint(v, span(u, 14, 28) & (np.abs(w) <= 0.8) & span(d, -5, -1), STEEL_DK)
    # Driver, half open between them
    u, w = tool(47, 2.2)
    fill(v, span(u, 4, 27) & (np.abs(w) <= 1.7) & span(d, -0.8, 1.4), STEEL, MAT_CHROME)
    fill(v, span(u, 25, 32) & (np.abs(w) <= 3 - (u > 30)) & span(d, -0.8, 1.4), (240, 246, 255), MAT_CHROME)
    # Key ring
    ring = np.hypot(np.hypot(X - 60.2, Z - 5) - 3.2, d)
    fill(v, (ring <= 1.2), BRASS, MAT_CHROME)
    return v, None


def comboman():
    """Arcade stick: red ball top, six bright buttons, hot pink cabinet."""
    v = volume()
    pink, pink_dk, panel = (244, 76, 142), (176, 42, 112), (52, 48, 84)
    deck = 21.5 - (Y - 9) * 0.2
    plan = rrect(X, Y, 2, 61, 9, 54, 5)
    fill(v, (plan <= 0) & (Z >= 2) & (Z <= deck), pink, MAT_SATIN)
    tint(v, (plan <= 0) & (Z <= 4), pink_dk)
    tint(v, (plan <= 0) & (np.abs(Z - 7) < 1), (255, 214, 78))
    for fx in (9, 54):
        for fy in (15, 48):
            fill(v, (np.hypot(X - fx, Y - fy) <= 3.4) & (Z <= 1), RUBBER)
    face = (plan <= -2) & (Z > deck - 1.4) & (Z <= deck)
    tint(v, face, panel, 0)
    # Panel art: two speed stripes sweeping behind the stick
    sweep = (X - 4) + (Y - 9) * 0.8
    tint(v, face & span(sweep, 10, 13.4), (72, 214, 232))
    tint(v, face & span(sweep, 15.4, 17.4), (255, 214, 78))
    # Stick
    sx, sy = 16, 33
    base = 21.5 - (sy - 9) * 0.2
    q = np.hypot(X - sx, Y - sy)
    fill(v, (q <= 7) & span(Z, base - 2, base + 0.8), IRON_DK, MAT_SATIN)
    fill(v, (q <= 4.4) & span(Z, base, base + 2), (32, 32, 48), MAT_GLASS)
    v.tapered_limb((sx, sy, base), (sx + 1.6, sy, 37), 1.7, 1.7, STEEL, material=MAT_CHROME)
    fill(v, ball(sx + 1.8, sy, 42) <= 7.2, (236, 44, 52), MAT_CHROME)
    # Buttons in the usual arc
    keys = [(31, 38, (255, 86, 78)), (41, 35.5, (255, 204, 62)), (51.4, 36.5, (92, 220, 112)), (32.5, 26, (74, 156, 255)), (42.5, 23.5, (238, 244, 255)), (52.6, 24.5, (255, 142, 52))]
    for bx, by, col in keys:
        top = 21.5 - (by - 9) * 0.2
        b = np.hypot(X - bx, Y - by)
        fill(v, (b <= 4.9) & span(Z, top - 1, top + 1), (28, 26, 48), MAT_SATIN)
        fill(v, (b <= 3.9) & span(Z, top, top + 3.4), col, MAT_SATIN)
        tint(v, (b <= 2.1) & (Z > top + 1.8), tuple(min(255, c + 46) for c in col))
    for bx in (45, 52):
        top = 21.5 - 5 * 0.2
        fill(v, (np.hypot(X - bx, Y - 14.5) <= 1.9) & span(Z, top, top + 1.6), (244, 246, 255), MAT_SATIN)
    # Coin slot and start lamp on the front
    fill(v, (rrect(X, Z, 26, 37, 5, 12, 1.5) <= 0) & span(Y, 52, 55), (255, 214, 78), MAT_SATIN)
    tint(v, (rrect(X, Z, 28.5, 34.5, 7.6, 9.4, 0) <= 0) & (Y >= 54), (48, 36, 60), 0)
    v.soft = ball(sx + 1.8, sy, 42) <= 7.4
    # Cable tail
    fill(v, rod((C, 9, 8), (C, 5, 8)) <= 2.2, IRON, MAT_SATIN)
    return v, None


def satori():
    """Vermilion brush rack shaped like a gate, inkstone waiting underneath."""
    v = volume()
    red, red_dk, black, wood = (232, 74, 48), (182, 48, 50), (50, 44, 62), (118, 72, 58)
    d = np.abs(Y - C)
    ax = np.abs(X - C)
    fill(v, (rrect(X, Y, 4, 59, 15, 48, 3) <= 0) & span(Z, 1, 4), wood)
    tint(v, (rrect(X, Y, 4, 59, 15, 48, 3) <= -1.5) & (Z == 4), (160, 104, 74))
    tint(v, (Z == 4) & (np.mod(Y + np.sin(X * 0.25), 6) < 1) & (rrect(X, Y, 4, 59, 15, 48, 3) <= -1.5), (138, 86, 66))
    fill(v, (ax >= 18) & (ax <= 24) & (d <= 13) & (Z <= 1), black)
    # Posts lean in slightly, black shoes
    lean = 21.5 - (Z - 5) * 0.035
    post = np.hypot(ax - lean, Y - C)
    fill(v, (post <= 2.9) & span(Z, 5, 53), red, MAT_SATIN)
    fill(v, (post <= 3.8) & span(Z, 5, 9), black, MAT_SATIN)
    # Tie beam, tablet, lintel with upswept ends
    fill(v, (ax <= 26.5) & (d <= 1.8) & span(Z, 43, 46), red, MAT_SATIN)
    fill(v, (ax <= 3.4) & (d <= 2.6) & span(Z, 45, 54), BRASS, MAT_CHROME)
    tint(v, (ax <= 1.6) & (d >= 2) & span(Z, 48, 51), black, 0)
    sweep = (ax / 30) ** 2.4 * 5
    fill(v, (ax <= 28) & (d <= 3) & (Z >= 51 + sweep) & (Z <= 54.4 + sweep), red_dk, MAT_SATIN)
    fill(v, (ax <= 30.6) & (d <= 4.6) & (Z >= 54 + sweep) & (Z <= 57.6 + sweep), black, MAT_SATIN)
    tint(v, (ax <= 30.6) & (d <= 4.6) & (Z >= 56.6 + sweep) & (Z <= 57.6 + sweep), (98, 88, 118))
    # Three brushes
    for bx, size, tip, handle in ((19.6, 1, 13, (240, 202, 118)), (31.5, 1.3, 9, (74, 190, 146)), (43.4, 0.9, 16, (240, 202, 118))):
        q = np.hypot(X - bx, Y - C)
        belly = tip + 12 * size
        hair = np.where(Z < belly - 4 * size, 0.7 + (Z - tip) / (8 * size) * 2.7, 3.4 - (Z - belly + 4 * size) * 0.22) * size
        fill(v, (q <= hair) & span(Z, tip, belly), (252, 244, 224))
        tint(v, (q <= hair + 0.5) & span(Z, tip, tip + 6 * size), (82, 86, 158))
        fill(v, (q <= 2.5 * size) & span(Z, belly, belly + 2.4), (92, 54, 60), MAT_SATIN)
        fill(v, (q <= 1.75 * size) & span(Z, belly + 2, 41), handle, MAT_SATIN)
        tint(v, (q <= 1.75 * size) & np.isin(Z, (31, 37)), tuple(int(c * 0.72) for c in handle))
        fill(v, (q <= 1.2) & span(Z, 40, 43), (226, 66, 60))
    # Inkstone with a wet pool
    stone = rrect(X, Y, 18, 45, 21, 43, 4)
    fill(v, (stone <= 0) & span(Z, 5, 9), (88, 94, 122), MAT_SATIN)
    tint(v, (stone <= 0) & (stone > -1.6) & (Z == 9), (136, 144, 176))
    pool = np.hypot((X - C) / 10, (Y - 32) / 7.6) <= 1
    carve(v, pool & (Z == 9))
    tint(v, pool & (Z == 8), (30, 30, 58), MAT_GLASS)
    tint(v, (Z == 8) & (np.abs(np.hypot((X - C), (Y - C) * 1.2) - 5) < 0.8), (84, 96, 170), 0)
    # Red seal block
    fill(v, span(X, 49, 53) & span(Y, 39, 43) & span(Z, 5, 11), (246, 240, 226), MAT_SATIN)
    fill(v, span(X, 49, 53) & span(Y, 39, 43) & span(Z, 5, 6), (224, 52, 60))
    return v, None


def domainsquare():
    """Desk globe tiled in colour hashes, one square per domain."""
    v = volume()
    r = np.hypot(X - C, Y - C)
    wood, wood_hi = (128, 74, 54), (182, 116, 72)
    fill(v, (r <= 14) & span(Z, 0, 2), wood)
    fill(v, (r <= 12) & (Z == 3), wood_hi)
    fill(v, (r <= 4 + np.maximum(0, 6 - Z) * 1.3) & span(Z, 4, 9), BRASS, MAT_CHROME)
    cz, R = 36, 20.5
    tilt = 0.41
    # Axis leans in the x-z plane
    lx = (X - C) * np.cos(tilt) - (Z - cz) * np.sin(tilt)
    lz = (X - C) * np.sin(tilt) + (Z - cz) * np.cos(tilt)
    ly = Y - C
    d = np.sqrt(lx**2 + ly**2 + lz**2)
    globe = d <= R
    fill(v, globe, (44, 46, 72), MAT_SATIN)
    palette = [(238, 66, 78), (255, 150, 44), (255, 218, 70), (84, 204, 104), (44, 188, 206), (62, 118, 240), (164, 92, 236), (250, 120, 188), (248, 248, 252)]
    lat = np.arcsin(np.clip(lz / np.maximum(d, 1e-3), -1, 1))
    lon = np.arctan2(ly, lx) + np.pi
    bands = 7
    band = np.clip(np.floor((lat / np.pi + 0.5) * bands), 0, bands - 1).astype(int)
    last = {}
    for b in range(bands):
        mid = ((b + 0.5) / bands - 0.5) * np.pi
        n = max(3, int(round(2 * np.pi * np.cos(mid) / (np.pi / bands))))
        frac = np.mod(lon / (2 * np.pi) * n + b * 0.5, n)
        cell = np.floor(frac).astype(int) % n
        gx = np.abs(np.mod(frac, 1) - 0.5) * 2 * np.pi * np.cos(lat) / n * R
        gz = np.abs(lat - mid) * R
        size = np.pi / bands * R / 2
        tile = globe & (band == b) & (d > R - 3) & (gx < size - 0.75 - (n == 3) * 0.1) & (gz < size - 0.75)
        for k in range(n):
            pick = (b * 5 + k * 4 + (b * k) % 3) % len(palette)
            if pick == last.get("p"):
                pick = (pick + 2) % len(palette)
            last["p"] = pick
            tint(v, tile & (cell == k), palette[pick], MAT_SATIN)
    v.soft = d <= R + 0.5
    # Meridian arm: a C from pole to pole on the leaning side
    ring = np.hypot(lx, lz)
    arm = (np.abs(ring - 24.4) <= 1.7) & (np.abs(ly) <= 1.9) & (lx >= -2.4)
    fill(v, arm, BRASS, MAT_CHROME)
    tint(v, arm & (np.mod(np.arctan2(lz, lx) * 12 / np.pi + 0.15, 1) < 0.3), BRASS_DK, MAT_SATIN)
    fill(v, (np.hypot(lx, ly) <= 1.8) & (np.abs(lz) >= R - 1) & (np.abs(lz) <= 25), BRASS_DK, MAT_SATIN)
    for s in (-1, 1):
        fill(v, np.sqrt(lx**2 + ly**2 + (lz - s * 25.6) ** 2) <= 2.7, BRASS, MAT_CHROME)
    fill(v, (r <= 3.2) & span(Z, 8, 13) & (ring > R + 1), BRASS, MAT_CHROME)
    return v, None


def roguerush():
    """Dungeon chest thrown open on a heap of loot, with somebody's sword still in it."""
    v = volume()
    oak, oak_dk, oak_hi = (170, 98, 52), (116, 62, 46), (206, 130, 72)
    iron, iron_hi = (86, 92, 120), (142, 150, 180)
    x0, x1, y0, y1 = 5, 58, 19, 50
    band = (np.abs(X - 9) <= 2.6) | (np.abs(X - 54) <= 2.6)
    tub = span(X, x0, x1) & span(Y, y0, y1) & span(Z, 0, 23)
    fill(v, tub, oak)
    tint(v, tub & (np.mod(Z, 6) == 5), oak_dk)
    tint(v, tub & (np.mod(Z, 6) == 4), oak_hi)
    tint(v, tub & (band | (Z <= 2) | (Z >= 21)), iron, MAT_SATIN)
    fill(v, span(X, x0 - 1, x1 + 1) & span(Y, y0 - 1, y1 + 1) & span(Z, 21, 23), iron, MAT_SATIN)
    carve(v, span(X, x0 + 3, x1 - 3) & span(Y, y0 + 3, y1 - 3) & (Z >= 14))
    for bx in (9, 54):
        for bz in (5, 12, 19):
            fill(v, (np.hypot(X - bx, Z - bz) <= 1.3) & (Y == y1 + 1), iron_hi, MAT_CHROME)
    # Lid, swung back about the rear edge
    a = 1.12
    hy, hz = Y - y0, Z - 24
    cy = hy * np.cos(a) + hz * np.sin(a)
    cz = -hy * np.sin(a) + hz * np.cos(a)
    mid, half = (y1 - y0) / 2, (y1 - y0) / 2 + 0.6
    arch = np.hypot(cy - mid, cz * 1.12)
    lid = (arch <= half) & (cz >= 0) & span(X, x0, x1)
    fill(v, lid, oak)
    ang = np.arctan2(cz, cy - mid)
    tint(v, lid & (np.mod(ang * 5.1, 2) < 0.36), oak_dk)
    tint(v, lid & (band | (cz <= 2.6)), iron, MAT_SATIN)
    carve(v, (arch <= half - 3.4) & (cz >= -1) & span(X, x0 + 3, x1 - 3) & (Z > 23))
    tint(v, lid & (arch <= half - 2) & span(X, x0 + 3, x1 - 3), (150, 38, 62), 0)
    # Loot
    heap = 24 + 7.5 * np.clip(1 - ((X - 30) / 24) ** 2 - ((Y - 35) / 15) ** 2, 0, 1) ** 0.6
    inside = span(X, x0 + 3, x1 - 3) & span(Y, y0 + 3, y1 - 3)
    gold = inside & (Z >= 13) & (Z <= heap)
    fill(v, gold, (250, 188, 52), MAT_SATIN)
    rng = np.random.default_rng(9)
    for k in range(60):
        px, py = rng.uniform(11, 52), rng.uniform(24, 45)
        pz = 24 + 7.5 * max(0.0, 1 - ((px - 30) / 24) ** 2 - ((py - 35) / 15) ** 2) ** 0.6
        coin = (np.hypot(X - px, Y - py) <= 2.6) & (np.abs(Z - pz) <= 0.6) & inside
        fill(v, coin, ((255, 222, 96), (255, 204, 66), (228, 148, 40))[k % 3], MAT_CHROME if k % 3 else 0, k % 4 == 0)
    for px, py, pz, hue in ((18, 41, 27, (240, 58, 84)), (40, 42, 28, (62, 214, 140)), (24, 30, 31, (84, 150, 255))):
        gem = (np.abs(X - px) + np.abs(Y - py)) / 4.4 + np.abs(Z - pz) / 4.4 <= 1
        fill(v, gem, hue, 0, True)
        tint(v, gem & (X < px) & (Z >= pz), tuple(min(255, c + 80) for c in hue))
    # Sword, point down
    lean = 0.16
    u = (Z - 28) * np.cos(lean) + (X - 41) * np.sin(lean)
    w = (X - 41) * np.cos(lean) - (Z - 28) * np.sin(lean)
    dy = np.abs(Y - 35)
    fill(v, span(u, 0, 17) & (np.abs(w) <= 2.9) & (dy <= 1.2), STEEL, MAT_CHROME)
    tint(v, span(u, 0, 17) & (np.abs(w) <= 0.8) & (dy <= 1.3), STEEL_DK)
    fill(v, span(u, 17, 19.6) & (np.abs(w) <= 7.6) & (dy <= 2.2), BRASS, MAT_CHROME)
    fill(v, span(u, 19, 28) & (np.hypot(w, dy) <= 1.9), (104, 64, 176))
    tint(v, span(u, 19, 28) & (np.hypot(w, dy) <= 2) & (np.mod(u, 3) < 1), (66, 40, 122))
    fill(v, np.sqrt((u - 30) ** 2 + w**2 + dy**2) <= 3, BRASS, MAT_CHROME)
    # Lock plate
    fill(v, (rrect(X, Z, 25, 38, 11, 24, 2) <= 0) & span(Y, 50, 52), BRASS, MAT_CHROME)
    hole = np.minimum(np.hypot(X - C, Z - 19) - 1.9, np.maximum(np.abs(X - C) - 0.9, np.abs(Z - 16) - 2.4))
    tint(v, (hole <= 0) & (Y >= 51), (40, 30, 44), 0)
    return v, None


def swaytalk():
    """Teal walkie-talkie with a tiled window layout on its little screen."""
    v = volume()
    teal, teal_dk, teal_hi, yellow, red = (30, 168, 168), (18, 116, 130), (86, 214, 204), (255, 206, 56), (240, 66, 70)
    fill(v, (rrect(X, Y, 15, 48, 22, 42, 5) <= 0) & span(Z, 0, 39), teal, MAT_SATIN)
    fill(v, (rrect(X, Y, 15, 48, 22, 42, 5) <= -1.6) & (Z == 40), teal_hi, MAT_SATIN)
    trim = rrect(X, Y, 14, 49, 21, 43, 6) <= 0
    fill(v, trim & span(Z, 0, 3), teal_dk)
    fill(v, trim & span(Z, 20, 21), yellow, MAT_SATIN)
    fill(v, trim & span(Z, 36, 38), teal_dk)
    # Screen: one big window, two small ones
    fill(v, (rrect(X, Z, 17, 46, 22, 36, 2) <= 0) & span(Y, 41, 44), (40, 44, 66), MAT_SATIN)
    glass = (rrect(X, Z, 19, 44, 24, 34, 1) <= 0) & (Y == 44)
    tint(v, glass, (20, 40, 64), 0, True)
    tint(v, glass & span(X, 20, 31) & span(Z, 25, 33), (110, 236, 150))
    tint(v, glass & span(X, 33, 43) & span(Z, 30, 33), (255, 190, 80))
    tint(v, glass & span(X, 33, 43) & span(Z, 25, 28), (100, 180, 255))
    # Speaker
    grille = np.hypot(X - C, Z - 11)
    fill(v, (grille <= 8.4) & span(Y, 41, 44), yellow, MAT_SATIN)
    fill(v, (grille <= 6.8) & (Y == 44), (44, 48, 70))
    tint(v, (grille <= 6) & (Y == 44) & (np.mod(Z, 3) < 1), (116, 124, 156))
    # Antenna: rubber boot, three telescoping sections, bead
    q = np.hypot(X - 21, Y - 31)
    fill(v, (q <= 4.2) & span(Z, 39, 44), IRON_DK, MAT_SATIN)
    for z0, z1, w in ((44, 50, 2.6), (50, 55, 2.1), (55, 60, 1.6)):
        fill(v, (q <= w) & span(Z, z0, z1), STEEL, MAT_CHROME)
        tint(v, (q <= w) & (Z == z1), STEEL_DK)
    fill(v, ball(21, 31, 61) <= 2.7, red, MAT_SATIN)
    # Channel knob and volume knob
    for kx, h, col in ((33, 45, yellow), (42, 43, red)):
        k = np.hypot(X - kx, Y - 31)
        fill(v, (k <= 3.6) & span(Z, 40, h), col, MAT_SATIN)
        tint(v, (k > 2.6) & (k <= 3.6) & (np.cos(np.arctan2(Y - 31, X - kx) * 6) > 0.4) & span(Z, 40, h - 1), tuple(int(c * 0.72) for c in col))
    # Push-to-talk
    talk = rrect(Y, Z, 27, 37, 23, 34, 2) <= 0
    fill(v, talk & span(X, 48, 51), red, MAT_SATIN)
    tint(v, talk & (X >= 50) & (np.mod(Z, 3) == 0), (182, 40, 58))
    # Belt clip and battery door
    tint(v, (Y <= 22) & (np.abs(rrect(X, Z, 20, 43, 6, 18, 2)) < 0.7), teal_dk)
    fill(v, (rrect(X, Z, 27, 36, 12, 35, 2) <= 0) & span(Y, 18, 20), STEEL, MAT_CHROME)
    fill(v, (rrect(X, Z, 28, 35, 28, 34, 1) <= 0) & span(Y, 20, 22), STEEL_DK, MAT_SATIN)
    return v, None


def resume():
    """Visitor badge on a cobalt lanyard: the coldboot mark, a few lines, a barcode."""
    v = volume()
    cobalt, cobalt_hi, cobalt_dk = (53, 84, 176), (98, 132, 226), (34, 54, 128)
    d = np.abs(Y - C)
    card = rrect(X, Z, 11, 52, 0, 42, 4)
    slot = rrect(X, Z, 26, 37, 37.6, 40, 1.2) <= 0
    fill(v, (card <= 0) & (d <= 2.6), (250, 250, 252), MAT_SATIN)
    fill(v, (card <= 0) & (card > -1.7) & (d <= 3.6), cobalt_hi, MAT_SATIN)
    tint(v, (card <= -1.6) & (Z >= 32) & (d >= 1.5), cobalt)
    carve(v, slot)
    # Lanyard: a flat ribbon loop, narrowing into a steel clip
    ribbon = np.hypot((X - C) / 15.5, (Z - 55.5) / 8.4)
    loop = np.abs(ribbon - 1) * 10
    fall = stroke(np.abs(X - C), Z, (13.6, 51.4), (1.5, 46))
    strap = ((loop <= 1.35) & (Z >= 51)) | ((fall <= 1.7) & (Z >= 45.5))
    fill(v, strap & (d <= 3), cobalt, MAT_SATIN)
    tint(v, strap & (d <= 1), (255, 206, 84))
    fill(v, (rrect(X, Z, 28, 35, 42, 48, 1.5) <= 0) & (d <= 2.6), STEEL, MAT_CHROME)
    fill(v, (np.abs(X - C) <= 1.6) & span(Z, 36, 43) & (d <= 3.6), STEEL_DK, MAT_CHROME)
    for front in (True, False):
        side = (Y > C) if front else (Y < C)
        xx = X if front else (N - 1 - X)
        ink = side & (d >= 1.5) & (card <= -1.6)
        # The coldboot mark: four overlapping circles around a cobalt star
        px, pz, half = 21.5, 21.5, 7.5
        u, w = xx - px, Z - pz
        square = ink & (np.maximum(np.abs(u), np.abs(w)) <= half)
        quads = [
            ((u < 0) & (w > 0), (240, 142, 70), (206, 112, 96)),
            ((u >= 0) & (w > 0), (104, 84, 190), (74, 62, 214)),
            ((u < 0) & (w <= 0), (232, 104, 120), (180, 84, 170)),
            ((u >= 0) & (w <= 0), (244, 200, 80), (206, 178, 116)),
        ]
        for quad, corner, lens in quads:
            tint(v, square & quad, corner)
            tint(v, square & quad & (np.hypot(np.abs(u), np.abs(w)) <= half), lens)
        tint(v, square & (np.hypot(np.abs(u) - half, np.abs(w) - half) > half), (76, 128, 220))
        # Name and two lines
        for z, a, b, col in ((27, 32, 47, cobalt_dk), (26, 32, 47, cobalt_dk), (22, 32, 45, (150, 158, 186)), (18, 32, 47, (150, 158, 186)), (15, 32, 41, (150, 158, 186))):
            tint(v, ink & (Z == z) & span(xx, a, b), col, 0)
        bars = np.isin(xx, (14, 15, 17, 19, 20, 21, 23, 25, 26, 28, 30, 31, 33, 34, 35, 37, 39, 41, 42, 44, 45, 47, 49))
        tint(v, ink & span(Z, 4, 10) & bars, INK, 0)
    return v, None


MORE_TOYS = {
    "bounded-reweighting": bounded_reweighting,
    "one-bit": one_bit,
    "guix-parameters": guix_parameters,
    "plyppy": plyppy,
    "seergpt": seergpt,
    "yui": yui,
    "plotter": plotter,
    "rational": rational,
    "combinators": combinators,
    "lambda-tool": lambda_tool,
    "comboman": comboman,
    "satori": satori,
    "domainsquare": domainsquare,
    "roguerush": roguerush,
    "swaytalk": swaytalk,
    "resume": resume,
}
