#!/usr/bin/env python3
"""
generate-theme.py — generates the Titanium Plymouth and GRUB theme assets.

The authoritative design is design/titanium-boot-animation.html: the
animated TITANIUM wordmark (Inter ExtraLight, weight 200, metallic silver
gradient, blur-to-sharp reveal, letter-spacing settling from .85em to .5em,
soft glow) and the indeterminate loading indicator (a 220x3 track with a
sliding gradient segment). The ring and emblem of the older design are gone
by decision; the wordmark is centered and moderately larger than the web
reference, as specified for the boot screen.

How the animation is implemented
--------------------------------
The wordmark introduction is pre-rendered: 51 tightly-cropped transparent
frames at 30 fps covering the 1.7 s introduction (0.5 s after start), each
frame carrying the exact eased state of opacity, blur, letter-spacing and
glow. The introduction plays once; the settled frame stays on screen.

The loading indicator is native Plymouth script: the track and the sliding
gradient segment are small images, the sweep moves with the original
cubic-bezier(.45,0,.2,1) easing (a baked lookup table, since the script
language has no bezier solver), and the overflow hidden by the HTML's
overflow:hidden is reproduced with two background-colored cover sprites.

Everything scales from the 1920x1080 design by the display height, so the
proportions hold across resolutions and aspect ratios.

The glyph outlines of Inter ExtraLight 4.0 (SIL Open Font License 1.1) are
embedded below, exactly as extracted from the font, so the generator needs
no font files and the rendered shapes are the real ones.

    python3 tools/generate-theme.py            # regenerate every asset
"""
import math
import os

import cairo
from PIL import Image as PILImage
from PIL import ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------------------
# Embedded glyph data: Inter ExtraLight 4.0 (SIL Open Font License 1.1),
# font units, y up. Extracted from Inter-ExtraLight.otf with fontTools:
# outlines, advances and the GPOS pair kerning of "TITANIUM".
# ---------------------------------------------------------------------------
FONT = {
    "name": "Inter ExtraLight 4.0 (OFL)", "upm": 2048, "ascent": 1984, "descent": 494,
    "adv": {"U": 1489, "N": 1568, "M": 1838, "A": 1344, "I": 523, "T": 1282},
    "kern": {"TI": 0, "IT": 0, "TA": -174, "AN": 0, "NI": 0, "IU": 0, "UM": 0},
    "glyphs": {
        "T": [["moveTo",[[118,1403]]],["lineTo",[[594,1403]]],["lineTo",[[594,0]]],["lineTo",[[688,0]]],["lineTo",[[688,1403]]],["lineTo",[[1164,1403]]],["lineTo",[[1164,1490]]],["lineTo",[[118,1490]]],["closePath",[]]],
        "I": [["moveTo",[[309,1490]]],["lineTo",[[215,1490]]],["lineTo",[[215,0]]],["lineTo",[[309,0]]],["closePath",[]]],
        "A": [["moveTo",[[61,0]]],["lineTo",[[161,0]]],["lineTo",[[333,469]]],["lineTo",[[1010,469]]],["lineTo",[[1184,0]]],["lineTo",[[1283,0]]],["lineTo",[[728,1490]]],["lineTo",[[613,1490]]],["closePath",[]],["moveTo",[[364,555]]],["lineTo",[[550,1064]]],["curveTo",[[586,1161],[625,1273],[670,1413]]],["curveTo",[[715,1274],[754,1163],[790,1064]]],["lineTo",[[978,555]]],["closePath",[]]],
        "N": [["moveTo",[[215,0]]],["lineTo",[[309,0]]],["lineTo",[[309,1036]]],["curveTo",[[309,1124],[304,1240],[301,1370]]],["curveTo",[[388,1234],[451,1136],[521,1035]]],["lineTo",[[1248,0]]],["lineTo",[[1353,0]]],["lineTo",[[1353,1490]]],["lineTo",[[1259,1490]]],["lineTo",[[1259,431]]],["curveTo",[[1259,340],[1261,232],[1266,117]]],["curveTo",[[1198,229],[1129,333],[1069,418]]],["lineTo",[[319,1490]]],["lineTo",[[215,1490]]],["closePath",[]]],
        "U": [["moveTo",[[745,-23]]],["curveTo",[[1066,-23],[1296,201],[1296,505]]],["lineTo",[[1296,1490]]],["lineTo",[[1202,1490]]],["lineTo",[[1202,510]]],["curveTo",[[1202,255],[1013,67],[745,67]]],["curveTo",[[476,67],[287,255],[287,510]]],["lineTo",[[287,1490]]],["lineTo",[[193,1490]]],["lineTo",[[193,505]]],["curveTo",[[193,201],[424,-23],[745,-23]]],["closePath",[]]],
        "M": [["moveTo",[[215,0]]],["lineTo",[[306,0]]],["lineTo",[[306,1041]]],["curveTo",[[306,1143],[304,1269],[302,1381]]],["curveTo",[[349,1255],[396,1133],[435,1041]]],["lineTo",[[876,0]]],["lineTo",[[962,0]]],["lineTo",[[1401,1041]]],["curveTo",[[1440,1134],[1488,1258],[1533,1381]]],["curveTo",[[1532,1266],[1530,1141],[1530,1041]]],["lineTo",[[1530,0]]],["lineTo",[[1623,0]]],["lineTo",[[1623,1490]]],["lineTo",[[1490,1490]]],["lineTo",[[1027,386]]],["curveTo",[[994,307],[954,199],[920,104]]],["curveTo",[[885,201],[846,308],[813,386]]],["lineTo",[[347,1490]]],["lineTo",[[215,1490]]],["closePath",[]]],
    },
}

TEXT = "TITANIUM"

# ---------------------------------------------------------------------------
# Design constants. The sizes follow the boot-screen specification at
# 1920x1080 (the web reference's clamp() values are the small-screen floor;
# the boot screen uses the moderately larger specified sizes).
# ---------------------------------------------------------------------------
DESIGN_W, DESIGN_H = 1920, 1080
FONT_PX = 48.0                       # wordmark font size
LS_FROM, LS_TO = 0.85, 0.5           # letter-spacing, em
BAR_W, BAR_H, BAR_BOTTOM = 220.0, 3.0, 130.0
SWEEP_W = BAR_W * 0.4                # 40% of the track, as in the HTML

BG = (0x07, 0x08, 0x0A)
TI_LIGHT = (0xE4, 0xE3, 0xDE)
TI_MID = (0x9C, 0x9B, 0x96)

WORD_DELAY, WORD_DUR = 0.5, 1.7
BAR_DELAY, FADE_DUR, SLIDE_DUR = 1.8, 1.0, 1.9
FPS = 30

E_WORD = (0.16, 1, 0.3, 1)           # --e
E_FADE = (0.25, 0.1, 0.25, 1)        # CSS ease
E_SLIDE = (0.45, 0, 0.2, 1)

BLUR_FROM_PX = 10.0                  # blur(10px) -> blur(0px)
SHADOW_BLUR_PX = 14.0                # drop-shadow(0 0 14px ...)
SHADOW_ALPHA = 0.22

SS = 2.0                             # supersampling for crisp glyph edges


def cubic_bezier(x1, y1, x2, y2):
    def bx(t): return 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3
    def by(t): return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3

    def ease(u):
        if u <= 0: return 0.0
        if u >= 1: return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if bx(mid) < u: lo = mid
            else: hi = mid
        return by((lo + hi) / 2)
    return ease


# ---------------------------------------------------------------------------
# Wordmark rendering
# ---------------------------------------------------------------------------
def glyph_paths(ctx, px_per_unit, pen_x, baseline, ls_px):
    """Draws the wordmark's glyph outlines into a cairo context (y down)."""
    x = pen_x
    for i, ch in enumerate(TEXT):
        contours, cur = [], None
        for op, pts in FONT["glyphs"][ch]:
            if op == "moveTo":
                cur = [pts[0]]
            elif op == "lineTo":
                cur.append(pts[0])
            elif op == "curveTo":
                cur.append((pts[0], pts[1], pts[2]))
            elif op == "closePath":
                contours.append(cur)
        for contour in contours:
            ctx.new_sub_path()
            first = contour[0]
            ctx.move_to(x + first[0] * px_per_unit, baseline - first[1] * px_per_unit)
            for seg in contour[1:]:
                if len(seg) == 2:            # line
                    ctx.line_to(x + seg[0] * px_per_unit, baseline - seg[1] * px_per_unit)
                else:                        # cubic
                    c1, c2, p = seg
                    ctx.curve_to(x + c1[0] * px_per_unit, baseline - c1[1] * px_per_unit,
                                 x + c2[0] * px_per_unit, baseline - c2[1] * px_per_unit,
                                 x + p[0] * px_per_unit, baseline - p[1] * px_per_unit)
            ctx.close_path()
        x += (FONT["adv"][ch] + FONT["kern"].get(ch + (TEXT[i + 1] if i + 1 < len(TEXT) else ""), 0)) * px_per_unit + ls_px


def word_layout(p):
    """The CSS layout: pen start and baseline of the wordmark at spacing
    progress p, in design pixels (line box centered on the screen)."""
    font_px = FONT_PX
    ls_px = (LS_FROM + (LS_TO - LS_FROM) * p) * font_px
    pad = 0.5 * font_px
    k = font_px / FONT["upm"]
    adv = sum(FONT["adv"][c] * k + FONT["kern"].get(c + (TEXT[i + 1] if i + 1 < len(TEXT) else ""), 0) * k
              for i, c in enumerate(TEXT))
    box_w = pad + adv + len(TEXT) * ls_px
    box_top = DESIGN_H / 2 - font_px / 2
    content_h = (FONT["ascent"] + FONT["descent"]) * k
    baseline = box_top + (font_px - content_h) / 2 + FONT["ascent"] * k
    pen_x = DESIGN_W / 2 - box_w / 2 + pad
    return pen_x, baseline, ls_px, font_px, k


def render_glyph_mask(p):
    """An 8-bit alpha mask of the wordmark at spacing progress p, at design
    scale, supersampled and downscaled for anti-aliasing."""
    pen_x, baseline, ls_px, font_px, k = word_layout(p)
    w, h = int(DESIGN_W), int(DESIGN_H)
    surface = cairo.ImageSurface(cairo.FORMAT_A8, int(w * SS), int(h * SS))
    ctx = cairo.Context(surface)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    ctx.scale(SS, SS)
    glyph_paths(ctx, k, pen_x, baseline, ls_px)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    return PILImage.frombuffer("L", (surface.get_width(), surface.get_height()),
                               surface.get_data()).resize((w, h), PILImage.LANCZOS)


def render_word_frame(p):
    """The composited wordmark at introduction progress p (0..1): gradient
    fill through the glyph mask, the blur-to-sharp filter, the glow
    underneath, and the element opacity — exactly the CSS chain."""
    opacity = p
    blur_px = BLUR_FROM_PX * (1.0 - p)
    glow_sigma = math.sqrt((BLUR_FROM_PX * (1.0 - p)) ** 2 + (SHADOW_BLUR_PX / 2.0) ** 2)
    glow_alpha = SHADOW_ALPHA * p * p

    mask = render_glyph_mask(p)
    w, h = mask.size

    # Gradient fill clipped by the glyph mask: a vertical linear gradient
    # across the 48px line box, as background-clip: text does.
    _, _, _, font_px, _ = word_layout(p)
    box_top = DESIGN_H / 2 - font_px / 2
    grad = PILImage.new("RGBA", (w, h))
    px = grad.load()
    top, bottom = TI_LIGHT, TI_MID
    for y in range(h):
        t = min(1.0, max(0.0, (y - box_top) / font_px))
        row = (int(top[0] + (bottom[0] - top[0]) * t),
               int(top[1] + (bottom[1] - top[1]) * t),
               int(top[2] + (bottom[2] - top[2]) * t), 255)
        for x in range(w):
            px[x, y] = row
    glyphs = PILImage.new("RGBA", (w, h), (0, 0, 0, 0))
    glyphs.paste(grad, (0, 0), mask)

    # Glow: a solid copy of the glyphs under a Gaussian of the shadow's sigma.
    solid = PILImage.new("RGBA", (w, h), (0, 0, 0, 0))
    solid_col = PILImage.new("RGBA", (w, h), TI_LIGHT + (255,))
    solid.paste(solid_col, (0, 0), mask)
    glow = solid.filter(ImageFilter.GaussianBlur(glow_sigma))
    glow.putalpha(glow.getchannel("A").point(lambda a: int(a * glow_alpha)))

    merged = PILImage.alpha_composite(glow, glyphs)
    if blur_px > 0.01:
        # The element's own blur applies to the composited element, after
        # its drop-shadow in the CSS chain.
        merged = merged.filter(ImageFilter.GaussianBlur(blur_px))

    if opacity < 1.0:
        merged.putalpha(merged.getchannel("A").point(lambda a: int(a * opacity)))
    return merged


# ---------------------------------------------------------------------------
# Asset writers
# ---------------------------------------------------------------------------
def save_rgba(image, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path, optimize=True)
    print("  wrote", os.path.relpath(path, ROOT), image.size)


def rounded_rect(size, radius, fill, outline=None, outline_width=1):
    w, h = size
    scale = 4
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w * scale, h * scale)
    ctx = cairo.Context(surface)
    ctx.scale(scale, scale)
    ctx.set_source_rgba(*[c / 255 for c in fill[:3]], fill[3] / 255 if len(fill) > 3 else 1)
    z = outline_width / 2
    ctx.new_sub_path()
    ctx.arc(z + radius, z + radius, radius, math.pi, math.pi / 2)
    ctx.arc(w - z - radius, z + radius, radius, math.pi / 2, 0)
    ctx.arc(w - z - radius, h - z - radius, radius, 0, math.pi / 2)
    ctx.arc(z + radius, h - z - radius, radius, math.pi / 2, math.pi)
    ctx.close_path()
    ctx.fill_preserve()
    if outline:
        ctx.set_source_rgba(*[c / 255 for c in outline[:3]], outline[3] / 255 if len(outline) > 3 else 1)
        ctx.set_line_width(outline_width)
        ctx.stroke()
    return PILImage.frombuffer("RGBA", (surface.get_width(), surface.get_height()),
                               surface.get_data()).resize((w, h), PILImage.LANCZOS)


def gradient_segment(w, h, color):
    """The sweep: transparent -> color -> transparent across its width."""
    img = PILImage.new("RGBA", (w, h))
    px = img.load()
    for x in range(w):
        t = x / (w - 1)
        a = int(255 * (1.0 - abs(2.0 * t - 1.0)))
        for y in range(h):
            px[x, y] = color + (a,)
    return img


def generate_wordmark_frames(out_dir):
    ease = cubic_bezier(*E_WORD)
    n = int(WORD_DUR * FPS) + 1                    # 51 frames, 0..50

    # The common crop box: settled bounds plus blur and glow margins, so
    # every frame shares the same on-screen origin and stays centered.
    pen, baseline, ls, font_px, k = word_layout(1.0)
    adv_total = sum(FONT["adv"][c] * k for c in TEXT)
    margin = int(BLUR_FROM_PX + SHADOW_BLUR_PX + 8)
    x0 = max(0, int(pen - margin))
    x1 = min(DESIGN_W, int(pen + adv_total + LS_TO * font_px * len(TEXT) + margin))
    box_top = int(DESIGN_H / 2 - font_px / 2 - margin)
    box_bottom = int(DESIGN_H / 2 + font_px / 2 + margin)
    box = (x0, max(0, box_top), x1, min(DESIGN_H, box_bottom))

    for i in range(n):
        p = ease(i / (n - 1)) if i < n - 1 else 1.0
        frame = render_word_frame(p).crop(box)
        save_rgba(frame, os.path.join(out_dir, "word-%03d.png" % i))
    print("  wordmark: %d frames of %dx%d" % (n, box[2] - box[0], box[3] - box[1]))
    return box, n


def generate_bar_assets(out_dir):
    # The track: 220x3, radius 1.5 (a stadium), rgba(255,255,255,.07).
    track = rounded_rect((int(BAR_W), int(BAR_H)), BAR_H / 2.0, (255, 255, 255, int(255 * 0.07)))
    save_rgba(track, os.path.join(out_dir, "track.png"))
    # The sweep: 88x3 gradient segment.
    save_rgba(gradient_segment(int(SWEEP_W), int(BAR_H), TI_LIGHT), os.path.join(out_dir, "sweep.png"))
    # The covers: opaque background pixels that reproduce overflow:hidden.
    cover = PILImage.new("RGBA", (4, 4), BG + (255,))
    save_rgba(cover, os.path.join(out_dir, "cover.png"))


def generate_dialog_assets(out_dir):
    # The password dialog of an encrypted boot, in the Titanium palette.
    save_rgba(rounded_rect((290, 78), 8, (0x11, 0x12, 0x14, 255), (0x2C, 0x2C, 0x30, 255), 1),
              os.path.join(out_dir, "box.png"))
    save_rgba(rounded_rect((200, 30), 6, (0x0A, 0x0B, 0x0D, 255), (0x3A, 0x3A, 0x40, 255), 1),
              os.path.join(out_dir, "entry.png"))
    bullet = PILImage.new("RGBA", (7, 7), TI_LIGHT + (255,))
    save_rgba(bullet, os.path.join(out_dir, "bullet.png"))

    # A small padlock glyph.
    s = 44
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, s * 4, s * 4)
    ctx = cairo.Context(surface)
    ctx.scale(4, 4)
    ctx.set_line_width(2.4)
    ctx.set_source_rgba(0xE4 / 255, 0xE3 / 255, 0xDE / 255, 0.85)
    ctx.translate(s / 2, s / 2 + 3)
    ctx.new_sub_path()
    ctx.arc(0, -6, 7.5, math.pi, 0)
    ctx.stroke()
    ctx.new_sub_path()
    x0, y0, w0, h0, r0 = -12, -6, 24, 20, 4
    ctx.move_to(x0 + r0, y0)
    ctx.line_to(x0 + w0 - r0, y0)
    ctx.arc(x0 + w0 - r0, y0 + r0, r0, -math.pi / 2, 0)
    ctx.line_to(x0 + w0, y0 + h0 - r0)
    ctx.arc(x0 + w0 - r0, y0 + h0 - r0, r0, 0, math.pi / 2)
    ctx.line_to(x0 + r0, y0 + h0)
    ctx.arc(x0 + r0, y0 + h0 - r0, r0, math.pi / 2, math.pi)
    ctx.line_to(x0, y0 + r0)
    ctx.arc(x0 + r0, y0 + r0, r0, math.pi, math.pi * 1.5)
    ctx.close_path()
    ctx.stroke()
    lock = PILImage.frombuffer("RGBA", (surface.get_width(), surface.get_height()),
                               surface.get_data()).resize((s, s), PILImage.LANCZOS)
    save_rgba(lock, os.path.join(out_dir, "lock.png"))


def generate_grub_assets(out_dir):
    # The 9-patch frames of the boot menu, in the Titanium palette: silver
    # for the selected entry's frame, near-invisible dark for the others.
    def patches(color, prefix, thickness=2):
        size = 40
        r = 8
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        ctx = cairo.Context(surface)
        ctx.set_source_rgba(*[c / 255 for c in color[:3]], color[3] / 255)
        ctx.set_line_width(thickness)
        z = thickness / 2
        ctx.new_sub_path()
        ctx.arc(z + r, z + r, r, math.pi, math.pi / 2)
        ctx.arc(size - z - r, z + r, r, math.pi / 2, 0)
        ctx.arc(size - z - r, size - z - r, r, 0, math.pi / 2)
        ctx.arc(z + r, size - z - r, r, math.pi / 2, math.pi)
        ctx.close_path()
        ctx.stroke()
        img = PILImage.frombuffer("RGBA", (size, size), surface.get_data())
        t = thickness + 6  # the border's thickness plus the corner curve
        crops = {
            "nw": img.crop((0, 0, t, t)),
            "n":  img.crop((t, 0, size - t, t)),
            "ne": img.crop((size - t, 0, size, t)),
            "w":  img.crop((0, t, t, size - t)),
            "c":  img.crop((t, t, size - t, size - t)),
            "e":  img.crop((size - t, t, size, size - t)),
            "sw": img.crop((0, size - t, t, size)),
            "s":  img.crop((t, size - t, size - t, size)),
            "se": img.crop((size - t, size - t, size, size)),
        }
        for name, im in crops.items():
            save_rgba(im, os.path.join(out_dir, "%s_%s.png" % (prefix, name)))

    patches((0xE4, 0xE3, 0xDE, 208), "select")
    patches((0x2C, 0x2C, 0x30, 255), "item")


# ---------------------------------------------------------------------------
# The Plymouth script, with the easing tables baked in
# ---------------------------------------------------------------------------
SCRIPT_TEMPLATE = '''/*
    Titanium boot splash — the Plymouth script theme.

    The design is the Titanium wordmark: an Inter ExtraLight "TITANIUM"
    with a metallic silver gradient that fades in from a blur while its
    letter-spacing settles, above an indeterminate loading indicator near
    the bottom of the screen. The wordmark introduction plays once; the
    settled wordmark and the continuously sliding indicator remain until
    the graphical environment takes over.

    The introduction is a pre-rendered frame sequence (wordmark/*.png,
    30 fps, tightly cropped, transparent); the loading indicator is drawn
    natively: the track and sweep images move with the original CSS easing
    (cubic-bezier(.45,0,.2,1)), baked into the table below because the
    script language has no bezier solver. The overflow the HTML hides with
    overflow:hidden is reproduced with two background-colored cover
    sprites. Everything scales from the 1920x1080 design by the display
    height.

    The password dialog of an encrypted boot is kept, with the same
    behaviour as the classic script themes.

    Copyright (C) 2026 The Titanium Project.
    Adapted from the Cutefish boot theme, which is
    Copyright (C) 2016 Uri Herrera <uri_herrera@nitrux.in>
    Copyright (C) 2013 Frederic Gaudet <fred.linuxmint@gmail.com>
    and licensed under the GNU General Public License, version 2 or later.

    This program is free software; you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation; either version 2, or (at your option)
    any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.
*/

# ------------------------------------------- design constants (1920x1080)

design_width = 1920;
design_height = 1080;

word_delay = %(word_delay).2f;         # the introduction starts
word_frames = %(word_frames)d;         # at 30 fps
word_frame_time = %(word_frame_time).5f;

bar_delay = %(bar_delay).2f;           # the indicator fades in
fade_duration = %(fade_duration).2f;
slide_duration = %(slide_duration).2f;

bar_width = %(bar_width).1f;
bar_height = %(bar_height).1f;
bar_bottom = %(bar_bottom).1f;
sweep_width = %(sweep_width).1f;

background_r = %(bg_r).5f;
background_g = %(bg_g).5f;
background_b = %(bg_b).5f;

# ------------------------------------------- helpers (the language has no Math.Min or Math.Max)

fun clamp (value, low, high)
{
  if (value < low) return low;
  if (value > high) return high;
  return value;
}

# A baked cubic-bezier easing table with ease_n samples, sampled linearly
# in time; table[i] is the eased progress at i/(ease_n-1). Interpolation
# between two samples is linear, which a 65-sample table of these curves
# makes indistinguishable from the exact solution.
ease_n = %(ease_n)d;
ease_fade = %(ease_fade_table)s;
ease_slide = %(ease_slide_table)s;

fun table_lookup (table, t)
{
  t = clamp (t, 0, 1);
  x = t * (ease_n - 1);
  i = Math.Int (x);
  if (i >= ease_n - 1) return table[ease_n - 1];
  return table[i] + (table[i + 1] - table[i]) * (x - i);
}

# ------------------------------------------- stage

Window.SetBackgroundTopColor (background_r, background_g, background_b);
Window.SetBackgroundBottomColor (background_r, background_g, background_b);

screen_width = Window.GetWidth ();
screen_height = Window.GetHeight ();
scale = screen_height / design_height;

# ------------------------------------------- the wordmark

word_sprite = Sprite ();
word_sprite.SetPosition (0, 0, 10);
word_sprite.SetOpacity (0);

word_frame_w = %(word_w)d;
word_frame_h = %(word_h)d;
word_scaled_w = word_frame_w * scale;
word_scaled_h = word_frame_h * scale;
word_x = (screen_width - word_scaled_w) / 2;
word_y = (screen_height - word_scaled_h) / 2;

word_current = -1;
word_image_cache = [];

fun word_frame_image (index)
{
  cached = word_image_cache[index];
  if (cached) return cached;
  image = Image ("wordmark/word-" + index + ".png").Scale (word_scaled_w, word_scaled_h);
  word_image_cache[index] = image;
  return image;
}

# ------------------------------------------- the loading indicator

track_image = Image ("track.png").Scale (bar_width * scale, bar_height * scale);
sweep_image = Image ("sweep.png").Scale (sweep_width * scale, bar_height * scale);
cover_image = Image ("cover.png");

track_sprite = Sprite (track_image);
sweep_sprite = Sprite (sweep_image);
cover_left = Sprite (cover_image);
cover_right = Sprite (cover_image);

bar_x = (screen_width - bar_width * scale) / 2;
bar_y = screen_height - bar_bottom * scale - bar_height * scale;

track_sprite.SetPosition (bar_x, bar_y, 1);
sweep_sprite.SetPosition (bar_x, bar_y, 2);
cover_left.SetImage (cover_image.Scale (sweep_width * scale + 12 * scale, bar_height * scale + 4 * scale));
cover_left.SetPosition (bar_x - sweep_width * scale - 12 * scale, bar_y - 2 * scale, 3);
cover_right.SetImage (cover_image.Scale (sweep_width * scale + 12 * scale, bar_height * scale + 4 * scale));
cover_right.SetPosition (bar_x + bar_width * scale, bar_y - 2 * scale, 3);

track_sprite.SetOpacity (0);
sweep_sprite.SetOpacity (0);
cover_left.SetOpacity (0);
cover_right.SetOpacity (0);

# The sweep travels from fully left of the track to fully right of it,
# exactly the HTML's translateX(-100%%) to translateX(250%%) of the 40%%
# wide segment: its left edge goes from -sweep_width to +bar_width.
fun sweep_left (slide_t)
{
  p = table_lookup (ease_slide, slide_t / slide_duration);
  return -sweep_width + p * (bar_width + sweep_width);
}

# ------------------------------------------- the frame loop

Plymouth.SetRefreshRate (50);
ticks = 0;

fun refresh ()
{
  ticks = ticks + 1;
  time = ticks / 50.0;

  # The wordmark: nothing before its delay, the frame sequence through the
  # introduction, the settled frame for the rest of the boot.
  if (time >= word_delay)
    {
      frame = Math.Int ((time - word_delay) / word_frame_time);
      if (frame > word_frames - 1) frame = word_frames - 1;
      if (frame != word_current)
        {
          word_current = frame;
          word_sprite.SetImage (word_frame_image (frame));
        }
      word_sprite.SetOpacity (1);
    }

  # The indicator: fades in after its delay, then slides forever.
  if (time >= bar_delay)
    {
      fade = 1;
      if (time < bar_delay + fade_duration)
        fade = table_lookup (ease_fade, (time - bar_delay) / fade_duration);
      track_sprite.SetOpacity (fade);
      sweep_sprite.SetOpacity (fade);
      cover_left.SetOpacity (fade);
      cover_right.SetOpacity (fade);

      slide_t = time - bar_delay;
      slide_t = slide_t - Math.Int (slide_t / slide_duration) * slide_duration;
      sweep_sprite.SetX (bar_x + sweep_left (slide_t) * scale);
    }
}

Plymouth.SetRefreshFunction (refresh);

# ------------------------------------------- dialogue (an encrypted boot's password prompt)

status = "normal";

fun dialog_setup ()
{
  local.box;
  local.lock;
  local.entry;

  box.image = Image ("box.png");
  lock.image = Image ("lock.png");
  entry.image = Image ("entry.png");

  box.sprite = Sprite (box.image);
  box.x = Window.GetWidth () / 2 - box.image.GetWidth () / 2;
  box.y = Window.GetHeight () / 2 - box.image.GetHeight () / 2;
  box.z = 10000;
  box.sprite.SetPosition (box.x, box.y, box.z);

  lock.sprite = Sprite (lock.image);
  lock.x = box.x + box.image.GetWidth () / 2 - (lock.image.GetWidth () + entry.image.GetWidth ()) / 2;
  lock.y = box.y + box.image.GetHeight () / 2 - lock.image.GetHeight () / 2;
  lock.z = box.z + 1;
  lock.sprite.SetPosition (lock.x, lock.y, lock.z);

  entry.sprite = Sprite (entry.image);
  entry.x = lock.x + lock.image.GetWidth ();
  entry.y = box.y + box.image.GetHeight () / 2 - entry.image.GetHeight () / 2;
  entry.z = box.z + 1;
  entry.sprite.SetPosition (entry.x, entry.y, entry.z);

  global.dialog.box = box;
  global.dialog.lock = lock;
  global.dialog.entry = entry;
  global.dialog.bullet_image = Image ("bullet.png");
  dialog_opacity (1);
}

fun dialog_opacity (opacity)
{
  dialog.box.sprite.SetOpacity (opacity);
  dialog.lock.sprite.SetOpacity (opacity);
  dialog.entry.sprite.SetOpacity (opacity);
  for (index = 0; dialog.bullet[index]; index++)
    {
      dialog.bullet[index].sprite.SetOpacity (opacity);
    }
}

fun display_normal_callback ()
{
  global.status = "normal";
  if (global.dialog)
    dialog_opacity (0);
}

fun display_password_callback (prompt, bullets)
{
  global.status = "password";
  if (!global.dialog)
    dialog_setup ();
  else
    dialog_opacity (1);
  for (index = 0; dialog.bullet[index] || index < bullets; index++)
    {
      if (!dialog.bullet[index])
        {
          dialog.bullet[index].sprite = Sprite (dialog.bullet_image);
          dialog.bullet[index].x = dialog.entry.x + index * dialog.bullet_image.GetWidth ();
          dialog.bullet[index].y = dialog.entry.y + dialog.entry.image.GetHeight () / 2 - dialog.bullet_image.GetHeight () / 2;
          dialog.bullet[index].z = dialog.entry.z + 1;
          dialog.bullet[index].sprite.SetPosition (dialog.bullet[index].x, dialog.bullet[index].y, dialog.bullet[index].z);
        }
      if (index < bullets)
        dialog.bullet[index].sprite.SetOpacity (1);
      else
        dialog.bullet[index].sprite.SetOpacity (0);
    }
}

Plymouth.SetDisplayNormalFunction (display_normal_callback);
Plymouth.SetDisplayPasswordFunction (display_password_callback);

# ------------------------------------------- messages

message_sprite = Sprite ();
message_sprite.SetPosition (10, 10, 10000);

fun message_callback (text)
{
  my_image = Image.Text (text, 1, 1, 1);
  message_sprite.SetImage (my_image);
}

Plymouth.SetMessageFunction (message_callback);
'''


def fmt_table(values):
    return "[" + ", ".join("%.4f" % v for v in values) + "]"


def generate_script(path, word_box, n_frames):
    ease_n = 65
    fade = [cubic_bezier(*E_FADE)(i / (ease_n - 1)) for i in range(ease_n)]
    slide = [cubic_bezier(*E_SLIDE)(i / (ease_n - 1)) for i in range(ease_n)]
    values = dict(
        word_delay=WORD_DELAY,
        word_frames=n_frames,
        word_frame_time=1.0 / FPS,
        bar_delay=BAR_DELAY,
        fade_duration=FADE_DUR,
        slide_duration=SLIDE_DUR,
        bar_width=BAR_W,
        bar_height=BAR_H,
        bar_bottom=BAR_BOTTOM,
        sweep_width=SWEEP_W,
        bg_r=BG[0] / 255.0, bg_g=BG[1] / 255.0, bg_b=BG[2] / 255.0,
        word_w=word_box[2] - word_box[0],
        word_h=word_box[3] - word_box[1],
        ease_n=ease_n,
        ease_fade_table=fmt_table(fade),
        ease_slide_table=fmt_table(slide),
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(SCRIPT_TEMPLATE % values)
    print("  wrote", os.path.relpath(path, ROOT))


def main():
    theme = os.path.join(ROOT, "titanium-logo")
    print("wordmark frames:")
    box, n = generate_wordmark_frames(os.path.join(theme, "wordmark"))
    print("bar assets:")
    generate_bar_assets(theme)
    print("dialog assets:")
    generate_dialog_assets(theme)
    print("grub theme:")
    generate_grub_assets(os.path.join(ROOT, "grub", "titanium"))
    print("script:")
    generate_script(os.path.join(theme, "titanium-logo.script"), box, n)


if __name__ == "__main__":
    main()
