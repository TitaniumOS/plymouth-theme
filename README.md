# Titanium Plymouth Theme

The boot splash of Titanium: the static metallic Titanium logo, centered
on a pure black screen, above the indeterminate loading indicator near
the bottom. Also the GRUB theme of the boot menu, and the installed
system's silent-boot GRUB defaults.

## Design

The authoritative logo asset is `titanium-logo/logo.png`: the supplied
metallic Titanium wordmark, used exactly as supplied — its transparent
padding cropped, downscaled once with an area-average filter to the
maximum size it is ever rendered at, encoded as a lossless PNG. It is
shown centered at about 22% of the screen width (the 1920x1080 design
reference) and never animated: no fades, no movement, no effects. The
scale is the smaller of the display's two design-normalized factors, so
the logo keeps its proportions and its maximum size on standard,
high-resolution and ultrawide displays alike.

The loading indicator is the original design's bar, unchanged: a thin
translucent 220x3 track with rounded ends, near the bottom center 12%
of the screen height above the bottom edge, with an 88-pixel metallic
silver segment sweeping left to right across it every 1.9 seconds on
the original `cubic-bezier(.45,0,.2,1)` easing, clipped to the track,
repeating for as long as the splash is up. It is visible and moving
from the first frame; it is never a determinate progress bar.

## Implementation

The theme is the Plymouth script plugin (`titanium-logo.script`):

- `titanium-logo/logo.png` — the static logo, drawn once, centered.
- `titanium-logo/track.png`, `sweep.png`, `cover.png` — the loading
  indicator's translucent track, the sliding gradient segment, and the
  pure-black covers that reproduce the design's `overflow: hidden`.
- `titanium-logo/{box,entry,bullet,lock}.png` — the password dialog of
  an encrypted boot, in the Titanium palette.
- `titanium-text` — the fallback for consoles without graphics, with
  the same identity.
- `grub/titanium` — the boot menu's nine-patch frames and colors, on
  the same black background.
- `defaults/titanium-plymouth-theme.cfg` — the installed system's
  `/etc/default/grub.d` fragment: a hidden one-second boot menu and no
  blinking console cursor, with recovery access preserved.

The sweep's easing curve is baked as a lookup table, since the script
language has no bezier solver. The bar scales with the display height;
the logo scales as described above. The splash needs no browser,
JavaScript, Python, font or network at boot — only the theme's own PNG
assets and the script interpreter built into Plymouth.

The previous implementation pre-rendered a 52-frame wordmark
introduction from the HTML design and carried its generator, the
embedded Inter ExtraLight outlines and the design files; all of that is
removed. The boot logo is the supplied static asset.

## Licensing

The script theme is adapted from the Cutefish boot theme (Uri Herrera,
Frederic Gaudet; GPL-2.0-or-later) and keeps its copyright and license.
The logo asset is the Titanium project's supplied wordmark. The
remaining assets are original work of the Titanium project under
BSD-3-Clause.
