# Titanium Plymouth Theme

The boot splash of Titanium: the animated TITANIUM wordmark over the
loading indicator, on the boot background `#07080A`. Also the GRUB theme of
the boot menu, and the installed system's silent-boot GRUB defaults.

## Design

The authoritative design reference is
[`design/titanium-boot-animation.html`](design/titanium-boot-animation.html):
the wordmark in Inter ExtraLight (weight 200) with a metallic silver
gradient (`#E4E3DE` to `#9C9B96`) that fades in from a blur while its
letter-spacing settles from `.85em` to `.5em`, and an indeterminate loading
indicator — a 220px track with a sliding gradient segment — near the bottom
of the screen. The ring and the graphical emblem of earlier designs are
gone; the wordmark is centered and moderately larger than the web
reference, as the boot screen calls for.

The introduction plays once (0.5 s delay, 1.7 s duration, the original
`cubic-bezier(.16,1,.3,1)` easing); the settled wordmark and the
continuously sliding indicator remain until the graphical environment takes
over. The indicator is never a determinate progress bar.

## Implementation

`tools/generate-theme.py` regenerates every asset deterministically:

- `titanium-logo/wordmark/word-*.png` — 52 tightly-cropped transparent
  frames at 30 fps carrying the exact eased state of opacity, blur,
  letter-spacing and glow of the introduction. The real Inter ExtraLight
  outlines (SIL OFL 1.1, embedded in the generator) are rasterized, so no
  font is needed at boot and the shapes are exact.
- `titanium-logo/track.png`, `sweep.png`, `cover.png` — the loading
  indicator's track, sliding gradient segment and the background-colored
  covers that reproduce the HTML's `overflow: hidden`.
- `titanium-logo/{box,entry,bullet,lock}.png` — the password dialog of an
  encrypted boot, in the Titanium palette.
- `titanium-logo/titanium-logo.script` — the Plymouth script theme, with
  the CSS easing curves baked as lookup tables (the script language has no
  bezier solver, and no conditional expressions).
- `grub/titanium/*` — the boot menu's nine-patch frames and colors.
- `defaults/titanium-plymouth-theme.cfg` — the installed system's
  `/etc/default/grub.d` fragment: a hidden one-second boot menu and no
  blinking console cursor, with recovery access preserved.

Everything scales from the 1920x1080 design by the display height, so the
proportions hold across resolutions and aspect ratios. The splash needs no
browser, JavaScript, Python or font at boot — only the theme's own PNG
assets and the script interpreter built into Plymouth.

The `titanium-text` theme is the fallback for consoles without graphics,
with the same identity and palette.

## Regenerating

```shell
python3 tools/generate-theme.py
```

Needs `python3-cairo` and `python3-pil`. The generated assets are committed,
so a package build never depends on the generator.

## Licensing

The script theme is adapted from the Cutefish boot theme (Uri Herrera,
Frederic Gaudet; GPL-2.0-or-later) and keeps its copyright and license.
The wordmark's letterforms come from Inter by Rasmus Andersson, used under
the SIL Open Font License 1.1 (see `design/OFL.txt`); the embedded outlines
are a subset of Inter ExtraLight 4.0. The remaining assets are original
work of the Titanium project under BSD-3-Clause.
