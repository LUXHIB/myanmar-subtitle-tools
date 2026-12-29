#!/usr/bin/env python3
"""Render SRT cues as full-frame transparent PNG overlays.

Myanmar text needs proper shaping (libraqm/HarfBuzz). Latin runs are drawn
with a Latin font because many Myanmar fonts lack Latin glyphs.
"""
import argparse, os, re, sys
from PIL import Image, ImageDraw, ImageFont, features

def parse_srt(path):
    text = open(path, encoding="utf-8-sig").read().strip()
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l for l in block.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        timing = next((l for l in lines if "-->" in l), None)
        if not timing:
            continue
        body = lines[lines.index(timing) + 1:]
        cues.append(" ".join(body).strip())
    return cues

def script_runs(text):
    """Split text into (is_myanmar, run) segments."""
    runs, cur, cur_my = [], "", None
    for ch in text:
        is_my = "\u1000" <= ch <= "\u109f" or ch in "၊။"
        if cur_my is None or is_my == cur_my or ch == " ":
            cur += ch
            if ch != " ":
                cur_my = is_my
        else:
            runs.append((cur_my, cur)); cur, cur_my = ch, is_my
    if cur:
        runs.append((bool(cur_my), cur))
    return runs

def draw_line(draw, text, cx, y, font_my, font_la, fill, stroke):
    widths = []
    for is_my, run in script_runs(text):
        f = font_my if is_my else font_la
        widths.append(draw.textlength(run, font=f))
    x = cx - sum(widths) / 2
    for (is_my, run), w in zip(script_runs(text), widths):
        f = font_my if is_my else font_la
        draw.text((x, y), run, font=f, fill=fill, anchor="ls",
                  stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        x += w

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("srt")
    ap.add_argument("--out", default="cues")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--font-myanmar", required=True)
    ap.add_argument("--font-latin", required=True)
    ap.add_argument("--size", type=int, default=54)
    args = ap.parse_args()
    if not features.check("raqm"):
        sys.exit("Pillow built without libraqm - Myanmar shaping will be wrong. "
                 "Install a Pillow wheel with raqm support.")
    font_my = ImageFont.truetype(args.font_myanmar, args.size)
    font_la = ImageFont.truetype(args.font_latin, args.size)
    os.makedirs(args.out, exist_ok=True)
    cues = parse_srt(args.srt)
    for i, text in enumerate(cues, 1):
        img = Image.new("RGBA", (args.width, args.height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw_line(draw, text, args.width / 2, args.height * 0.92,
                  font_my, font_la, (255, 255, 255, 255), 2)
        img.save(os.path.join(args.out, f"cue_{i:04d}.png"))
    print(f"rendered {len(cues)} cues to {args.out}/")

if __name__ == "__main__":
    main()
