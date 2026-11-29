<div align="center">

# MechtaFork Cursors

**Windows 11 cursor schemes drawn in code: 9 base schemes in the style of the Windows 11 concept and 15 brand
`</>` schemes. Every cursor comes in six sizes up to 256 px, with animated busy cursors, a one-click
`install.inf` and skins for Mouse X.**

[Русский](README.ru.md)

[![Status](https://img.shields.io/badge/status-1.2.0-brightgreen)](CHANGELOG.md) [![Release](https://img.shields.io/github/v/release/MechtaFork/Cursors)](https://github.com/MechtaFork/Cursors/releases/latest) [![Art: CC BY 4.0](https://img.shields.io/badge/art-CC_BY_4.0-lightgrey)](LICENSE-ART.md) [![Code: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE) [![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![Skia](https://img.shields.io/badge/skia--python-drawing-orange)](https://github.com/kyamagu/skia-python) [![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-D97757?logo=claude&logoColor=white)](https://claude.com/claude-code)

</div>

Code, tests and docs were written by Claude (Anthropic) in Claude Code; ideas, review and decisions are Alexey's.

![All schemes](preview/compare-all-mousex.png)

## Schemes

**Base (release 1.2.0)** - the shapes follow the Windows 11 cursor concept: a kite arrow with a notch, resize arrows
as triangles on a thin shaft. The crossbar on the arrow turns it into an «A», and the busy ring carries the same «A».

| Scheme | Look |
| --- | --- |
| Classic Dark | dark body, light grey outline, Windows 11 blue and red |
| Classic Light | white body, dark outline |
| Clear Light | Classic Light with a 25 % see-through body |
| Gradient Dark | dark body with the pink-violet-cyan gradient on the details |
| Gradient Light | light body with the gradient |
| Gradient Clear Dark | Gradient Dark with a 55 % see-through body |
| Classic Dark Plain, Classic Light Plain, Clear Light Plain | the same three schemes with an empty busy ring (no «A»), since 1.1.0 |

**Brand `</>`** - a separate download: 10 styles in the logo palette (Solid, Neon, Glass, Flat, Chevron, Volume,
Sticker, Thin, Double, Pixel) and 5 palettes in the Solid style (Turquoise, Pink Mint, Sunset, Ice, Acid).

Each scheme has all 17 Windows roles: normal, help, working in background, busy, precision, text, handwriting,
unavailable, four resize directions, move, alternate, link, location and person.

## Install

**Windows, the easy way** (since 1.2.0): run `MechtaFork-Cursors-Setup-1.2.0.exe` from
[Releases](https://github.com/MechtaFork/Cursors/releases/latest). It installs all 24 schemes for your user (no admin
rights), shows a preview and turns on the scheme you pick. Uninstall from Settings -> Apps; Windows cursors come back.
Silent: `MechtaFork-Cursors-Setup-1.2.0.exe /VERYSILENT /SCHEME="Classic Dark"`. Also `winget install MechtaFork.Cursors`
and Scoop, once the manifests are accepted.

**Windows, by hand:** download a zip from [Releases](https://github.com/MechtaFork/Cursors/releases/latest) and unpack it.

1. Right-click `install.inf` in the scheme folder and choose **Install** (Windows 11: **Show more options** first).
2. Settings -> Bluetooth & devices -> Mouse -> Additional mouse settings -> Pointers -> pick the scheme -> OK.

To remove it, pick another scheme and press **Delete**; the folder `C:\Windows\Cursors\<scheme>` can go too.

**Linux** (X11 and Wayland - GNOME, KDE): unpack a theme from `MechtaFork-Cursors-linux-1.2.0.zip` into
`~/.icons/` (`tar xzf MechtaFork-Classic-Dark.tar.gz -C ~/.icons`) and pick it in the system cursor settings. Every theme
has sizes 24-128 px, the animated busy cursors and the X11/CSS cursor names.

**macOS**: open a `.cape` from `MechtaFork-Cursors-macos-1.2.0.zip` in [Mousecape](https://github.com/alexzielenski/Mousecape)
and apply it. Not tested on a real Mac.

**Websites**: `npm install mechtafork-cursors`, link `classic-dark.css` and put `class="alx-classic-dark"` on `<body>` -
PNG 1x/2x with the right click points; busy cursors are static there (browsers do not animate cursors).

**Mouse X** (Steam): copy `MouseX/<scheme>.curskin` to `Documents\MouseX` and press **Refresh** in the Saved tab.

## Build

```
uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" python -I src/build.py out
```

All 24 schemes go to `out/` (about 3 minutes), with two zips and the Mouse X skins in `out/MouseX`.

- `src/scheme.py` - the base shapes and the 17 roles;
- `src/brand.py`, `src/brand_styles*.py`, `src/brand_scheme.py` - the brand glyphs, styles and palettes;
- `src/build.py` - `.cur` (six sizes, PNG inside from 64 px), `.ani` (30 frames, one turn a second), `install.inf`;
- `src/mousex.py` - the Mouse X `.curskin` format (protobuf), with a reader for the tests;
- `src/ports.py` - Linux xcursor themes, macOS `.cape`, web PNG + CSS and the Inno Setup installer with winget and
  Scoop manifests, all made from the finished `.cur`/`.ani` (`python -I src/ports.py out` after the build).

Sizes are measured, not guessed: each role is scaled so the part you can see on a dark background has one size in
every scheme, with a small correction for line weight. A Windows `.ani` frame over about 70 KB does not load, so the
largest sizes are dropped from an animation until every frame fits.

## Tests

```
uv run --no-project --with skia-python --with numpy --with "pillow>=11.3" --with pytest --with pytest-cov python -I -m pytest tests --cov=src
```

Laws: Windows loads every file at 32-256 px; 17 roles in the order of the Windows scheme string; every `.ani` frame
fits the limit; nothing is cut by the canvas edge and the click point lies on the drawing; the arrow tip is the click
point; every role hits its target size; see-through schemes really show through; the Mouse X skin reads back with all
13 roles; the build gives the same bytes twice.

## License

Cursor images (`.cur`, `.ani`, `.curskin`, previews) - [CC BY 4.0](LICENSE-ART.md): share and change them, credit
MechtaFork. Code in `src/`, `tests/` and `tools/` - [MIT](LICENSE).
