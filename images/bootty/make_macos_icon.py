"""Make the macOS icons of bootty from the drawing in make_icon.py.

Usage: python3 make_macos_icon.py REPO_ROOT

Writes:
- images/bootty/bootty.icon: an Icon Composer icon. The background is a
  gradient fill and the ghost is one layer, so that macOS can apply its
  own icon shape and effects.
- macos/Assets.xcassets/AppIconImage.imageset: flat PNG images of the
  icon on the macOS icon grid (an 824 point tile in a 1024 point canvas).
  The app shows these images in its windows.
"""
import json
import os
import sys

import cairo

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_icon  # noqa: E402


def ghost_layer(path):
    """The ghost only, on a transparent 1024 canvas."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1024, 1024)
    cr = cairo.Context(surf)
    make_icon.draw(cr, simple=False, background=False)
    surf.write_to_png(path)


def flat_icon(size, path):
    """The full icon, scaled into the macOS icon grid."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    cr.scale(size / 1024, size / 1024)
    # The tile of make_icon.py is 1008 wide at offset 8. The macOS tile
    # is 824 wide at offset 100.
    k = 824 / 1008
    cr.translate(100, 100)
    cr.scale(k, k)
    cr.translate(-8, -8)
    make_icon.draw(cr, simple=size * k <= 32)
    surf.write_to_png(path)


def srgb(c):
    return "srgb:%.5f,%.5f,%.5f,1.00000" % c


def main():
    root = sys.argv[1]

    icon = os.path.join(root, "images", "bootty", "bootty.icon")
    assets = os.path.join(icon, "Assets")
    os.makedirs(assets, exist_ok=True)
    ghost_layer(os.path.join(assets, "ghost.png"))
    spec = {
        "fill": {
            "linear-gradient": [
                srgb(make_icon.TILE_TOP),
                srgb(make_icon.TILE_BOTTOM),
            ]
        },
        "groups": [
            {
                "layers": [
                    {
                        "glass": False,
                        "image-name": "ghost.png",
                        "name": "ghost",
                    }
                ],
                "shadow": {"kind": "neutral", "opacity": 0.5},
                "translucency": {"enabled": False, "value": 0.5},
            }
        ],
        "supported-platforms": {"squares": "shared"},
    }
    with open(os.path.join(icon, "icon.json"), "w") as f:
        json.dump(spec, f, indent=2)
        f.write("\n")

    imageset = os.path.join(
        root, "macos", "Assets.xcassets", "AppIconImage.imageset")
    for name, size in [
        ("macOS-AppIcon-1024px.png", 1024),
        ("macOS-AppIcon-512px.png", 512),
        ("macOS-AppIcon-256px-128pt@2x.png", 256),
    ]:
        flat_icon(size, os.path.join(imageset, name))


if __name__ == "__main__":
    main()
