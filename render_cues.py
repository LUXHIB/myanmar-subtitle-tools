#!/usr/bin/env python3
"""Render SRT cues as full-frame transparent PNG overlays.

Myanmar text needs proper shaping (libraqm/HarfBuzz). Latin runs are drawn
with a Latin font because many Myanmar fonts lack Latin glyphs.
"""
import argparse, os, re, sys, unicodedata
from PIL import Image, ImageDraw, ImageFont, features

def parse_srt(path):
    with open(path, encoding="utf-8-sig") as f:
        text = f.read().strip()
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        timing = next((l for l in lines if "-->" in l), None)
        if not timing:
            continue
        body = lines[lines.index(timing) + 1:]
        cues.append("\n".join(body).strip())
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

def line_width(draw, text, font_my, font_la):
    return sum(
        draw.textlength(run, font=font_my if is_my else font_la)
        for is_my, run in script_runs(text)
    )

def _clusters(text):
    """Yield simple grapheme-like clusters, keeping combining marks attached."""
    cluster = ""
    for ch in text:
        if cluster and not unicodedata.combining(ch) and ch != "\u200d" \
                and not cluster.endswith("\u200d"):
            yield cluster
            cluster = ch
        else:
            cluster += ch
    if cluster:
        yield cluster

def _split_long_word(draw, word, max_width, font_my, font_la):
    parts, current = [], ""
    for cluster in _clusters(word):
        candidate = current + cluster
        if current and line_width(draw, candidate, font_my, font_la) > max_width:
            parts.append(current)
            current = cluster
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts or [""]

def wrap_text(draw, text, max_width, font_my, font_la):
    """Wrap text to max_width without shrinking the font.

    Explicit SRT line breaks are preserved. Words are kept together where
    possible; a single word wider than the frame is split between character
    clusters so it cannot overflow the image.
    """
    if max_width <= 0:
        raise ValueError("max_width must be positive")
    wrapped = []
    for explicit_line in text.splitlines() or [""]:
        words = explicit_line.split()
        if not words:
            wrapped.append("")
            continue
        current = ""
        for word in words:
            pieces = [word]
            if line_width(draw, word, font_my, font_la) > max_width:
                pieces = _split_long_word(draw, word, max_width, font_my, font_la)
            for piece in pieces:
                candidate = piece if not current else f"{current} {piece}"
                if current and line_width(draw, candidate, font_my, font_la) > max_width:
                    wrapped.append(current)
                    current = piece
                else:
                    current = candidate
        if current:
            wrapped.append(current)
    return wrapped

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
    ap.add_argument("--max-width-ratio", type=float, default=0.92,
                    help="maximum text width as a fraction of frame width")
    ap.add_argument("--line-spacing", type=float, default=1.35,
                    help="line height as a multiple of font size")
    args = ap.parse_args()
    if not 0 < args.max_width_ratio <= 1:
        ap.error("--max-width-ratio must be greater than 0 and at most 1")
    if args.line_spacing <= 0:
        ap.error("--line-spacing must be positive")
    if not features.check("raqm"):
        sys.exit("Pillow built without libraqm - Myanmar shaping will be wrong. "
                 "Install a Pillow wheel with raqm support.")
    font_my = ImageFont.truetype(args.font_myanmar, args.size)
    font_la = ImageFont.truetype(args.font_latin, args.size)
    os.makedirs(args.out, exist_ok=True)
    cues = parse_srt(args.srt)
    max_width = args.width * args.max_width_ratio
    line_height = args.size * args.line_spacing
    for i, text in enumerate(cues, 1):
        img = Image.new("RGBA", (args.width, args.height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        lines = wrap_text(draw, text, max_width, font_my, font_la)
        last_baseline = args.height * 0.92
        first_baseline = last_baseline - (len(lines) - 1) * line_height
        for offset, line in enumerate(lines):
            draw_line(draw, line, args.width / 2,
                      first_baseline + offset * line_height,
                      font_my, font_la, (255, 255, 255, 255), 2)
        img.save(os.path.join(args.out, f"cue_{i:04d}.png"))
    print(f"rendered {len(cues)} cues to {args.out}/")

if __name__ == "__main__":
    main()
