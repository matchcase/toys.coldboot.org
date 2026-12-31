#!/usr/bin/env python3
"""Turns Liberation Sans, rasterised at 11px with no anti-aliasing, into a pixel webfont.

    python3 scripts/build_font.py

Needs fonttools, brotli, Pillow and the Liberation fonts. The result is a modified version of
Liberation Sans under the SIL Open Font License, renamed as the licence requires.
"""
from pathlib import Path

import numpy as np
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "assets" / "fonts"
SOURCE = "/usr/share/fonts/liberation/LiberationSans-{}.ttf"
SIZE, UNIT, BASE = 11, 100, 10
CHARS = [chr(c) for c in range(32, 127)] + list("λ·–\u2014’←→×")


def glyph(font, ch):
    img = Image.new("1", (24, 18))
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"
    draw.text((4, BASE), ch, fill=1, font=font, anchor="ls")
    bits = np.asarray(img)
    ink = np.flatnonzero(bits.any(axis=0))
    if not len(ink):
        return TTGlyphPen(None).glyph(), 3 * UNIT
    left = ink[0]  # every glyph gets the same one-pixel gap, like a real bitmap font
    pen = TTGlyphPen(None)
    for r, row in enumerate(bits):
        c = 0
        while c < len(row):
            if not row[c]:
                c += 1
                continue
            e = c
            while e < len(row) and row[e]:
                e += 1
            x0, x1, y1 = (c - left) * UNIT, (e - left) * UNIT, (BASE - r) * UNIT
            pen.moveTo((x0, y1 - UNIT))
            pen.lineTo((x0, y1))
            pen.lineTo((x1, y1))
            pen.lineTo((x1, y1 - UNIT))
            pen.closePath()
            c = e
    return pen.glyph(), int(ink[-1] - left + 2) * UNIT


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for style, weight in (("Regular", 400), ("Bold", 700)):
        font = ImageFont.truetype(SOURCE.format(style), SIZE)
        names = [".notdef"] + [f"g{ord(c):04x}" for c in CHARS]
        glyphs, metrics = {".notdef": TTGlyphPen(None).glyph()}, {".notdef": (5 * UNIT, 0)}
        for c, n in zip(CHARS, names[1:]):
            glyphs[n], adv = glyph(font, c)
            metrics[n] = (adv, 0)
        fb = FontBuilder(SIZE * UNIT, isTTF=True)
        fb.setupGlyphOrder(names)
        fb.setupCharacterMap({ord(c): n for c, n in zip(CHARS, names[1:])})
        fb.setupGlyf(glyphs)
        fb.setupHorizontalMetrics({n: (a, getattr(glyphs[n], "xMin", 0) or 0) for n, (a, _) in metrics.items()})
        fb.setupHorizontalHeader(ascent=10 * UNIT, descent=-3 * UNIT)
        fb.setupNameTable({
            "familyName": "Toybox Pixel", "styleName": style,
            "copyright": "Modified from Liberation Sans, (c) 2012 Red Hat, Inc.",
            "licenseDescription": "SIL Open Font License, Version 1.1", "licenseInfoURL": "https://openfontlicense.org",
        })
        fb.setupOS2(sTypoAscender=10 * UNIT, sTypoDescender=-3 * UNIT, sTypoLineGap=0,
                    usWinAscent=10 * UNIT, usWinDescent=3 * UNIT, usWeightClass=weight)
        fb.setupPost()
        fb.font.flavor = "woff2"
        path = OUT / f"toybox-pixel-{style.lower()}.woff2"
        fb.save(path)
        print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
