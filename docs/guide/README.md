# Recap: BooTTY user's guide (HTML and PDF)

Date: 2026-12-04

## The request

Make a BooTTY user's guide in HTML and in PDF, with drawings and diagrams.

- Start with a cheat sheet for Linux and a cheat sheet for macOS.
- Then give the full guide.
- Bonus: an appendix that shows the color scheme of each theme.

## The results

The files are in `docs/guide/`:

| File | What it is |
|---|---|
| `bootty-users-guide.html` | The guide. One self-contained file (about 1 MB). Inline SVG drawings. Theme filter (name, light/dark). |
| `build_guide.py` | The generator script. It makes the HTML file. |
| `README.md` | This file. |

The PDF (51 Letter pages) is not in the repo. Make it with the steps below.

## Online copy and downloadable copy

- GitHub Pages serves the `docs` folder of `main`: <https://jom4337.github.io/bootty/>.
- `docs/index.html` and `docs/guide/index.html` send the reader to the guide.
- `docs/.nojekyll` tells GitHub Pages to serve the files as they are, without Jekyll.
- The cover of the guide has a "Download this guide" button. The button does not show in print or in the PDF.
- After a push to `main` on GitHub, Pages updates the online copy automatically. Push to `github`, not only to `origin`.

## The structure of the guide

1. Cover page and contents page (with a table of key names).
2. Cheat sheet: Linux (one page).
3. Cheat sheet: macOS (one page).
4. Part 2: full guide, chapters 1–14:
   About, Install, Windows/tabs/tiles, Tabs, Splits, Tile themes,
   Config file, Themes/fonts/transparency, Copy/paste/scroll/search,
   Command palette, Shell integration, CLI actions, Files and folders,
   Troubleshooting.
5. Appendix A: BooTTY-only settings and actions, and a full example config.
6. Appendix B: theme color guide. 913 theme cards (697 dark, 216 light), A–Z.

There are 15 SVG figures. The script draws them in Python (functions `tile`, `window`, `box`, `arrow`, `callout`). The tile drawings use the real colors of the themes.

## Where the facts come from

| Fact | Source |
|---|---|
| BooTTY features | `git show 4e2679702` (tile themes), `f56a20b1f` (picker popover), `c221c1a13` (rename, folders), `a2a6d109c` and `9c975c654` (blur fixes) |
| BooTTY config keys | `src/config/Config.zig` (`tile-theme-cycle`, `tile-theme-new`, `tile-decoration`, `tile-border-width`, `tile-title-bar`) |
| BooTTY actions | `src/input/Binding.zig`, `src/input/command.zig` (palette names) |
| Linux default keys | `bootty +list-keybinds --default` |
| macOS default keys | `src/config/Config.zig`, function `Keybinds.init`, the `isDarwin()` block (about line 7266) |
| Context menu labels | `src/apprt/gtk/ui/1.0/surface.blp`, `src/apprt/gtk/ui/1.4/window.blp` |
| Tile actions work in the core (also macOS) | `src/Surface.zig` line 5459 and after |
| `sudo` shell feature is off by default | `src/config/Config.zig` (`sudo: bool = false`) |
| Roadmap (.deb, AppImage, unsigned .dmg) | `ROADMAP.md` |
| Theme colors | `~/.local/share/bootty/themes/` (913 files) |
| Icon | `images/gnome/256.png` (embedded as base64) |

## How to make the guide again

1. Update the repo and install BooTTY, so that the themes are current:

   ```bash
   cd ~/Projects/bootty
   git pull --ff-only origin main
   zig build -p ~/.local -Doptimize=ReleaseFast
   ```

2. Make a work folder and a Python virtual environment with WeasyPrint:

   ```bash
   mkdir -p ~/tmp/guide && cd ~/tmp/guide
   python3 -m venv venv
   ./venv/bin/pip install weasyprint pypdf pillow
   ```

3. Make the HTML file:

   ```bash
   python3 ~/Projects/bootty/docs/guide/build_guide.py ~/tmp/guide/bootty-users-guide.html
   ```

   The script prints the number of themes and the file size.
   To use a different theme folder, give it as the second argument:

   ```bash
   python3 ~/Projects/bootty/docs/guide/build_guide.py out.html ~/Projects/bootty/zig-out/share/bootty/themes
   ```

4. Make the PDF file:

   ```bash
   ./venv/bin/weasyprint -q --media-type print bootty-users-guide.html bootty-users-guide.pdf
   ```

5. Make page previews and look at them:

   ```bash
   mkdir -p png && pdftoppm -r 60 -png bootty-users-guide.pdf png/p
   ```

6. Copy the new HTML file to the repo. Then commit it and push it to `origin` and `github`:

   ```bash
   cp bootty-users-guide.html ~/Projects/bootty/docs/guide/
   ```

## Settings in the script that you can change

- The second argument: the folder with the theme files (default `~/.local/share/bootty/themes`).
- `ICON`: the icon for the cover and the cheat sheets (`images/gnome/256.png` in the repo).
- `LINUX` and `MAC` dictionaries: the cheat sheet keys. Linux keys use `+` between keys. macOS keys use spaces between symbols (for example `"⇧ ⌘ D"`). Use `" / "` between two alternatives.
- `TILE_CFG` and `TILE_CFG_MAC`: the example config in the cheat sheets.
- The `CSS` string: `@page{size:Letter}` sets the paper size. Change it to `A4` if necessary.
- The `doc` f-string: all the text of the guide.

## Problems and solutions

- **Brave did not print in headless mode.** `brave-origin --headless --print-to-pdf` stopped responding, also with a new profile and outside the sandbox. Solution: use WeasyPrint.
- **Small tiles showed overlapping theme names (Figure 9).** `theme_label=""` was ignored because the code used `theme_label or th`. Solution: `th if theme_label is None else theme_label`.
- **"/" showed as a key cap.** Solution: the `k()` and `km()` functions show `/` as plain text.
- **Figure 5 labels overlapped the tiles.** Solution: the tiles moved to the right.
- **Captions went to the next page.** Solution: each figure and its caption are in a `div.figwrap` with `break-inside: avoid`.

## Open items

- 2026-12-05: the macOS chapter now describes the released `.dmg`, the macOS picker (View menu, context menu, double-click to keep) and the Application Support config path. The facts come from `macos/bootty-port.md`. The macOS keys are not tested on a Mac again.
- The guide shows the public GitHub clone URL and the application ID. Both contain the GitHub user name. Remove them if necessary.
- 2026-12-06: the install chapter describes the `.deb` (Debian 13, Ubuntu 26.04 and newer, installed in `/opt/bootty`) and the AppImage (glibc 2.39 or newer). Both are built in the Debian 13 container (`dist/linux/build-in-docker.sh`).
- Text style: ASD-STE100 Simplified Technical English.
