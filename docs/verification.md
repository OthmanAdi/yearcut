# Release checks

The production example uses the included 30 illustrated photographs. They were generated for this project and assigned dates for the demonstrations. None is a personal photograph or a still from the reference.

| Delivery | Export | Decoded video | README GIF |
|---|---|---|---|
| Paper | 1080 × 1920, reference motion | 340 frames, 12.169 seconds | 360 × 640, 167 frames, 12.14 seconds |
| Rose | 1080 × 1080, gentle motion | 670 frames, 22.333 seconds | 400 × 400, 120 frames, 22.33 seconds |
| Ink | 1920 × 1080, gentle motion | 223 frames, 7.433 seconds | 576 × 324, 34 frames, 7.38 seconds |

The three MP4s were decoded with ffprobe. The illustrations in the README use Gifski at quality 82. GIF sampling and repeated-frame merging change displayed frame counts. Each loops from the last held sheet to the next opening. The complete GIFs decoded successfully. Opening, intermediate, landing and final frames were inspected. Use the local MP4 to evaluate original timing.

## Reproduce the checks

1. From the repository root run `python -B -m unittest discover -s tests`. The tests use temporary inputs and the included album. They cover date choice, duplicate content, missing months, path checks, new destinations, shot order, cropping, stepped timing and layout changes.
2. Run the [portrait command](../README.md#make-a-recap) with the example album. Check `report.json`. With the original settings there should be 30 selected photos, six populated windows, 103 states, 340 encoded frames and no audio stream.
3. Watch the first group arrive. Check that the title over the photo disappears on landing and that the image stays still while later photos pass over it. Compare the last frame to the poster.
4. Reverse only the last group's item order in a copy of the plan. Render a new destination. The other five tiles should remain unchanged. The final image should change.
5. The [monthly and quarterly commands](recipes.md) exercise a different geometry and lower cut rate. If the date is wrong, correct the source copy or plan. Never rename private originals to satisfy the renderer.

The release was exercised on Windows with Python 3.14, Pillow 12.2 and FFmpeg 8.1.2. The real MP4 reader was also checked at an interior timestamp on all three example exports. Font fallback was exercised. macOS, Linux, every camera codec and every writing system have not been independently checked. No audio from the reference is included. The measurements describe a specific portrait source and cannot guarantee identical pixels with different photos.

A separate agent also used the packaged instructions on an undated three-chapter brief. The train, coastal view and fireworks ended the three requested groups. The odd final row is centered. This was an editable still check.
