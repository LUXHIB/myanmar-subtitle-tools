# myanmar-subtitle-tools

Render subtitle cues as **full-frame transparent PNG overlays** with correct Myanmar text shaping, ready to composite onto video with FFmpeg.

Burning Myanmar subtitles with generic subtitle renderers often breaks text shaping (stacked characters, kinzi, medials render incorrectly). This tool draws each cue with Pillow + libraqm (HarfBuzz shaping), splitting Latin runs into a Latin font because many Myanmar fonts have no Latin glyphs.

## Features

- Parses SRT files (UTF-8)
- One transparent PNG per cue, sized to the video frame
- Correct Myanmar shaping via libraqm
- Mixed Myanmar/Latin lines handled with per-script font runs on a shared baseline
- Long cues wrap instead of shrinking the font or overflowing the frame
- Explicit SRT line breaks are preserved

## Usage

```bash
pip install Pillow
python render_cues.py subtitles.srt --out cues/ --width 1920 --height 1080 \
    --font-myanmar /path/to/NotoSansMyanmar-Bold.ttf \
    --font-latin /path/to/NotoSans-Bold.ttf
```

Use `--max-width-ratio` to change the safe text width and `--line-spacing`
to adjust multi-line spacing.

Then composite with FFmpeg using per-cue overlays (see `examples/ffmpeg_overlay.md`).

## Sample

Try it with the bundled mixed Myanmar/Latin sample:

```bash
python render_cues.py examples/sample.srt --out cues/ \
    --width 1920 --height 1080 \
    --font-myanmar /path/to/NotoSansMyanmar-Bold.ttf \
    --font-latin /path/to/NotoSans-Bold.ttf
```

## License

MIT

## Preview

Cue 2 of the bundled sample, rendered as a transparent overlay and composited
on a dark background for visibility:

![Rendered preview of sample cue 2](examples/preview.png)

## Setup notes

Rendering requires a Pillow build with libraqm support (the script exits with
an explanatory error otherwise). The official Pillow wheels bundle libraqm;
verify your install with:

```bash
python -c "from PIL import features; print(features.check('raqm'))"
```

Unit tests run in CI on every push and pull request
(`.github/workflows/tests.yml`), and locally with:

```bash
python -m unittest discover -s tests -v
```
