# Release checks

## The gallery in 1.0.1

The README uses 120 original AI-generated photographs with fictional dates. The starter folder still contains 30. The 90 additional pictures are used for the showcase only. The banner brings six batches of 20 pictures into the miniature contact sheet, leaving the lettering still. Each body GIF uses a different selection of 103 pictures.

| Loop | Photos | GIF size | Decoded frames | Length |
|---|---:|---|---:|---:|
| Masthead | 120 | 1248 × 416 | 131 | 11.67 s |
| Portrait | 103 | 360 × 640 | 113 | 9.75 s |
| Square | 103 | 400 × 400 | 119 | 10.25 s |
| Landscape | 103 | 576 × 324 | 111 | 9.58 s |

The three body animations use Yearcut’s layout and paint functions, with a different photograph at every step. The gallery holds each step for 1/12 second, pauses on landings and holds the last page for about 0.83 seconds. The extra photos fill the available steps. Normal exports keep their original timing. The banner is a separate halftone animation for this page.

Gifski encoded the PNG sequences. Repeated frames may merge in the GIF. Opening, intermediate, landing and final frames were inspected. The four loops decoded and all three final layouts matched the original posters before GIF compression. [Browse stills without animation](stills.md).

## Starter album exports

These measurements describe the original silent MP4 exports of the 30 included examples. You can reproduce the layouts and timing using the commands below.

| Delivery | Export | Decoded video |
|---|---|---|
| Paper | 1080 × 1920, reference motion | 340 frames, 12.169 seconds |
| Rose | 1080 × 1080, gentle motion | 670 frames, 22.333 seconds |
| Ink | 1920 × 1080, gentle motion | 223 frames, 7.433 seconds |

## Reproduce the checks

1. From the repository root run `python -B -m unittest discover -s tests`. The tests use temporary inputs and the included album. They cover date choice, duplicate content, missing months, path checks, new destinations, shot order, cropping, stepped timing and layout changes.
2. Run the [portrait command](../README.md#make-a-recap) with the example album. Check `report.json`. With the original settings there should be 30 selected photos, six populated windows, 103 states, 340 encoded frames and no audio stream.
3. Watch the first group arrive. Check that the title over the photo disappears on landing and that the image stays still while later photos pass over it. Compare the last frame to the poster.
4. Reverse only the last group's item order in a copy of the plan. Render a new destination. The other five tiles should remain unchanged. The final image should change.
5. The [monthly and quarterly commands](recipes.md) exercise a different geometry and lower cut rate. If the date is wrong, correct the source copy or plan. Never rename private originals to satisfy the renderer.

The release was exercised on Windows with Python 3.14, Pillow 12.2 and FFmpeg 8.1.2. The real MP4 reader was also checked at an interior timestamp on all three example exports. Font fallback was exercised. macOS, Linux, every camera codec and every writing system have not been independently checked. No audio from the reference is included. The measurements describe a specific portrait source and cannot guarantee identical pixels with different photos.

A separate agent also used the packaged instructions on an undated three-chapter brief. The train, coastal view and fireworks ended the three requested groups. The odd final row is centered. This was an editable still check.
