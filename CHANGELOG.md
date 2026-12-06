# Changelog

## 2.0.0 - 2026-12-06

Cursors 2.0: the MechtaFork 2.0 look comes to the cursors, so this is a new main version.

- 5 new schemes in the MechtaFork 2.0 style (separate zip `MechtaFork-Cursors-Mode2-2.0.0.zip`): Mode 2.0 Dark, Light,
  Amber, Ember and Rose. Deep dark teal, amber, cream and pink from the MechtaFork 2.0 brand, the same shapes and
  sizes as the base schemes, a thin amber line along the arrow and the MechtaFork fork sign in the busy ring. All 17
  roles, `install.inf`, Mouse X skins, Linux, macOS and web files.
- The installer `MechtaFork-Cursors-Setup-2.0.0.exe` has all 29 schemes (24 + 5 Mode 2.0) on the page with the
  preview; the Linux and macOS zips have all 29 too.
- The 24 older schemes did not change (same cursor files as 1.3.0, checked by a test; only the version line in
  `README.txt` is new).
- Installer, npm, winget and Scoop texts count the schemes instead of saying 24. Web class names drop the dot:
  `.mf-mode2-dark`.

## 1.3.0 - 2026-12-05

- New name: the project is now MechtaFork Cursors. Every scheme is called «MechtaFork <scheme>» (was «MechtaFork <scheme>»),
  the zips, installer, npm package (`mechtafork-cursors`), winget (`MechtaFork.Cursors`), Scoop, Linux and macOS files
  follow. Web CSS classes and variables are now `.mf-<scheme>` and `--mf-<role>` (were `.alx-` and `--alx-`).
  The cursor images did not change. The uninstaller also resets schemes installed by 1.2.x.

## 1.2.1 - 2026-11-29

- Fix: in the Mouse X skins the two diagonal resize cursors were swapped (since 1.0.0). Mouse X calls «/»
  SIZE_FDIAGONAL, the other way round from Qt. Now ↗↙ and ↖↘ are where Windows puts them. Windows `.cur`, Linux,
  macOS and web files were right and did not change; the installer, Linux and macOS packages stay 1.2.0.

## 1.2.0 - 2026-11-29

- Windows installer `MechtaFork-Cursors-Setup-1.2.0.exe`: all 24 schemes for the current user, a page to pick the
  scheme with a preview, turns it on at once; uninstall brings the Windows cursors back. Silent install with
  `/SCHEME=`. winget and Scoop manifests.
- Linux: X11 cursor themes (`.tar.gz`, sizes 24-128, animated busy, X11 and CSS names).
- macOS: `.cape` files for Mousecape (not tested on a real Mac).
- Web: PNG 1x/2x + CSS per scheme, npm package `mechtafork-cursors`.
- Fix: in Brand Pixel the 48 px image was really 32 px (since 1.0.0). Now 48 px is drawn on a 24 px grid with
  2 px steps.

## 1.1.0 - 2026-11-29

- 3 new base schemes: Classic Dark Plain, Classic Light Plain, Clear Light Plain - the same as their pairs, but the
  busy ring is empty (no «A»). Same sizes as the pair.
- Mouse X skins open in the Mouse X skin editor (the read-only flag of 1.0.0 is gone).

## 1.0.0 - 2026-11-28

First release.

- 6 base schemes in the style of the Windows 11 cursor concept: Classic Dark, Classic Light, Clear Light,
  Gradient Dark, Gradient Light, Gradient Clear Dark. The arrow with a crossbar reads as «A», the busy ring holds the
  same «A».
- 15 brand `</>` schemes (separate zip): 10 styles in the logo palette and 5 palettes in the Solid style.
- All 17 Windows roles, six sizes from 32 to 256 px, animated busy and working cursors (30 frames, one turn a second),
  `install.inf` for one-click install.
- Mouse X skins (`.curskin`) for every scheme, with 13 roles.
- Sizes measured on what is visible on a dark background, so every role has one size across all 21 schemes.
