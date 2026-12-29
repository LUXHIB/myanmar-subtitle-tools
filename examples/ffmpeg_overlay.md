# Compositing cues with FFmpeg

Use one single-frame PNG input per cue with the `overlay` filter and
`enable='between(t,start,end)'`. Avoid the concat demuxer with image
durations for timed layers — it is not frame-exact. Avoid `-loop 1` on
large PNGs; it re-decodes the image every output frame.

```bash
ffmpeg -i input.mp4 -i cue_0001.png -filter_complex \
  "[0:v][1:v]overlay=0:0:enable='between(t,1.00,4.50)'[v]" \
  -map "[v]" -map 0:a -c:a copy output.mp4
```

For many cues, generate the filter graph programmatically.
