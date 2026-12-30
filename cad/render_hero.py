#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the README GIF and the social card from the Blender renders.

    python3 cad/render_hero.py        # needs ffmpeg and Pillow

Render first: cad/render_blender.py writes renders/blender/orbit.mp4 and hero.png.
"""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renders")


def font(px, bold=False):
    for p, i in (("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0),
                 ("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), 0)):
        if os.path.exists(p):
            return ImageFont.truetype(p, px, index=i)
    return ImageFont.load_default()


def main():
    gif = os.path.join(OUT, "hero-orbit.gif")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(OUT, "blender", "orbit.mp4"), "-vf",
                    "fps=8,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=80[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=5", gif], check=True)
    print(f"wrote {gif} ({os.path.getsize(gif) // 1024} KB)")

    # social card: 1200x630, render on top, caption strip below
    im = Image.open(os.path.join(OUT, "blender", "hero.png")).convert("RGB")
    im = im.crop((0, 90, 1920, 1080)).resize((1200, 619), Image.LANCZOS)     # keep mast and tyres in frame
    card = Image.new("RGB", (1200, 630), (14, 17, 22))
    card.paste(im, (0, 0))
    d = ImageDraw.Draw(card)
    d.rectangle([0, 560, 1200, 630], fill=(14, 17, 22))
    title = "Autonomous Zero-Turn Retrofit"
    d.text((28, 596), title, font=font(30, True), fill=(63, 185, 80), anchor="lm")
    x = 28 + d.textlength(title, font=font(30, True)) + 14
    d.text((x, 598), "open-source ArduPilot kit for a 615 lb Gravely ZT X 52",
           font=font(20), fill=(175, 184, 193), anchor="lm")
    out = os.path.join(OUT, "social-card.png")
    card.save(out, optimize=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
