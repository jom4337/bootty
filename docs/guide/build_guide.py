#!/usr/bin/env python3
"""Build the BooTTY user's guide as one self-contained HTML file."""
import base64, html, os, sys

# Usage: build_guide.py OUTPUT.html [THEMES_DIR]
# THEMES_DIR defaults to the themes of a BooTTY installed in ~/.local.
HERE = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(HERE, "..", "..", "images", "gnome", "256.png")
OUT = sys.argv[1]
THEMES_DIR = os.path.expanduser(sys.argv[2] if len(sys.argv) > 2 else "~/.local/share/bootty/themes")

DEFAULT_PALETTE = ["#1d1f21", "#cc6666", "#b5bd68", "#f0c674", "#81a2be", "#b294bb", "#8abeb7", "#c5c8c6",
                   "#666666", "#d54e53", "#b9ca4a", "#e7c547", "#7aa6da", "#c397d8", "#70c0b1", "#eaeaea"]


def norm(c):
    c = c.strip()
    if not c.startswith("#"):
        c = "#" + c
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c.lower()


def load_theme(path):
    t = {"palette": {}}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = [s.strip() for s in line.split("=", 1)]
            if k == "palette":
                i, c = v.split("=", 1)
                t["palette"][int(i)] = norm(c)
            else:
                t[k] = norm(v) if k != "name" else v
    pal = [t["palette"].get(i, DEFAULT_PALETTE[i]) for i in range(16)]
    t["pal"] = pal
    t.setdefault("background", "#282c34")
    t.setdefault("foreground", "#ffffff")
    return t


def lum(c):
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda x: x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


names = sorted(os.listdir(THEMES_DIR), key=lambda s: s.lower())
THEMES = {n: load_theme(os.path.join(THEMES_DIR, n)) for n in names}
T = THEMES
e = html.escape

# ---------------------------------------------------------------- SVG helpers


def tile(x, y, w, h, th, title, focused=True, lines=None, deco=True, bw=3, theme_label=None):
    """A terminal tile with the BooTTY decoration (border + title bar)."""
    t = T[th]
    bg, fg, p = t["background"], t["foreground"], t["pal"]
    out = []
    op = "1" if focused else "0.45"
    if deco:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg}"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="20" fill="{p[4]}" opacity="{op}"/>')
        out.append(f'<text x="{x + 8}" y="{y + 14}" font-size="10" fill="{bg}" font-weight="600">{e(title)}</text>')
        out.append(f'<text x="{x + w - 8}" y="{y + 14}" font-size="9" fill="{bg}" text-anchor="end">{e(th if theme_label is None else theme_label)}</text>')
        out.append(f'<rect x="{x + bw / 2}" y="{y + bw / 2}" width="{w - bw}" height="{h - bw}" fill="none" stroke="{p[4]}" stroke-width="{bw}" opacity="{op}"/>')
        ty = y + 36
    else:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg}"/>')
        ty = y + 16
    lines = lines if lines is not None else [[("~ $ ", p[2]), ("ls", fg)], [("docs  src  build.zig", p[4])], [("~ $ ", p[2]), ("█", fg)]]
    for i, ln in enumerate(lines):
        if ty + i * 13 > y + h - 6:
            break
        xs = x + 9
        parts = "".join(f'<tspan fill="{c}">{e(s)}</tspan>' for s, c in ln)
        out.append(f'<text x="{xs}" y="{ty + i * 13}" font-family="monospace" font-size="10">{parts}</text>')
    return "\n".join(out)


def svg(w, h, body, cls="fig", label=""):
    return (f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{e(label)}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{body}</svg>')


def window(x, y, w, h, tabs=None, active=0, title="BooTTY", mac=False):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#f4f4f6" stroke="#9aa0aa"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="10" fill="#e3e4e8"/>',
           f'<rect x="{x}" y="{y + 20}" width="{w}" height="10" fill="#e3e4e8"/>']
    if mac:
        for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
            out.append(f'<circle cx="{x + 16 + i * 16}" cy="{y + 15}" r="5" fill="{c}"/>')
    else:
        for i in range(3):
            out.append(f'<circle cx="{x + w - 18 - i * 18}" cy="{y + 15}" r="5" fill="#b9bcc4"/>')
    out.append(f'<text x="{x + w / 2}" y="{y + 19}" font-size="11" text-anchor="middle" fill="#333">{e(title)}</text>')
    if tabs:
        tw = (w - 20) / len(tabs)
        for i, t in enumerate(tabs):
            fill = "#ffffff" if i == active else "#d6d8de"
            out.append(f'<rect x="{x + 10 + i * tw}" y="{y + 34}" width="{tw - 4}" height="22" rx="5" fill="{fill}" stroke="#c4c7ce"/>')
            out.append(f'<text x="{x + 10 + i * tw + tw / 2 - 2}" y="{y + 49}" font-size="10" text-anchor="middle" fill="#333">{e(t)}</text>')
    return "\n".join(out)


def arrow_defs():
    return ('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#4b5563"/></marker></defs>')


def callout(x1, y1, x2, y2, text, anchor="start", n=None):
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#4b5563" stroke-width="1.2" marker-end="url(#ah)"/>'
    if n is not None:
        s += f'<circle cx="{x1}" cy="{y1}" r="9" fill="#7c3aed"/><text x="{x1}" y="{y1 + 4}" font-size="10" fill="#fff" text-anchor="middle" font-weight="700">{n}</text>'
    if text:
        dx = 14 if anchor == "start" else -14
        s += f'<text x="{x1 + dx}" y="{y1 + 4}" font-size="11" fill="#1f2937" text-anchor="{anchor}">{e(text)}</text>'
    return s


def box(x, y, w, h, text, fill="#ede9fe", stroke="#7c3aed", sub=None, fs=12):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    cy = y + h / 2 + (fs / 3 if not sub else -2)
    s += f'<text x="{x + w / 2}" y="{cy}" font-size="{fs}" text-anchor="middle" font-weight="600" fill="#1f2937">{e(text)}</text>'
    if sub:
        s += f'<text x="{x + w / 2}" y="{cy + 15}" font-size="10" text-anchor="middle" fill="#4b5563">{e(sub)}</text>'
    return s


def arrow(x1, y1, x2, y2, label=None, lx=None, ly=None):
    s = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#4b5563" stroke-width="1.5" marker-end="url(#ah)"/>'
    if label:
        s += f'<text x="{lx if lx is not None else (x1 + x2) / 2}" y="{ly if ly is not None else (y1 + y2) / 2 - 5}" font-size="10" text-anchor="middle" fill="#374151">{e(label)}</text>'
    return s


RAINBOW = ["#e40303", "#ff8c00", "#ffed00", "#008026", "#004dff", "#750787"]


def rainbow_bar(w=800, h=6):
    sw = w / 6
    return "".join(f'<rect x="{i * sw}" y="0" width="{sw + .5}" height="{h}" fill="{c}"/>' for i, c in enumerate(RAINBOW))


# ---------------------------------------------------------------- diagrams

icon_b64 = base64.b64encode(open(ICON, "rb").read()).decode()

D = {}

# Overview: Ghostty core + BooTTY layer
D["overview"] = svg(760, 250, arrow_defs() + f"""
<rect x="20" y="150" width="720" height="80" rx="12" fill="#e5e7eb" stroke="#9ca3af"/>
<text x="380" y="178" font-size="14" text-anchor="middle" font-weight="700" fill="#111827">Ghostty core (upstream)</text>
<text x="380" y="198" font-size="11" text-anchor="middle" fill="#374151">Terminal emulation · GPU renderer · fonts · keybinds · splits and tabs · shell integration · 900+ themes</text>
<text x="380" y="215" font-size="11" text-anchor="middle" fill="#374151">TERM=xterm-ghostty · TERM_PROGRAM=ghostty (programs keep their Ghostty support)</text>
<rect x="20" y="20" width="720" height="110" rx="12" fill="#f5f3ff" stroke="#7c3aed" stroke-width="1.5"/>
<text x="380" y="44" font-size="14" text-anchor="middle" font-weight="700" fill="#4c1d95">BooTTY layer</text>
{box(40, 58, 160, 56, "Tile themes", sub="one theme per split", fill="#fff")}
{box(215, 58, 160, 56, "Theme picker", sub="search + live preview", fill="#fff")}
{box(390, 58, 160, 56, "Tile decoration", sub="border + title bar", fill="#fff")}
{box(565, 58, 155, 56, "Own name + folders", sub="runs beside Ghostty", fill="#fff")}
""", label="BooTTY is a layer on top of the Ghostty core")

# Hierarchy: window > tab > tiles
hier = window(20, 20, 460, 290, tabs=["Tab 1", "Tab 2", "Tab 3"], active=0)
hier += tile(30, 66, 220, 236, "Dracula", "editor")
hier += tile(254, 66, 216, 116, "Nord", "server", focused=False)
hier += tile(254, 186, 216, 116, "Gruvbox Dark", "logs", focused=False)
hier += callout(560, 40, 480, 40, "Window", n=1)
hier += callout(560, 90, 420, 50, "Tab (in the tab bar)", n=2)
hier += callout(560, 150, 470, 150, "Tile = one split = one terminal", n=3)
hier += callout(560, 210, 470, 250, "Each tile can have its own theme", n=4)
D["hierarchy"] = svg(800, 330, arrow_defs() + hier, label="A window holds tabs. A tab holds tiles.")

# Splits: before / split right / split down
sp = ""
sp += tile(10, 20, 170, 140, "Catppuccin Mocha", "shell", deco=False)
sp += '<text x="95" y="182" font-size="12" text-anchor="middle" font-weight="600">One tile</text>'
sp += arrow(188, 80, 300, 45, "new_split:right", 238, 50)
sp += arrow(188, 100, 300, 160, "new_split:down", 238, 150)
sp += tile(310, 0, 100, 100, "Catppuccin Mocha", "shell", focused=False, lines=[], theme_label="")
sp += tile(412, 0, 100, 100, "Catppuccin Mocha", "new", theme_label="", lines=[[("~ $ ", T["Catppuccin Mocha"]["pal"][2]), ("█", T["Catppuccin Mocha"]["foreground"])]])
sp += '<text x="411" y="114" font-size="11" text-anchor="middle">Split right: new tile on the right</text>'
sp += tile(310, 124, 202, 56, "Catppuccin Mocha", "shell", focused=False, lines=[])
sp += tile(310, 182, 202, 56, "Catppuccin Mocha", "new", lines=[])
sp += '<text x="411" y="252" font-size="11" text-anchor="middle">Split down: new tile below</text>'
sp += '<text x="580" y="40" font-size="12" font-weight="700">Keys</text>'
for i, (k, a) in enumerate([("Linux", ""), ("Ctrl+Shift+O", "split right"), ("Ctrl+Shift+E", "split down"),
                            ("macOS", ""), ("⌘D", "split right"), ("⇧⌘D", "split down")]):
    yy = 62 + i * 20
    fw = "700" if not a else "400"
    sp += f'<text x="580" y="{yy}" font-size="11" font-weight="{fw}" fill="#4c1d95">{e(k)}</text><text x="680" y="{yy}" font-size="11">{e(a)}</text>'
D["splits"] = svg(780, 262, arrow_defs() + sp, label="Split right and split down")

# Focus navigation
nav = ""
nav += tile(20, 20, 170, 100, "Nord", "A", focused=False, lines=[])
nav += tile(194, 20, 170, 100, "Nord", "B", lines=[])
nav += tile(20, 124, 170, 100, "Nord", "C", focused=False, lines=[])
nav += tile(194, 124, 170, 100, "Nord", "D", focused=False, lines=[])
nav += '<line x1="270" y1="95" x2="125" y2="95" stroke="#fbbf24" stroke-width="3" marker-end="url(#ah)"/>'
nav += '<line x1="290" y1="105" x2="290" y2="165" stroke="#fbbf24" stroke-width="3" marker-end="url(#ah)"/>'
nav += '<text x="220" y="88" font-size="10" fill="#fbbf24" text-anchor="middle">left</text>'
nav += '<text x="298" y="142" font-size="10" fill="#fbbf24">down</text>'
rows = [("Action", "Linux", "macOS"), ("Focus left/right/up/down", "Ctrl+Alt+Arrow", "⌥⌘ Arrow"),
        ("Focus previous/next", "Super+Ctrl+[ / ]", "⌘[ / ⌘]"),
        ("Resize by 10", "Super+Ctrl+Shift+Arrow", "⌃⌘ Arrow"),
        ("Make all equal", "(no default)", "⌃⌘="),
        ("Zoom one tile", "Ctrl+Shift+Enter", "⇧⌘ Enter")]
for i, r in enumerate(rows):
    yy = 40 + i * 30
    fw = "700" if i == 0 else "400"
    nav += f'<text x="390" y="{yy}" font-size="11" font-weight="{fw}">{e(r[0])}</text>'
    nav += f'<text x="545" y="{yy}" font-size="11" font-weight="{fw}" fill="#4c1d95">{e(r[1])}</text>'
    nav += f'<text x="690" y="{yy}" font-size="11" font-weight="{fw}" fill="#4c1d95">{e(r[2])}</text>'
D["nav"] = svg(780, 244, arrow_defs() + nav, label="Move the focus between tiles")

# Tile decoration anatomy
an = ""
an += tile(40, 30, 300, 200, "Dracula", "claude — ~/Projects", bw=3)
an += tile(344, 30, 300, 200, "Gruvbox Dark", "htop", focused=False, bw=3,
           lines=[[("CPU ", T["Gruvbox Dark"]["pal"][3]), ("[|||||||     38%]", T["Gruvbox Dark"]["pal"][2])],
                  [("Mem ", T["Gruvbox Dark"]["pal"][3]), ("[||||||||||  61%]", T["Gruvbox Dark"]["pal"][4])]])
an += callout(120, 280, 120, 42, "Title bar: tile title", n=1)
an += callout(300, 280, 300, 42, "Theme name", n=2)
an += callout(470, 280, 345, 180, "Border (width: tile-border-width)", n=3)
an += callout(40, 12, 60, 28, "Focused tile: bright border", n=4)
an += callout(430, 12, 480, 28, "Unfocused tile: dim border", n=5)
D["anatomy"] = svg(700, 300, arrow_defs() + an, label="The parts of the tile decoration")

# Picker popover mockup
pk = ""
pk += tile(20, 20, 420, 260, "Tokyo Night" if "Tokyo Night" in T else "Nord", "shell", theme_label="Tokyo Night (preview)")
pk += '<rect x="150" y="60" width="240" height="200" rx="10" fill="#ffffff" stroke="#9ca3af" filter="drop-shadow(0 4px 8px rgba(0,0,0,.35))"/>'
pk += '<rect x="162" y="72" width="216" height="26" rx="6" fill="#f3f4f6" stroke="#d1d5db"/>'
pk += '<text x="172" y="89" font-size="11" fill="#6b7280">🔍 tok</text>'
for i, n in enumerate(["Tokyo Night", "Tokyo Night Day", "Tokyo Night Moon", "Tokyo Night Night", "Tokyo Night Storm"]):
    yy = 108 + i * 28
    if i == 0:
        pk += f'<rect x="162" y="{yy}" width="216" height="24" rx="5" fill="#ede9fe"/>'
    pk += f'<text x="172" y="{yy + 16}" font-size="11" fill="#111827">{e(n)}</text>'
pk += callout(560, 85, 380, 85, "1. Type to filter", n=1)
pk += callout(560, 130, 380, 120, "2. Arrow keys: live preview", n=2)
pk += callout(560, 180, 440, 180, "3. Enter: keep the theme", n=3)
pk += callout(560, 225, 440, 225, "4. Escape: go back", n=4)
D["picker"] = svg(780, 300, arrow_defs() + pk, label="The tile theme picker")

# tile-theme-new modes
cyc = ["Dracula", "Nord", "Gruvbox Dark", "Catppuccin Mocha"]
md = ""
modes = [("none", ["Cobalt2" if "Cobalt2" in T else "Nord"] * 4, "Every new tile uses the colors from the config"),
         ("cycle", cyc, "Each new tile gets the next theme in tile-theme-cycle"),
         ("random", ["Nord", "Catppuccin Mocha", "Nord", "Dracula"], "Each new tile gets a random theme from the list"),
         ("inherit", ["Gruvbox Dark"] * 4, "A new split gets the theme of the split it comes from")]
for r, (m, ths, desc) in enumerate(modes):
    y = 10 + r * 66
    md += f'<text x="10" y="{y + 30}" font-size="13" font-weight="700" font-family="monospace" fill="#4c1d95">{m}</text>'
    for i, th in enumerate(ths):
        md += tile(100 + i * 66, y, 62, 50, th, str(i + 1), lines=[], bw=2, theme_label="")
    md += f'<text x="372" y="{y + 30}" font-size="11" fill="#1f2937">{e(desc)}</text>'
D["modes"] = svg(780, 274, md, label="The four values of tile-theme-new")

# Config load order
cf = arrow_defs()
cf += box(10, 40, 130, 56, "Built-in defaults")
cf += arrow(140, 68, 170, 68)
cf += box(170, 40, 170, 56, "Config file", sub="~/.config/bootty/config.ghostty")
cf += arrow(340, 68, 370, 68)
cf += box(370, 40, 130, 56, "config-file = …", sub="extra files (optional)")
cf += arrow(500, 68, 530, 68)
cf += box(530, 40, 130, 56, "CLI flags", sub="--font-size=14")
cf += arrow(660, 68, 690, 68)
cf += box(690, 40, 80, 56, "BooTTY", fill="#fef3c7", stroke="#d97706")
cf += '<text x="390" y="125" font-size="11" text-anchor="middle" fill="#374151">Later sources override earlier sources. The last value of a key wins.</text>'
cf += '<path d="M255 100 C 255 150, 730 150, 730 100" fill="none" stroke="#7c3aed" stroke-dasharray="4 3" stroke-width="1.5" marker-end="url(#ah)"/>'
cf += '<text x="490" y="160" font-size="11" text-anchor="middle" fill="#4c1d95">Reload: Ctrl+Shift+,  (macOS ⇧⌘,)</text>'
D["config"] = svg(780, 175, cf, label="The order in which BooTTY reads its configuration")

# Light / dark theme
ld = arrow_defs()
lt = "Everforest Light Soft" if "Everforest Light Soft" in T else "Builtin Light"
dk = "Cobalt Foundry" if "Cobalt Foundry" in T else "Dracula"
ld += box(10, 70, 160, 60, "System appearance", sub="light or dark")
ld += arrow(170, 90, 260, 40, "light", 205, 55)
ld += arrow(170, 110, 260, 160, "dark", 205, 150)
ld += tile(265, 5, 210, 80, lt, "light", lines=None, theme_label=lt)
ld += tile(265, 115, 210, 80, dk, "dark", lines=None, theme_label=dk)
ld += f'<text x="500" y="95" font-size="11" font-family="monospace" fill="#111827">theme = light:{e(lt)},</text>'
ld += f'<text x="500" y="111" font-size="11" font-family="monospace" fill="#111827">        dark:{e(dk)}</text>'
D["lightdark"] = svg(780, 200, ld, label="BooTTY follows the light or dark mode of the system")

# Palette anatomy (legend for the appendix)
pn = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
dp = T["Dracula"]
pa = f'<rect x="10" y="10" width="760" height="70" rx="8" fill="{dp["background"]}"/>'
pa += f'<text x="26" y="36" font-size="12" font-family="monospace" fill="{dp["foreground"]}">foreground text on background</text>'
pa += f'<rect x="300" y="24" width="8" height="16" fill="{dp.get("cursor-color", dp["foreground"])}"/>'
pa += f'<rect x="330" y="22" width="150" height="20" fill="{dp.get("selection-background", "#44475a")}"/>'
pa += f'<text x="336" y="36" font-size="12" font-family="monospace" fill="{dp.get("selection-foreground", "#fff")}">selected text</text>'
pa += f'<text x="26" y="64" font-size="10" fill="{dp["foreground"]}" opacity=".8">background · foreground · cursor-color · selection-background / selection-foreground</text>'
for row in range(2):
    for i in range(8):
        idx = row * 8 + i
        x = 10 + i * 95
        y = 95 + row * 62
        pa += f'<rect x="{x}" y="{y}" width="90" height="34" rx="5" fill="{dp["pal"][idx]}" stroke="#0002"/>'
        pa += f'<text x="{x + 45}" y="{y + 47}" font-size="10" text-anchor="middle" fill="#111827">{idx} · {"bright " if row else ""}{pn[i]}</text>'
D["palette"] = svg(780, 225, pa, label="The colors of a theme (Dracula as example)")

# Opacity + blur layers
ob = arrow_defs()
ob += '<defs><linearGradient id="wall" x1="0" x2="1"><stop offset="0" stop-color="#0ea5e9"/><stop offset=".5" stop-color="#a855f7"/><stop offset="1" stop-color="#f97316"/></linearGradient>'
ob += '<filter id="bl"><feGaussianBlur stdDeviation="6"/></filter></defs>'
for i, (lbl, op, blur) in enumerate([("background-opacity = 1", 1, False), ("= 0.85", .85, False), ("= 0.85 + background-blur", .85, True)]):
    x = 20 + i * 255
    ob += f'<g><rect x="{x}" y="20" width="235" height="130" rx="6" fill="url(#wall)"/>'
    ob += f'<circle cx="{x + 60}" cy="60" r="22" fill="#fde047"/><rect x="{x + 120}" y="75" width="80" height="40" fill="#22c55e"/></g>'
    if blur:
        ob += f'<g filter="url(#bl)"><rect x="{x}" y="20" width="235" height="130" fill="url(#wall)"/><circle cx="{x + 60}" cy="60" r="22" fill="#fde047"/><rect x="{x + 120}" y="75" width="80" height="40" fill="#22c55e"/></g>'
    ob += f'<rect x="{x + 15}" y="35" width="205" height="100" rx="4" fill="#1e1e2e" opacity="{op}"/>'
    ob += f'<text x="{x + 25}" y="58" font-size="11" font-family="monospace" fill="#cdd6f4">~ $ echo hi</text><text x="{x + 25}" y="72" font-size="11" font-family="monospace" fill="#cdd6f4">hi</text>'
    ob += f'<text x="{x + 117}" y="172" font-size="11" text-anchor="middle" font-family="monospace">{e(lbl)}</text>'
D["opacity"] = svg(785, 185, ob, label="Background opacity and blur")

# Shell integration prompt marks
si = arrow_defs()
cm = T["Catppuccin Mocha"]
si += f'<rect x="20" y="10" width="420" height="200" rx="6" fill="{cm["background"]}"/>'
lines = [("~ $ ", "make"), (None, "zig build ... ok"), ("~ $ ", "git status"), (None, "nothing to commit"), ("~ $ ", "ls"), (None, "docs  src  build.zig"), ("~ $ ", "█")]
for i, (pr, tx) in enumerate(lines):
    yy = 34 + i * 25
    if pr:
        si += f'<rect x="20" y="{yy - 14}" width="4" height="19" fill="{cm["pal"][13]}"/>'
        si += f'<text x="34" y="{yy}" font-size="12" font-family="monospace"><tspan fill="{cm["pal"][2]}">{pr}</tspan><tspan fill="{cm["foreground"]}">{e(tx)}</tspan></text>'
    else:
        si += f'<text x="34" y="{yy}" font-size="12" font-family="monospace" fill="{cm["pal"][7]}">{e(tx)}</text>'
si += '<path d="M455 184 C 490 160, 490 110, 455 84" fill="none" stroke="#7c3aed" stroke-width="2" marker-end="url(#ah)"/>'
si += '<text x="495" y="120" font-size="11">jump_to_prompt:-1</text><text x="495" y="136" font-size="11" fill="#4c1d95">Ctrl+Shift+↑  ·  ⌘↑</text>'
si += '<text x="495" y="40" font-size="11">Prompt marks (purple) come</text><text x="495" y="55" font-size="11">from shell integration.</text>'
si += '<text x="495" y="175" font-size="11">Other features: new tabs open in</text><text x="495" y="190" font-size="11">the same folder, cursor shape,</text><text x="495" y="205" font-size="11">and "notify on command finish".</text>'
D["shell"] = svg(780, 220, si, label="Shell integration marks each prompt")

# macOS: open an unsigned app
mo = arrow_defs()
steps = [("1", "Open the .dmg", "Drag BooTTY to Applications"), ("2", "Open BooTTY", "macOS blocks it: not signed"),
         ("3", "System Settings", "Privacy & Security"), ("4", "Click Open Anyway", "Confirm with your password"),
         ("5", "Done", "Next starts are normal")]
for i, (n, a, b) in enumerate(steps):
    x = 10 + i * 155
    col = "#fee2e2" if n == "2" else ("#dcfce7" if n == "5" else "#ede9fe")
    st = "#dc2626" if n == "2" else ("#16a34a" if n == "5" else "#7c3aed")
    mo += box(x, 20, 140, 64, f"{n}. {a}", sub=b, fill=col, stroke=st, fs=11)
    if i < 4:
        mo += arrow(x + 140, 52, x + 155, 52)
D["macopen"] = svg(785, 100, mo, label="How to open an app that is not signed on macOS")

# Build flow
bf = arrow_defs()
bf += box(10, 20, 170, 60, "git clone", sub="the BooTTY source")
bf += arrow(180, 50, 215, 50)
bf += box(215, 20, 190, 60, "zig build", sub="-Doptimize=ReleaseFast")
bf += arrow(405, 50, 440, 50)
bf += box(440, 20, 160, 60, "-p ~/.local", sub="install prefix")
bf += arrow(600, 50, 635, 50)
bf += box(635, 20, 140, 60, "BooTTY", sub="~/.local/bin/bootty", fill="#fef3c7", stroke="#d97706")
D["build"] = svg(785, 100, bf, label="Build and install from source")

# Command palette mock
cp = ""
cp += tile(20, 10, 460, 220, "Nord", "shell", deco=False, lines=[])
cp += '<rect x="80" y="30" width="340" height="180" rx="10" fill="#fff" stroke="#9ca3af"/>'
cp += '<rect x="92" y="42" width="316" height="26" rx="6" fill="#f3f4f6" stroke="#d1d5db"/><text x="102" y="59" font-size="11" fill="#6b7280">tile</text>'
for i, (t1, t2) in enumerate([("Tile: Choose Theme…", "Choose a theme with a live preview"), ("Tile: Next Theme", "Next theme in the list"),
                              ("Tile: Previous Theme", "Previous theme in the list"), ("Tile: Random Theme", "Random theme from the list"),
                              ("Tile: Reset Theme", "Use the configured colors")]):
    yy = 78 + i * 26
    if i == 0:
        cp += f'<rect x="92" y="{yy}" width="316" height="24" rx="5" fill="#ede9fe"/>'
    cp += f'<text x="100" y="{yy + 16}" font-size="11" font-weight="600">{e(t1)}</text><text x="400" y="{yy + 16}" font-size="9" fill="#6b7280" text-anchor="end">{e(t2)}</text>'
cp += '<text x="500" y="60" font-size="12" font-weight="700">Open the palette</text>'
cp += '<text x="500" y="80" font-size="11" fill="#4c1d95">Linux: Ctrl+Shift+P</text><text x="500" y="96" font-size="11" fill="#4c1d95">macOS: ⇧⌘P</text>'
cp += '<text x="500" y="130" font-size="11">Type part of a name.</text><text x="500" y="146" font-size="11">Use the arrow keys.</text><text x="500" y="162" font-size="11">Press Enter to run it.</text>'
D["palette_cmd"] = svg(780, 240, cp, label="The command palette")

# Cover art
cv = f'<rect width="800" height="500" fill="#14111f"/>' + rainbow_bar(800, 10)
cvt = [("Dracula", 60, 150), ("Nord", 300, 150), ("Gruvbox Dark", 540, 150)]
for th, x, y in cvt:
    cv += tile(x, y, 200, 120, th, th.split()[0].lower(), focused=(th == "Nord"))
D["cover"] = cv

# ---------------------------------------------------------------- key tables


def k(s):
    """Format a key combo. '+' separates keys; a literal plus key is written 'PLUS'."""
    out = []
    for alt in s.split(" / "):
        out.append("".join(f"<kbd>{e(p)}</kbd>" for p in alt.split("+")))
    return "<span class='combo'>" + " / ".join(out) + "</span>"


def km(s):
    """macOS combo, written as symbols separated by spaces."""
    return "<span class='combo'>" + "".join(" / " if p == "/" else f"<kbd>{e(p)}</kbd>" for p in s.split(" ")) + "</span>"


LINUX = {
    "Windows and tabs": [
        ("New window", "Ctrl+Shift+N"), ("New tab", "Ctrl+Shift+T"), ("Close tab", "Ctrl+Shift+W"),
        ("Close window", "Alt+F4"), ("Next tab", "Ctrl+Tab"), ("Previous tab", "Ctrl+Shift+Tab"),
        ("Go to tab 1–8", "Alt+1…8"), ("Go to last tab", "Alt+9"), ("Move tab left / right", "Ctrl+Shift+PgUp / PgDn"),
        ("Fullscreen", "Ctrl+Enter"), ("Quit", "Ctrl+Shift+Q")],
    "Splits (tiles)": [
        ("Split right", "Ctrl+Shift+O"), ("Split down", "Ctrl+Shift+E"),
        ("Focus by direction", "Ctrl+Alt+Arrow"), ("Focus previous / next", "Super+Ctrl+[ / ]"),
        ("Resize split", "Super+Ctrl+Shift+Arrow"), ("Zoom / unzoom tile", "Ctrl+Shift+Enter")],
    "Copy and paste": [
        ("Copy", "Ctrl+Shift+C"), ("Paste", "Ctrl+Shift+V"), ("Copy (alt.)", "Ctrl+Insert"),
        ("Paste selection", "Shift+Insert"), ("Select all", "Ctrl+Shift+A"), ("Extend selection", "Shift+Arrow")],
    "Scroll and search": [
        ("Page up / down", "Shift+PgUp / PgDn"), ("Top / bottom", "Shift+Home / End"),
        ("Previous / next prompt", "Ctrl+Shift+↑ / ↓"), ("Search", "Ctrl+Shift+F"), ("Close search", "Esc")],
    "Font size": [("Bigger", "Ctrl+="), ("Smaller", "Ctrl+-"), ("Reset", "Ctrl+0")],
    "Config and tools": [
        ("Open config", "Ctrl+,"), ("Reload config", "Ctrl+Shift+,"), ("Command palette", "Ctrl+Shift+P"),
        ("Inspector", "Ctrl+Shift+I"), ("Screen to file, paste path", "Ctrl+Shift+J")],
}
MAC = {
    "Windows and tabs": [
        ("New window", "⌘ N"), ("New tab", "⌘ T"), ("Close tile", "⌘ W"), ("Close tab", "⌥ ⌘ W"),
        ("Close window", "⇧ ⌘ W"), ("Close all windows", "⌥ ⇧ ⌘ W"), ("Next / previous tab", "⇧ ⌘ ] / ["),
        ("Go to tab 1–8", "⌘ 1…8"), ("Go to last tab", "⌘ 9"), ("Fullscreen", "⌃ ⌘ F"), ("Quit", "⌘ Q")],
    "Splits (tiles)": [
        ("Split right", "⌘ D"), ("Split down", "⇧ ⌘ D"), ("Focus by direction", "⌥ ⌘ Arrow"),
        ("Focus previous / next", "⌘ [ / ]"), ("Resize split", "⌃ ⌘ Arrow"), ("Make splits equal", "⌃ ⌘ ="),
        ("Zoom / unzoom tile", "⇧ ⌘ ↩")],
    "Copy, paste and edit": [
        ("Copy", "⌘ C"), ("Paste", "⌘ V"), ("Paste selection", "⇧ ⌘ V"), ("Select all", "⌘ A"),
        ("Clear screen", "⌘ K"), ("Undo / redo", "⌘ Z / ⇧ ⌘ Z"),
        ("Line start / end", "⌘ ← / →"), ("Word left / right", "⌥ ← / →"), ("Delete line", "⌘ ⌫")],
    "Scroll and search": [
        ("Page up / down", "⌘ PgUp / PgDn"), ("Top / bottom", "⌘ Home / End"), ("Previous / next prompt", "⌘ ↑ / ↓"),
        ("Search", "⌘ F"), ("Search selection", "⌘ E"), ("Next / previous match", "⌘ G / ⇧ ⌘ G"), ("Close search", "Esc")],
    "Font size": [("Bigger", "⌘ ="), ("Smaller", "⌘ -"), ("Reset", "⌘ 0")],
    "Config and tools": [
        ("Open config", "⌘ ,"), ("Reload config", "⇧ ⌘ ,"), ("Command palette", "⇧ ⌘ P"), ("Inspector", "⌥ ⌘ I")],
}


def key_group(title, rows, mac=False):
    f = km if mac else k
    body = "".join(f"<tr><td>{e(a)}</td><td>{f(s)}</td></tr>" for a, s in rows)
    return f'<div class="kgroup"><h4>{e(title)}</h4><table class="keys">{body}</table></div>'


def cheat(mac):
    groups = MAC if mac else LINUX
    return "".join(key_group(t, r, mac) for t, r in groups.items())


# ---------------------------------------------------------------- theme appendix


def theme_card(name, t):
    bg, fg, p = t["background"], t["foreground"], t["pal"]
    kind = "light" if lum(bg) > 0.35 else "dark"
    chips = "".join(f'<i style="background:{c}"></i>' for c in p)
    sel = t.get("selection-background", p[8])
    cur = t.get("cursor-color", fg)
    return (f'<div class="tc {kind}"><div class="tcv" style="background:{bg};color:{fg}">'
            f'<span style="color:{p[2]}">~$</span> ls <span style="color:{p[4]}">src</span> '
            f'<span style="color:{p[1]}">err</span> <span style="background:{sel};color:{t.get("selection-foreground", fg)}">sel</span>'
            f'<b style="background:{cur}"></b></div>'
            f'<div class="tcp">{chips}</div><div class="tcn">{e(name)}<span>{kind} · {bg}</span></div></div>')


letters = {}
for n in names:
    c = n[0].upper()
    c = c if c.isalpha() else "#"
    letters.setdefault(c, []).append(n)

appendix = ""
for c, ns in letters.items():
    appendix += f'<h3 class="letter" id="themes-{"num" if c == "#" else c}">{c}</h3><div class="tgrid">'
    appendix += "".join(theme_card(n, T[n]) for n in ns)
    appendix += "</div>"
letter_nav = " ".join(f'<a href="#themes-{"num" if c == "#" else c}">{c}</a>' for c in letters)
n_light = sum(1 for n in names if lum(T[n]["background"]) > 0.35)
n_dark = len(names) - n_light

# ---------------------------------------------------------------- document

CSS = r"""
:root{--ink:#1f2937;--mut:#6b7280;--acc:#7c3aed;--acc2:#4c1d95;--bg:#fff;--soft:#f5f3ff;--line:#e5e7eb}
*{box-sizing:border-box}
html{font-family:Inter,"Noto Sans",system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:#eceaf2;line-height:1.5;font-size:15px}
body{margin:0}
.page{max-width:900px;margin:24px auto;background:var(--bg);padding:48px 56px;border-radius:10px;box-shadow:0 2px 14px #0002}
h1,h2,h3,h4{line-height:1.2;color:#111827}
h1{font-size:2.1rem;margin:.2em 0 .4em}
h2{font-size:1.55rem;margin:1.8em 0 .5em;padding-bottom:.25em;border-bottom:3px solid var(--acc)}
h2 .num{color:var(--acc);margin-right:.35em}
h3{font-size:1.15rem;margin:1.4em 0 .4em;color:var(--acc2)}
h4{margin:.2em 0 .4em;font-size:.95rem;color:var(--acc2);text-transform:uppercase;letter-spacing:.04em}
p,li{max-width:72ch}
code,pre,kbd{font-family:"JetBrains Mono","Noto Sans Mono",ui-monospace,Menlo,monospace}
code{background:#f3f4f6;padding:.05em .35em;border-radius:4px;font-size:.9em}
pre{background:#1e1e2e;color:#cdd6f4;padding:14px 16px;border-radius:8px;overflow-x:auto;font-size:.85rem;line-height:1.45}
pre .c{color:#7f849c}pre .k{color:#cba6f7}pre .s{color:#a6e3a1}
kbd{display:inline-block;min-width:1.5em;padding:.05em .4em;border:1px solid #c4c4d0;border-bottom-width:2px;border-radius:5px;background:#fafafa;font-size:.78rem;text-align:center;margin:0 1px;white-space:nowrap}
.combo{white-space:nowrap}
table{border-collapse:collapse;width:100%;margin:.6em 0 1em;font-size:.9rem}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--soft);color:var(--acc2)}
svg.fig{width:100%;height:auto;display:block;margin:14px 0 6px}
.figwrap{break-inside:avoid}
.cap{font-size:.82rem;color:var(--mut);margin:0 0 1.2em;text-align:center}
.note,.warn,.tip{border-left:4px solid;padding:8px 14px;border-radius:0 8px 8px 0;margin:1em 0;font-size:.92rem}
.note{border-color:#2563eb;background:#eff6ff}.warn{border-color:#d97706;background:#fffbeb}.tip{border-color:#16a34a;background:#f0fdf4}
.note b:first-child,.warn b:first-child,.tip b:first-child{text-transform:uppercase;font-size:.78rem;letter-spacing:.05em;margin-right:.4em}
ol.steps{padding-left:1.4em}ol.steps li{margin:.3em 0}
.rb{height:8px;background:linear-gradient(90deg,#e40303 0 16.66%,#ff8c00 0 33.33%,#ffed00 0 50%,#008026 0 66.66%,#004dff 0 83.33%,#750787 0);border-radius:4px}
/* cover */
.cover{padding:0;overflow:hidden;background:#14111f;color:#fff}
.cover .in{padding:56px 56px 40px;text-align:center}
.cover img{width:150px;height:150px}
.cover h1{color:#fff;font-size:3rem;margin:.2em 0 0}
.cover .sub{color:#c4b5fd;font-size:1.25rem;margin:.2em 0 1.4em}
.cover .meta{color:#a1a1aa;font-size:.9rem}
.cover svg{display:block;width:100%}
/* toc */
.toc ol{columns:2;column-gap:40px;padding-left:1.2em}.toc li{margin:.15em 0;break-inside:avoid}
.toc a{color:var(--ink);text-decoration:none}.toc a:hover{color:var(--acc)}
/* cheat sheets */
.cheat{padding:30px 36px}
.cheat .head{display:flex;align-items:center;gap:16px;margin-bottom:10px}
.cheat .head img{width:56px;height:56px}
.cheat .head h2{border:0;margin:0;padding:0;font-size:1.6rem}
.cheat .head .os{margin-left:auto;background:var(--acc);color:#fff;padding:4px 14px;border-radius:999px;font-weight:700;font-size:.9rem}
.kgrid{columns:3;column-gap:22px}
.kgroup{break-inside:avoid;margin-bottom:14px}
table.keys{margin:0;font-size:.8rem}
table.keys td{padding:3px 4px}
table.keys td:last-child{text-align:right}
.cheat .tilebox{border:2px solid var(--acc);border-radius:10px;padding:10px 14px;background:var(--soft);margin-top:6px;font-size:.82rem}
.cheat .tilebox pre{font-size:.72rem;margin:.4em 0;padding:8px 10px}
.cheat .foot{font-size:.75rem;color:var(--mut);margin-top:8px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
/* theme appendix */
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:.85rem}
.letters{font-size:.95rem;word-spacing:.3em;margin:.6em 0 1em}
.letters a{color:var(--acc);text-decoration:none;font-weight:700}
h3.letter{font-size:1.3rem;border-bottom:1px solid var(--line);margin:1em 0 .5em;padding-bottom:.2em;break-after:avoid}
.tgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.tc{border:1px solid #d1d5db;border-radius:6px;overflow:hidden;break-inside:avoid;background:#fff}
.tcv{font-family:"JetBrains Mono","Noto Sans Mono",monospace;font-size:10.5px;padding:7px 7px 6px;white-space:nowrap;overflow:hidden}
.tcv b{display:inline-block;width:6px;height:11px;vertical-align:-2px;margin-left:3px}
.tcp{display:grid;grid-template-columns:repeat(8,1fr);height:22px}
.tcp i{display:block;height:11px}
.tcn{font-size:10.5px;font-weight:600;padding:3px 6px 4px;line-height:1.25;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.tcn span{display:block;font-weight:400;color:var(--mut);font-size:9px;font-family:monospace}
.filter{position:sticky;top:0;background:#fff;padding:8px 0;z-index:2;display:flex;gap:10px;align-items:center}
.filter input{flex:1;padding:8px 10px;border:1px solid #c4c4d0;border-radius:6px;font-size:.95rem}
.filter select{padding:8px;border:1px solid #c4c4d0;border-radius:6px}
.hidden{display:none!important}
.part{text-align:center;padding:90px 56px}
.part .pn{font-size:1rem;letter-spacing:.3em;color:var(--acc);font-weight:700}
.part h1{font-size:2.6rem}
.dl{margin-top:22px}
.dl a{display:inline-block;background:#7c3aed;color:#fff;text-decoration:none;font-weight:700;padding:9px 18px;border-radius:999px}
.dl a:hover{background:#6d28d9}
.dl span{display:block;color:#a1a1aa;font-size:.82rem;margin-top:8px}
@media print{
  .dl{display:none}
  @page{size:Letter;margin:.45in}
  html{background:#fff;font-size:12.5px}
  .page{box-shadow:none;margin:0;max-width:none;padding:0;border-radius:0;break-after:page}
  .cover{-webkit-print-color-adjust:exact;print-color-adjust:exact;padding:0;min-height:10in}
  .cover .in{padding-top:1in}
  *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .filter{display:none}
  h2,h3,h4{break-after:avoid}
  svg.fig,pre,table,.note,.warn,.tip{break-inside:avoid}
  a{color:inherit;text-decoration:none}
  .cheat{padding:0}
  .kgrid{column-gap:16px}
  table.keys{font-size:.84rem}
  .cheat .tilebox{font-size:.9rem}
  .tgrid{grid-template-columns:repeat(4,1fr);gap:6px}
  .part{padding-top:3.2in}
}
"""

JS = r"""
const q=document.getElementById('tq'),m=document.getElementById('tm');
function f(){const s=q.value.toLowerCase(),k=m.value;
 document.querySelectorAll('.tc').forEach(c=>{const n=c.querySelector('.tcn').firstChild.textContent.toLowerCase();
  c.classList.toggle('hidden',!(n.includes(s)&&(k==='all'||c.classList.contains(k))));});
 document.querySelectorAll('h3.letter').forEach(h=>{const g=h.nextElementSibling;
  const any=[...g.children].some(c=>!c.classList.contains('hidden'));h.classList.toggle('hidden',!any);g.classList.toggle('hidden',!any);});}
q.addEventListener('input',f);m.addEventListener('change',f);
"""

ICON_TAG = f'<img src="data:image/png;base64,{icon_b64}" alt="BooTTY icon">'


def fig(name, cap):
    return f'<div class="figwrap">{D[name]}<p class="cap">{cap}</p></div>'


TILE_CFG = """<span class="c"># Themes for cycle_tile_theme and tile-theme-new</span>
<span class="k">tile-theme-cycle</span> = Dracula
<span class="k">tile-theme-cycle</span> = Nord
<span class="k">tile-theme-cycle</span> = Gruvbox Dark
<span class="k">keybind</span> = ctrl+alt+t=prompt_tile_theme
<span class="k">keybind</span> = ctrl+alt+n=cycle_tile_theme:next
<span class="k">keybind</span> = ctrl+alt+r=cycle_tile_theme:random"""

TILE_CFG_MAC = TILE_CFG.replace("ctrl+alt+t", "cmd+alt+t") \
    .replace("ctrl+alt+n", "cmd+alt+n").replace("ctrl+alt+r", "cmd+alt+r")

doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BooTTY User's Guide</title>
<style>{CSS}</style></head><body>

<section class="page cover">
 <div class="in">
  {ICON_TAG}
  <h1>BooTTY</h1>
  <div class="sub">User's Guide</div>
  <div class="meta">Version 1.4.1-main · December 2026 · Linux and macOS</div>
  <div class="dl"><a href="bootty-users-guide.html" download="bootty-users-guide.html">⬇ Download this guide</a>
   <span>One HTML file. Open it in a web browser. To make a PDF, use Print → Save as PDF.</span></div>
 </div>
 <svg viewBox="0 0 800 300" xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{D["cover"].replace('y="150"', 'y="60"')}</svg>
</section>

<section class="page toc">
 <h2>Contents</h2>
 <ol>
  <li><a href="#cs-linux">Cheat sheet: Linux</a></li>
  <li><a href="#cs-mac">Cheat sheet: macOS</a></li>
  <li><a href="#about">About BooTTY</a></li>
  <li><a href="#install">Install BooTTY</a></li>
  <li><a href="#concepts">Windows, tabs and tiles</a></li>
  <li><a href="#tabs">Work with windows and tabs</a></li>
  <li><a href="#splits">Work with splits</a></li>
  <li><a href="#tilethemes">Tile themes</a></li>
  <li><a href="#config">The configuration file</a></li>
  <li><a href="#appearance">Themes, fonts and transparency</a></li>
  <li><a href="#text">Copy, paste, scroll and search</a></li>
  <li><a href="#palette">The command palette</a></li>
  <li><a href="#shell">Shell integration</a></li>
  <li><a href="#cli">Command-line actions</a></li>
  <li><a href="#files">Files and folders</a></li>
  <li><a href="#trouble">Troubleshooting</a></li>
  <li><a href="#ref">Appendix A: BooTTY settings</a></li>
  <li><a href="#themes">Appendix B: Theme color guide</a></li>
 </ol>
 <div class="note"><b>Note</b> BooTTY is based on Ghostty. Most Ghostty documentation also applies to BooTTY. This guide tells you about the parts that are special to BooTTY. It also gives the most important Ghostty features.</div>
 <h3>How to read the key names</h3>
 <table>
  <tr><th>Symbol</th><th>Linux key</th><th>macOS key</th></tr>
  <tr><td>Primary modifier</td><td><kbd>Ctrl</kbd> (often with <kbd>Shift</kbd>)</td><td><kbd>⌘</kbd> Command</td></tr>
  <tr><td>Alt / Option</td><td><kbd>Alt</kbd></td><td><kbd>⌥</kbd> Option</td></tr>
  <tr><td>Control</td><td><kbd>Ctrl</kbd></td><td><kbd>⌃</kbd> Control</td></tr>
  <tr><td>Shift</td><td><kbd>Shift</kbd></td><td><kbd>⇧</kbd> Shift</td></tr>
  <tr><td>Super</td><td><kbd>Super</kbd> (the Windows or logo key)</td><td>—</td></tr>
 </table>
 <p>In the config file, write keys in lower case with <code>+</code> between them. For example: <code>ctrl+shift+t</code>, <code>cmd+d</code>, <code>super+ctrl+[</code>.</p>
</section>

<section class="page cheat" id="cs-linux">
 <div class="head">{ICON_TAG}<h2>BooTTY cheat sheet</h2><span class="os">Linux</span></div>
 <div class="rb"></div>
 <div class="kgrid" style="margin-top:14px">{cheat(False)}</div>
 <div class="tilebox"><h4>Tile themes (BooTTY)</h4>
  <div class="two"><div>
  <p style="margin:.2em 0">There are no default keys. Use one of these:</p>
  <ul style="margin:.2em 0;padding-left:1.2em">
   <li>Right-click → <b>Split</b> → <b>Change Tile Theme…</b></li>
   <li><kbd>Ctrl</kbd><kbd>Shift</kbd><kbd>P</kbd> → type <b>tile</b></li>
   <li>Add keys to your config (right)</li></ul>
  <p style="margin:.2em 0">In the picker: type to filter, <kbd>↑</kbd><kbd>↓</kbd> to preview, <kbd>Enter</kbd> to keep, <kbd>Esc</kbd> to go back.</p>
  </div><div><pre>{TILE_CFG}</pre></div></div>
 </div>
 <p class="foot">Config file: <code>~/.config/bootty/config.ghostty</code> · See all keys: <code>bootty +list-keybinds</code> · Defaults only: <code>bootty +list-keybinds --default</code></p>
</section>

<section class="page cheat" id="cs-mac">
 <div class="head">{ICON_TAG}<h2>BooTTY cheat sheet</h2><span class="os">macOS</span></div>
 <div class="rb"></div>
 <div class="kgrid" style="margin-top:8px">{cheat(True)}</div>
 <div class="tilebox"><h4>Tile themes (BooTTY)</h4>
  <div class="two"><div>
  <p style="margin:.2em 0">Open the theme picker:</p>
  <ul style="margin:.2em 0 .2em 1.1em;padding:0">
   <li>Menu bar → <b>View</b> → <b>Change Tile Theme…</b></li>
   <li>Right-click → <b>Change Tile Theme…</b></li>
   <li><kbd>⇧</kbd><kbd>⌘</kbd><kbd>P</kbd> → type <b>tile</b></li>
   <li>Add keys to your config (right)</li></ul>
  <p style="margin:.2em 0">In the picker: type to filter, <kbd>↑</kbd><kbd>↓</kbd> or a click to preview, <kbd>Return</kbd> or a double-click to keep, <kbd>Esc</kbd> to go back.</p>
  </div><div><pre>{TILE_CFG_MAC}</pre></div></div>
 </div>
 <p class="foot">Config file: <code>~/.config/bootty/config.ghostty</code> (or <b>BooTTY → Settings…</b>) · Keys in the config: <code>cmd</code> = ⌘, <code>alt</code> = ⌥, <code>ctrl</code> = ⌃, <code>shift</code> = ⇧</p>
</section>

<section class="page part"><div class="pn">PART 2</div><h1>The full guide</h1><div class="rb" style="max-width:300px;margin:0 auto"></div></section>

<section class="page">
<h2 id="about"><span class="num">1</span>About BooTTY</h2>
{fig("overview", "Figure 1. BooTTY adds a small layer on top of the Ghostty core.")}
<p>BooTTY is a terminal emulator. It is a fork of Ghostty. It is fast and it uses the GPU to draw text.</p>
<p>BooTTY adds these features to Ghostty:</p>
<ul>
 <li><b>Tile themes.</b> Each split can have its own color theme.</li>
 <li><b>Theme picker.</b> A searchable list with a live preview.</li>
 <li><b>Tile decoration.</b> A colored border and a title bar on each split.</li>
 <li><b>Own name and folders.</b> BooTTY and Ghostty can be installed together.</li>
 <li><b>Blur fixes.</b> The background blur covers all of the window, also on COSMIC.</li>
</ul>
<div class="note"><b>Note</b> BooTTY keeps the terminal identity of Ghostty. The value of <code>TERM</code> is <code>xterm-ghostty</code>. The value of <code>TERM_PROGRAM</code> is <code>ghostty</code>. Programs that support Ghostty also support BooTTY.</div>

<h2 id="install"><span class="num">2</span>Install BooTTY</h2>
<h3>Linux: which package?</h3>
<table>
 <tr><th>Your Linux version (x86-64)</th><th>Use</th></tr>
 <tr><td>Debian 13 or newer</td><td><code>.deb</code></td></tr>
 <tr><td>Ubuntu 26.04 LTS or newer</td><td><code>.deb</code></td></tr>
 <tr><td>Pop!_OS 26.04 or newer</td><td><code>.deb</code></td></tr>
 <tr><td><b>All other Linux versions</b> with glibc 2.39 or newer (for example Ubuntu 24.04, Pop!_OS 24.04, Linux Mint 22, Fedora, Arch Linux)</td><td><b>AppImage</b></td></tr>
 <tr><td>glibc older than 2.39 (for example Ubuntu 22.04, Pop!_OS 22.04, Debian 12)</td><td>Not supported</td></tr>
 <tr><td>ARM (aarch64)</td><td>Not supported</td></tr>
</table>
<div class="warn"><b>Important</b> The <code>.deb</code> supports only the releases in the table. On all other Linux versions, use the AppImage. To see your glibc version, type <code>ldd --version</code>.</div>
<h3>Linux: install the .deb package</h3>
<p>Only for Debian 13, Ubuntu 26.04 LTS, Pop!_OS 26.04 and newer versions of them (x86-64). On all other Linux versions, use the AppImage.</p>
<ol class="steps">
 <li>Get the file <code>bootty_VERSION_amd64.deb</code> from the <a href="https://github.com/jom4337/bootty/releases">releases page</a>.</li>
 <li>Install it:<pre>sudo apt install ./bootty_*_amd64.deb</pre></li>
 <li>Start BooTTY from your app menu, or type <code>bootty</code>.</li>
</ol>
<p>The package puts BooTTY in <code>/opt/bootty</code> and adds links in <code>/usr</code>. It does not use the files of the Ubuntu <code>ghostty</code> package, so you can install both. To remove BooTTY, type <code>sudo apt remove bootty</code>.</p>
<div class="note"><b>Note</b> There are no automatic updates. Get new versions from the releases page.</div>

<h3>Linux: run the AppImage</h3>
<p>Use the AppImage on all Linux versions that the <code>.deb</code> does not support. It needs x86-64 and glibc 2.39 or newer. It has its own copy of GTK 4 and libadwaita.</p>
<ol class="steps">
 <li>Get the file <code>bootty-VERSION-x86_64.AppImage</code> from the <a href="https://github.com/jom4337/bootty/releases">releases page</a>.</li>
 <li>Make it executable and start it:<pre>chmod +x bootty-*-x86_64.AppImage
./bootty-*-x86_64.AppImage</pre></li>
</ol>
<p>The AppImage does not add BooTTY to the app menu. To add it, use a tool such as Gear Lever or AppImageLauncher.</p>
<div class="tip"><b>Tip</b> If the AppImage does not start and the error is about FUSE, install the <code>libfuse2</code> package. Or start it with <code>--appimage-extract-and-run</code>.</div>

<h3>Linux: build from source</h3>
{fig("build", "Figure 2. Build BooTTY and install it in your home folder.")}
<p>You need these programs:</p>
<ul>
 <li>Zig 0.17</li>
 <li>GTK 4.14 or newer and libadwaita 1.7 or newer (development packages)</li>
 <li><code>blueprint-compiler</code> 0.20.0 or newer</li>
</ul>
<ol class="steps">
 <li>Get the source code:<pre>git clone https://github.com/jom4337/bootty.git
cd bootty</pre></li>
 <li>Build and install BooTTY in <code>~/.local</code>:<pre>zig build -p ~/.local -Doptimize=ReleaseFast</pre></li>
 <li>Make sure that <code>~/.local/bin</code> is in your <code>PATH</code>.</li>
 <li>Start BooTTY from your app menu, or type <code>bootty</code>.</li>
</ol>
<div class="tip"><b>Tip</b> Some Linux versions have an old <code>blueprint-compiler</code>. If the build stops with a blueprint error, install version 0.20.0 or newer.</div>
<h3>macOS: install the .dmg</h3>
<p>Get the file <code>bootty-VERSION-macos.dmg</code> from the <a href="https://github.com/jom4337/bootty/releases">releases page</a>. The app is universal (Apple silicon and Intel). It needs macOS 13 or later.</p>
<p>The app is not signed and not notarized. macOS blocks an app that is not signed the first time. Do these steps one time:</p>
{fig("macopen", "Figure 3. Open BooTTY the first time on macOS.")}
<ol class="steps">
 <li>Open the <code>.dmg</code> file. Drag <b>BooTTY</b> to <b>Applications</b>.</li>
 <li>Open BooTTY. macOS shows a message. Click <b>Done</b>.</li>
 <li>Open <b>System Settings → Privacy &amp; Security</b>.</li>
 <li>Find the message about bootty. Click <b>Open Anyway</b>. Enter your password.</li>
 <li>Click <b>Open Anyway</b> in the next dialog.</li>
</ol>
<p>You can also remove the quarantine flag in a terminal:</p>
<pre>xattr -dr com.apple.quarantine /Applications/bootty.app</pre>
<div class="note"><b>Note</b> The macOS app has no automatic updates. <b>Check for Updates</b> tells you to get new versions from the releases page.</div>
</section>

<section class="page">
<h2 id="concepts"><span class="num">3</span>Windows, tabs and tiles</h2>
{fig("hierarchy", "Figure 4. A window holds tabs. A tab holds one or more tiles.")}
<table>
 <tr><th>Item</th><th>What it is</th></tr>
 <tr><td>Window</td><td>A BooTTY window on your desktop.</td></tr>
 <tr><td>Tab</td><td>One page in a window. The tab bar shows when you have two or more tabs.</td></tr>
 <tr><td>Tile</td><td>One terminal in a tab. BooTTY calls a split a <i>tile</i>. A new window and a new tab each start with one tile.</td></tr>
</table>
<p>Each tile runs its own shell. Each tile can have its own tile theme.</p>

<h2 id="tabs"><span class="num">4</span>Work with windows and tabs</h2>
<table>
 <tr><th>Task</th><th>Linux</th><th>macOS</th></tr>
 <tr><td>Open a new window</td><td>{k("Ctrl+Shift+N")}</td><td>{km("⌘ N")}</td></tr>
 <tr><td>Open a new tab</td><td>{k("Ctrl+Shift+T")}</td><td>{km("⌘ T")}</td></tr>
 <tr><td>Go to the next tab</td><td>{k("Ctrl+Tab")}</td><td>{km("⇧ ⌘ ]")}</td></tr>
 <tr><td>Go to the previous tab</td><td>{k("Ctrl+Shift+Tab")}</td><td>{km("⇧ ⌘ [")}</td></tr>
 <tr><td>Go to tab 1 to 8</td><td>{k("Alt+1…8")}</td><td>{km("⌘ 1…8")}</td></tr>
 <tr><td>Go to the last tab</td><td>{k("Alt+9")}</td><td>{km("⌘ 9")}</td></tr>
 <tr><td>Move the tab</td><td>{k("Ctrl+Shift+PgUp / PgDn")}</td><td>drag the tab</td></tr>
 <tr><td>Close the tab</td><td>{k("Ctrl+Shift+W")}</td><td>{km("⌥ ⌘ W")}</td></tr>
 <tr><td>Close the window</td><td>{k("Alt+F4")}</td><td>{km("⇧ ⌘ W")}</td></tr>
 <tr><td>Fullscreen on / off</td><td>{k("Ctrl+Enter")}</td><td>{km("⌃ ⌘ F")}</td></tr>
 <tr><td>Quit BooTTY</td><td>{k("Ctrl+Shift+Q")}</td><td>{km("⌘ Q")}</td></tr>
</table>
<p>To rename a tile, right-click in the terminal. Select <b>Split → Change Title…</b>.</p>
</section>

<section class="page">
<h2 id="splits"><span class="num">5</span>Work with splits</h2>
{fig("splits", "Figure 5. A split divides the focused tile in two.")}
<p>A split divides the focused tile. The new tile gets the focus. You can split a tile again and again.</p>
<p>You can also right-click in a tile. Then select <b>Split</b> and a direction.</p>
<h3>Move the focus and resize tiles</h3>
{fig("nav", "Figure 6. Move the focus to the tile in a direction.")}
<div class="tip"><b>Tip</b> Zoom makes one tile fill the tab. The other tiles stay. Press the zoom key again to see all tiles.</div>
<p>To close a tile, type <code>exit</code> in its shell. On macOS, you can also press {km("⌘ W")}.</p>
</section>

<section class="page">
<h2 id="tilethemes"><span class="num">6</span>Tile themes</h2>
<p>A tile theme gives one tile its own colors. The other tiles keep their colors. With different colors, you can find the correct tile quickly. For example: production server in red tones, test server in green tones.</p>
{fig("anatomy", "Figure 7. The tile decoration. It uses the colors of the tile theme.")}
<p>A tile theme changes only these colors: <code>palette</code>, <code>background</code>, <code>foreground</code>, <code>cursor-color</code>, <code>cursor-text</code>, <code>selection-foreground</code>, <code>selection-background</code> and <code>bold-color</code>. A tile theme stays when you reload the config.</p>

<h3>Choose a theme with the picker</h3>
{fig("picker", "Figure 8. The picker shows a live preview on the tile.")}
<ol class="steps">
 <li>Right-click in the tile. Select <b>Split → Change Tile Theme…</b>. Or press {k("Ctrl+Shift+P")} and select <b>Tile: Choose Theme…</b>. On macOS, select <b>View → Change Tile Theme…</b> in the menu bar, or right-click and select <b>Change Tile Theme…</b>.</li>
 <li>Type part of the theme name.</li>
 <li>Press {k("↑")} or {k("↓")}. The tile shows each theme.</li>
 <li>Press {k("Enter")} to keep the theme. Press {k("Esc")} to go back to the old colors.</li>
</ol>
<div class="note"><b>Note</b> The picker is a popover. It does not dim the window, so you can see the preview clearly.</div>
<div class="note"><b>macOS</b> A click shows a preview. A double-click or {km("↩")} keeps the theme. The <b>View</b> menu also has <b>Next Tile Theme</b>, <b>Previous Tile Theme</b>, <b>Random Tile Theme</b> and <b>Reset Tile Theme</b>. If the search field shows no cursor, click it. You can type before you click.</div>

<h3>Actions for keys</h3>
<table>
 <tr><th>Action</th><th>What it does</th></tr>
 <tr><td><code>prompt_tile_theme</code></td><td>Opens the picker.</td></tr>
 <tr><td><code>set_tile_theme:NAME</code></td><td>Sets the theme NAME on the focused tile. NAME can also be an absolute path to a theme file.</td></tr>
 <tr><td><code>set_tile_theme:</code></td><td>With an empty value: removes the tile theme. The tile uses the config colors again.</td></tr>
 <tr><td><code>cycle_tile_theme:next</code></td><td>Next theme in <code>tile-theme-cycle</code>.</td></tr>
 <tr><td><code>cycle_tile_theme:previous</code></td><td>Previous theme in <code>tile-theme-cycle</code>.</td></tr>
 <tr><td><code>cycle_tile_theme:random</code></td><td>A random theme from <code>tile-theme-cycle</code>.</td></tr>
</table>
<p>If <code>tile-theme-cycle</code> is empty, BooTTY uses all of the available themes.</p>
<h3>Example configuration</h3>
<pre>{TILE_CFG}
<span class="k">keybind</span> = ctrl+alt+0=set_tile_theme:
<span class="k">keybind</span> = ctrl+alt+p=set_tile_theme:Red Planet</pre>

<h3>Give each new tile a theme</h3>
<p>The setting <code>tile-theme-new</code> sets the theme of a new tile.</p>
{fig("modes", "Figure 9. The four values of <code>tile-theme-new</code>. The tiles show the result after four new tiles.")}

<h3>Set the tile decoration</h3>
<table>
 <tr><th>Setting</th><th>Values</th><th>Default</th></tr>
 <tr><td><code>tile-decoration</code></td><td><code>never</code>, <code>splits</code> (only when a tab has two or more tiles), <code>always</code></td><td><code>splits</code></td></tr>
 <tr><td><code>tile-border-width</code></td><td>Width in pixels. 0 = no border.</td><td><code>3</code></td></tr>
 <tr><td><code>tile-title-bar</code></td><td><code>true</code> or <code>false</code></td><td><code>true</code></td></tr>
</table>
<p>The title bar shows the title of the tile and the name of the tile theme. Programs can set the title. For example, Claude Code sets the title.</p>
</section>

<section class="page">
<h2 id="config"><span class="num">7</span>The configuration file</h2>
{fig("config", "Figure 10. BooTTY reads the settings in this order.")}
<h3>Where is the file?</h3>
<p>BooTTY reads <code>~/.config/bootty/config.ghostty</code>. If that file is not there, it reads <code>~/.config/bootty/config</code>. If you set <code>XDG_CONFIG_HOME</code>, BooTTY uses that folder in place of <code>~/.config</code>.</p>
<p>On macOS, BooTTY also reads <code>~/Library/Application Support/io.github.jom4337.bootty/config.ghostty</code>. <b>BooTTY → Settings…</b> opens this file.</p>
<p>To open the file, press {k("Ctrl+,")} (macOS: {km("⌘ ,")}). Or type <code>bootty +edit-config</code>.</p>
<div class="note"><b>Note</b> BooTTY does not read the Ghostty config in <code>~/.config/ghostty</code>. To use your Ghostty settings, copy the file, or add <code>config-file = ~/.config/ghostty/config</code>.</div>
<h3>The syntax</h3>
<pre><span class="c"># A comment starts with #</span>
<span class="k">font-family</span> = JetBrains Mono
<span class="k">font-size</span> = 12
<span class="k">theme</span> = Catppuccin Mocha
<span class="k">window-padding-x</span> = 8

<span class="c"># Some keys can be repeated</span>
<span class="k">keybind</span> = ctrl+shift+h=goto_split:left
<span class="k">keybind</span> = ctrl+shift+l=goto_split:right

<span class="c"># Load more settings from another file</span>
<span class="k">config-file</span> = ?local.ghostty</pre>
<ul>
 <li>Write one setting on each line: <code>key = value</code>.</li>
 <li>A <code>?</code> before a file name means: the file is optional.</li>
 <li>To set a key back to its default, write it with no value: <code>font-family =</code>.</li>
 <li>Each setting is also a command-line option: <code>bootty --font-size=14</code>.</li>
</ul>
<h3>Apply your changes</h3>
<p>Save the file. Then press {k("Ctrl+Shift+,")} (macOS: {km("⇧ ⌘ ,")}). Some settings, for example the font, apply only to new windows.</p>
<h3>Check the file</h3>
<pre>bootty +validate-config        <span class="c"># show errors</span>
bootty +show-config            <span class="c"># show the settings that are in use</span>
bootty +show-config --default --docs   <span class="c"># all settings, with help text</span>
bootty +explain-config font-size       <span class="c"># help for one setting</span></pre>
</section>

<section class="page">
<h2 id="appearance"><span class="num">8</span>Themes, fonts and transparency</h2>
<h3>Set a theme for all tiles</h3>
<p>BooTTY has more than 900 themes. Appendix B shows all of them. Set a theme with the <code>theme</code> key:</p>
<pre><span class="k">theme</span> = Dracula</pre>
<p>To follow the light or dark mode of your system, give two themes:</p>
{fig("lightdark", "Figure 11. One theme for light mode, one theme for dark mode.")}
<p>To see all themes with a preview, type <code>bootty +list-themes</code>. Put your own themes in <code>~/.config/bootty/themes</code>. A theme file uses the same syntax as the config file.</p>
<h3>The colors of a theme</h3>
{fig("palette", "Figure 12. A theme sets a background, a foreground, a cursor, a selection and 16 palette colors.")}
<p>You can change one color after the theme:</p>
<pre><span class="k">theme</span> = Nord
<span class="k">background</span> = #1b1f27
<span class="k">palette</span> = 1=#ff6b6b</pre>
<h3>Fonts</h3>
<pre><span class="k">font-family</span> = Noto Sans Mono
<span class="k">font-size</span> = 11
<span class="k">font-feature</span> = -calt        <span class="c"># turn off ligatures</span></pre>
<p>To see the fonts that BooTTY can use, type <code>bootty +list-fonts</code>. BooTTY has a built-in fallback font with Nerd Font symbols.</p>
<h3>Transparency and blur</h3>
{fig("opacity", "Figure 13. Background opacity and blur.")}
<pre><span class="k">background-opacity</span> = 0.85
<span class="k">background-blur</span> = true
<span class="k">keybind</span> = ctrl+alt+o=toggle_background_opacity</pre>
<p>Blur needs support from the desktop. It works on KDE Plasma, COSMIC and macOS. On other desktops, the background is transparent but not blurred.</p>
</section>

<section class="page">
<h2 id="text"><span class="num">9</span>Copy, paste, scroll and search</h2>
<h3>Copy and paste</h3>
<ul>
 <li>Select text with the mouse. Double-click selects a word. Triple-click selects a line.</li>
 <li>Copy: {k("Ctrl+Shift+C")} (macOS {km("⌘ C")}). Paste: {k("Ctrl+Shift+V")} (macOS {km("⌘ V")}).</li>
 <li>On Linux, a selection also goes to the primary selection. Middle-click or {k("Shift+Insert")} pastes it.</li>
 <li>To copy on select, set <code>copy-on-select = clipboard</code>.</li>
</ul>
<div class="warn"><b>Caution</b> BooTTY can ask before it pastes text with more than one line. This protects you from commands that run before you read them. Do not turn off <code>clipboard-paste-protection</code> unless you understand the risk.</div>
<h3>Scroll</h3>
<table>
 <tr><th>Task</th><th>Linux</th><th>macOS</th></tr>
 <tr><td>One page up / down</td><td>{k("Shift+PgUp / PgDn")}</td><td>{km("⌘ PgUp / PgDn")}</td></tr>
 <tr><td>To the top / bottom</td><td>{k("Shift+Home / End")}</td><td>{km("⌘ Home / End")}</td></tr>
 <tr><td>To the previous / next prompt</td><td>{k("Ctrl+Shift+↑ / ↓")}</td><td>{km("⌘ ↑ / ↓")}</td></tr>
</table>
<p>To keep more history, set <code>scrollback-limit</code> (in bytes).</p>
<h3>Search</h3>
<ol class="steps">
 <li>Press {k("Ctrl+Shift+F")} (macOS {km("⌘ F")}).</li>
 <li>Type the text. BooTTY marks all matches.</li>
 <li>Press {k("Enter")} for the next match. On macOS, use {km("⌘ G")} and {km("⇧ ⌘ G")}.</li>
 <li>Press {k("Esc")} to close the search.</li>
</ol>
<h3>Save the screen to a file</h3>
<p>{k("Ctrl+Shift+J")} writes the screen and its history to a file. Then it pastes the file path. This is useful to give terminal output to another program.</p>

<h2 id="palette"><span class="num">10</span>The command palette</h2>
{fig("palette_cmd", "Figure 14. The command palette lists all actions, also the BooTTY tile actions.")}
<p>Use the command palette when you do not know the key for an action.</p>
</section>

<section class="page">
<h2 id="shell"><span class="num">11</span>Shell integration</h2>
{fig("shell", "Figure 15. Shell integration marks the start of each prompt.")}
<p>BooTTY adds shell integration to bash, zsh, fish and elvish automatically. Shell integration gives these features:</p>
<ul>
 <li>Jump to the previous or next prompt.</li>
 <li>A new tab or split opens in the folder of the current tile.</li>
 <li>BooTTY does not ask for confirmation to close a tile that is at a prompt.</li>
 <li>Right-click → <b>Notify on Next Command Finish</b> tells you when a long command stops.</li>
 <li>With the <code>sudo</code> feature (off by default), <code>sudo</code> keeps the BooTTY terminfo.</li>
</ul>
<p>To set the features, use <code>shell-integration-features</code>. For example: <code>shell-integration-features = ssh-terminfo,ssh-env</code>.</p>
<h3>SSH</h3>
<p>A remote computer often does not know <code>xterm-ghostty</code>. Then programs show wrong colors or keys. Do one of these:</p>
<ul>
 <li>Turn on the <code>ssh-terminfo</code> feature. BooTTY copies its terminfo to the remote computer.</li>
 <li>Turn on the <code>ssh-env</code> feature. BooTTY sets <code>TERM=xterm-256color</code> for SSH.</li>
 <li>Copy the terminfo yourself: <pre>infocmp -x xterm-ghostty | ssh REMOTE -- tic -x -</pre></li>
</ul>

<h2 id="cli"><span class="num">12</span>Command-line actions</h2>
<table>
 <tr><th>Command</th><th>What it does</th></tr>
 <tr><td><code>bootty</code></td><td>Start BooTTY. Add <code>-e CMD</code> to run a command.</td></tr>
 <tr><td><code>bootty +version</code></td><td>Show the version and the build settings.</td></tr>
 <tr><td><code>bootty +list-themes</code></td><td>Show all themes with a live preview.</td></tr>
 <tr><td><code>bootty +list-fonts</code></td><td>Show the fonts that BooTTY can use.</td></tr>
 <tr><td><code>bootty +list-keybinds</code></td><td>Show the keys that are in use.</td></tr>
 <tr><td><code>bootty +list-actions</code></td><td>Show all actions for keybinds.</td></tr>
 <tr><td><code>bootty +list-colors</code></td><td>Show the named colors.</td></tr>
 <tr><td><code>bootty +edit-config</code></td><td>Open the config file in your editor.</td></tr>
 <tr><td><code>bootty +show-config</code></td><td>Show the settings in use.</td></tr>
 <tr><td><code>bootty +explain-config KEY</code></td><td>Show help for one setting.</td></tr>
 <tr><td><code>bootty +validate-config</code></td><td>Check the config file for errors.</td></tr>
 <tr><td><code>bootty +ssh</code></td><td>SSH with the BooTTY terminfo.</td></tr>
 <tr><td><code>bootty +crash-report</code></td><td>Show the saved crash reports.</td></tr>
</table>
<div class="note"><b>Note</b> On macOS, the command line runs only <code>+</code> actions. To start the app, use <code>open -na bootty.app</code>.</div>
</section>

<section class="page">
<h2 id="files"><span class="num">13</span>Files and folders</h2>
<p>BooTTY uses its own folders. It does not use the Ghostty folders.</p>
<table>
 <tr><th>Item</th><th>Linux path</th></tr>
 <tr><td>Program</td><td><code>~/.local/bin/bootty</code> (build from source) or <code>/opt/bootty/bin/bootty</code> (<code>.deb</code>, with a link in <code>/usr/bin</code>)</td></tr>
 <tr><td>Config file</td><td><code>~/.config/bootty/config.ghostty</code></td></tr>
 <tr><td>Your themes</td><td><code>~/.config/bootty/themes/</code></td></tr>
 <tr><td>Built-in themes</td><td><code>~/.local/share/bootty/themes/</code> or <code>/opt/bootty/share/bootty/themes/</code></td></tr>
 <tr><td>Shell integration</td><td><code>~/.local/share/bootty/shell-integration/</code> or <code>/opt/bootty/share/bootty/shell-integration/</code></td></tr>
 <tr><td>Crash reports</td><td><code>~/.local/state/bootty/</code></td></tr>
 <tr><td>Application ID</td><td><code>io.github.jom4337.bootty</code></td></tr>
</table>
<p>To remove the <code>.deb</code> package, type <code>sudo apt remove bootty</code>. To remove a build from source, delete the program, the <code>share/bootty</code> folder, and the desktop and icon files. Your config stays in <code>~/.config/bootty</code>.</p>
<p>On macOS, the app is <code>/Applications/bootty.app</code>. The bundle ID is <code>io.github.jom4337.bootty</code>. To remove BooTTY, move the app to the Trash.</p>

<h2 id="trouble"><span class="num">14</span>Troubleshooting</h2>
<table>
 <tr><th>Problem</th><th>Cause</th><th>Solution</th></tr>
 <tr><td>My settings do not apply.</td><td>Error in the config, or the setting needs a new window.</td><td>Run <code>bootty +validate-config</code>. Open a new window.</td></tr>
 <tr><td>My Ghostty settings are not used.</td><td>BooTTY reads <code>~/.config/bootty</code>.</td><td>Copy the file, or use <code>config-file</code>.</td></tr>
 <tr><td>Wrong colors or keys over SSH.</td><td>The remote computer does not know <code>xterm-ghostty</code>.</td><td>See <a href="#shell">SSH</a>.</td></tr>
 <tr><td><code>sudo</code> programs show errors about the terminal.</td><td>Root does not find the terminfo.</td><td>Copy the terminfo to <code>/etc/terminfo/x/</code>.</td></tr>
 <tr><td>The tile border does not show.</td><td><code>tile-decoration = splits</code> and the tab has one tile.</td><td>Split the tab, or set <code>tile-decoration = always</code>.</td></tr>
 <tr><td>macOS says that BooTTY cannot be opened.</td><td>The app is not signed.</td><td>Click <b>Open Anyway</b> in <b>Privacy &amp; Security</b>. See <a href="#install">Install BooTTY</a>.</td></tr>
 <tr><td>A key does nothing.</td><td>Another program, or the desktop, uses the key.</td><td>Run <code>bootty +list-keybinds</code>. Bind the action to a different key.</td></tr>
 <tr><td>The background is not blurred.</td><td>The desktop has no blur support.</td><td>Use KDE Plasma, COSMIC or macOS. Or use only <code>background-opacity</code>.</td></tr>
 <tr><td>The theme name is not found.</td><td>The name is not exact.</td><td>Copy the name from <code>bootty +list-themes</code>. Names are case-sensitive.</td></tr>
</table>
</section>

<section class="page">
<h2 id="ref"><span class="num">A</span>Appendix A: BooTTY settings</h2>
<p>These settings are only in BooTTY. They are not in Ghostty.</p>
<table>
 <tr><th>Setting</th><th>Type</th><th>Default</th><th>What it does</th></tr>
 <tr><td><code>tile-theme-cycle</code></td><td>Theme name or path. Repeat the key.</td><td>empty (= all themes)</td><td>The themes for <code>cycle_tile_theme</code> and <code>tile-theme-new</code>.</td></tr>
 <tr><td><code>tile-theme-new</code></td><td><code>none</code>, <code>cycle</code>, <code>random</code>, <code>inherit</code></td><td><code>none</code></td><td>The theme that a new tile gets.</td></tr>
 <tr><td><code>tile-decoration</code></td><td><code>never</code>, <code>splits</code>, <code>always</code></td><td><code>splits</code></td><td>When to show the border and the title bar.</td></tr>
 <tr><td><code>tile-border-width</code></td><td>0–255 pixels</td><td><code>3</code></td><td>Width of the tile border.</td></tr>
 <tr><td><code>tile-title-bar</code></td><td><code>true</code> / <code>false</code></td><td><code>true</code></td><td>Show a title bar on each tile.</td></tr>
</table>
<h3>BooTTY keybind actions</h3>
<table>
 <tr><th>Action</th><th>Palette name</th><th>Platform</th></tr>
 <tr><td><code>prompt_tile_theme</code></td><td>Tile: Choose Theme…</td><td>Linux</td></tr>
 <tr><td><code>cycle_tile_theme:next</code></td><td>Tile: Next Theme</td><td>Linux, macOS</td></tr>
 <tr><td><code>cycle_tile_theme:previous</code></td><td>Tile: Previous Theme</td><td>Linux, macOS</td></tr>
 <tr><td><code>cycle_tile_theme:random</code></td><td>Tile: Random Theme</td><td>Linux, macOS</td></tr>
 <tr><td><code>set_tile_theme:</code> (empty)</td><td>Tile: Reset Theme</td><td>Linux, macOS</td></tr>
 <tr><td><code>set_tile_theme:NAME</code></td><td>—</td><td>Linux, macOS</td></tr>
</table>
<h3>A complete example</h3>
<pre><span class="c"># ~/.config/bootty/config.ghostty</span>
<span class="k">theme</span> = light:Everforest Light Soft,dark:Catppuccin Mocha
<span class="k">font-family</span> = Noto Sans Mono
<span class="k">font-size</span> = 11
<span class="k">background-opacity</span> = 0.9
<span class="k">background-blur</span> = true

<span class="c"># BooTTY tile themes</span>
<span class="k">tile-theme-new</span> = cycle
<span class="k">tile-theme-cycle</span> = Dracula
<span class="k">tile-theme-cycle</span> = Nord
<span class="k">tile-theme-cycle</span> = Gruvbox Dark
<span class="k">tile-theme-cycle</span> = Catppuccin Mocha
<span class="k">tile-decoration</span> = splits
<span class="k">tile-border-width</span> = 3
<span class="k">tile-title-bar</span> = true
<span class="k">keybind</span> = ctrl+alt+t=prompt_tile_theme
<span class="k">keybind</span> = ctrl+alt+n=cycle_tile_theme:next
<span class="k">keybind</span> = ctrl+alt+r=cycle_tile_theme:random
<span class="k">keybind</span> = ctrl+alt+0=set_tile_theme:</pre>
</section>

<section class="page" id="themes">
<h2><span class="num">B</span>Appendix B: Theme color guide</h2>
<p>This appendix shows all {len(names)} themes that come with BooTTY ({n_dark} dark, {n_light} light). Use the name exactly as shown, for example <code>theme = {e(names[100])}</code> or <code>set_tile_theme:{e(names[100])}</code>.</p>
<h3>How to read a card</h3>
<div style="display:grid;grid-template-columns:200px 1fr;gap:18px;align-items:center">
 <div class="tgrid" style="grid-template-columns:1fr">{theme_card("Dracula", T["Dracula"])}</div>
 <ol style="font-size:.88rem;margin:0">
  <li><b>Top:</b> sample text on the background. Green prompt (color 2), blue folder (color 4), red text (color 1), the selection colors and the cursor.</li>
  <li><b>Middle row 1:</b> palette colors 0–7 (black, red, green, yellow, blue, magenta, cyan, white).</li>
  <li><b>Middle row 2:</b> bright colors 8–15.</li>
  <li><b>Bottom:</b> the theme name, light or dark, and the background color.</li>
 </ol>
</div>
<div class="filter"><input id="tq" placeholder="Filter themes by name…"><select id="tm"><option value="all">All</option><option value="dark">Dark</option><option value="light">Light</option></select></div>
<div class="letters">{letter_nav}</div>
{appendix}
</section>

<script>{JS}</script>
</body></html>
"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(doc)
print("themes:", len(names), "dark:", n_dark, "light:", n_light, "bytes:", len(doc))
