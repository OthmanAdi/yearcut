# How to make a shrinking photo grid

In Yearcut, each new photograph arrives a step closer to its final position. A short label rides on the moving frame. When the photograph lands, that label disappears and the image stays on the page. The next group starts over it. The result is a contact sheet you have watched being assembled.

[See the finished portrait](../assets/paper.png) · [Watch the moving example](../assets/paper.gif) · [Edit a plan](recipes.md)

## Six-window portrait timing

With all six groups filled, the default portrait runs for 340 frames at 27.94 fps. The animation has 103 steps. You can use as few as six photos because a single picture can move through several steps.

These timings apply when you leave the duration at its default.

| Window | Starts | Lands | States | Portrait destination at 1080 × 1920 |
|---|---:|---:|---:|---|
| Jan and Feb | 0.000 s | 1.002 s | 10 | 81, 422 |
| Mar and Apr | 1.145 s | 2.792 s | 16 | 577, 422 |
| May and Jun | 2.899 s | 4.438 s | 15 | 81, 902 |
| Jul and Aug | 4.581 s | 6.586 s | 19 | 577, 902 |
| Sep and Oct | 6.693 s | 8.554 s | 18 | 81, 1382 |
| Nov and Dec | 8.661 s | 11.310 s | 25 | 577, 1382 |

- The paper stays still. Its approximate color is `#DFDBCF` and the ink is `#28241A`. The top line, reply and year are staggered. The small permanent month labels are in place from the opening frame.
- Each moving crop starts at 0, 555 and measures 1080 × 810. It settles into a 422 × 316 tile. Straight edges and a single layer of light text make the cuts do most of the work. On bright photos the renderer adapts a thin edge to keep the words readable.
- Most cuts are about 107 ms apart. The first run repeats the opening size and skips a later step. The hold after the final landing lasts about 859 ms. See [the layout code](../scripts/layout.py) for all 103 change points. Yearcut uses fonts available on your system.

## Different stories

A two-month group can begin in a crowd, pass through a small detail and settle on a face. It works because you can still find the face after the next photo arrives. When all the ending shots are wide landscapes, try swapping one for a small object someone carried. Judge the final sheet as a single composition.

The quarter, twelve-month and custom grids redistribute the steps across groups. Landscape and square outputs adapt the grid, so their geometry differs from the portrait. The gentler pace keeps three stages per populated group. An empty group leaves a blank tile and consumes no time. A duration override scales time, and the final frame rate can merge nearby steps. The report lists how many states survived encoding.

If rapid transitions are uncomfortable, choose the [still version](../assets/paper.png). The gentler pace reduces the cut rate. It does not certify the result against a photosensitivity standard.
