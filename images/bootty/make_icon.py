"""Render the BooTTY icon: a pride-rainbow ghost on a dark terminal tile.

Usage: python3 make_icon.py OUT_DIR
Writes OUT_DIR/<size>.png for each size. All geometry is on a 1024 grid.
"""
import math
import os
import sys

import cairo

SIZES = [16, 32, 64, 128, 256, 512, 1024, 2048]

# Six-stripe pride flag.
STRIPES = [
    (0xE4, 0x03, 0x03),  # red
    (0xFF, 0x8C, 0x00),  # orange
    (0xFF, 0xED, 0x00),  # yellow
    (0x00, 0x80, 0x26),  # green
    (0x24, 0x40, 0x8E),  # blue
    (0x73, 0x29, 0x82),  # violet
]


def rgb(c, a=1.0):
    return (c[0] / 255, c[1] / 255, c[2] / 255, a)


def rounded_rect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def ghost_path(cr, cx, top, w, h, waves):
    """A ghost: half-circle head, straight sides, and a hem of round
    scallops. The scallops hang below top + h by w / waves / 2."""
    r = w / 2
    left, right = cx - r, cx + r
    bottom = top + h
    seg = w / waves
    cr.new_path()
    cr.arc(cx, top + r, r, math.pi, 2 * math.pi)
    cr.line_to(right, bottom)
    # Scallops from right to left (each a half circle facing down).
    for i in range(waves):
        mid = right - seg * (i + 0.5)
        cr.arc(mid, bottom, seg / 2, 0, math.pi)
    cr.line_to(left, top + r)
    cr.close_path()


# Tile gradient, top and bottom (also used by make_macos_icon.py).
TILE_TOP = (0.17, 0.16, 0.22)
TILE_BOTTOM = (0.08, 0.07, 0.11)


def draw(cr, simple, background=True):
    if background:
        # Full-bleed tile, the same size as other COSMIC app icons (for
        # example Brave Origin). No drop shadow.
        rounded_rect(cr, 8, 8, 1008, 1008, 230)
        grad = cairo.LinearGradient(0, 0, 0, 1024)
        grad.add_color_stop_rgb(0, *TILE_TOP)
        grad.add_color_stop_rgb(1, *TILE_BOTTOM)
        cr.set_source(grad)
        cr.fill_preserve()
        cr.set_line_width(10)
        cr.set_source_rgba(1, 1, 1, 0.10)
        cr.stroke()

    # Draw the ghost 25% larger than its design size, around the center.
    cr.translate(512, 512)
    cr.scale(1.25, 1.25)
    cr.translate(-512, -512)

    # Ghost, filled with horizontal pride stripes.
    gx, gtop, gw, gh = 512, 200, 560, 540
    cr.save()
    ghost_path(cr, gx, gtop, gw, gh, 3)
    cr.clip()
    y0 = gtop
    total = gh + gw / 3 / 2
    band = total / len(STRIPES)
    for i, c in enumerate(STRIPES):
        cr.rectangle(gx - gw, y0 + i * band, gw * 2, band + 1)
        cr.set_source_rgba(*rgb(c))
        cr.fill()
    # Gentle top highlight for depth.
    hl = cairo.LinearGradient(0, gtop, 0, gtop + gh)
    hl.add_color_stop_rgba(0, 1, 1, 1, 0.22)
    hl.add_color_stop_rgba(0.5, 1, 1, 1, 0.0)
    cr.set_source(hl)
    cr.paint()
    cr.restore()

    # Outline so the ghost reads on any background.
    ghost_path(cr, gx, gtop, gw, gh, 3)
    cr.set_line_width(14 if not simple else 26)
    cr.set_source_rgba(1, 1, 1, 0.9)
    cr.stroke()

    # Eyes: white with dark pupils.
    for ex in (gx - 105, gx + 105):
        cr.arc(ex, 400, 62, 0, 2 * math.pi)
        cr.set_source_rgb(1, 1, 1)
        cr.fill()
        cr.arc(ex + 14, 410, 30, 0, 2 * math.pi)
        cr.set_source_rgb(0.08, 0.07, 0.11)
        cr.fill()

    if simple:
        return

    # Terminal prompt ">_" on the ghost body.
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_width(34)
    cr.set_source_rgb(1, 1, 1)
    cr.move_to(gx - 120, 540)
    cr.line_to(gx - 50, 595)
    cr.line_to(gx - 120, 650)
    cr.stroke()
    cr.move_to(gx + 10, 655)
    cr.line_to(gx + 120, 655)
    cr.stroke()


def render(size, path):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    cr.scale(size / 1024, size / 1024)
    # Small sizes drop the prompt and use a thicker outline.
    draw(cr, simple=size <= 32)
    surf.write_to_png(path)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for s in SIZES:
        render(s, os.path.join(out, f"{s}.png"))


if __name__ == "__main__":
    main()
