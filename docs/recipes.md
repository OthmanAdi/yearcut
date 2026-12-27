# Yearcut recipes and plan format

Use an absolute path or a path relative to the shell's working directory. Pick a fresh destination outside the album. Commands below run from the project root using an environment with the [dependencies](../requirements.txt) installed.

## Which files work?

Local JPEG, PNG, single-frame WebP and selected frames from MP4, MOV, M4V, WebM or MKV. Convert a copy of HEIC or a Live Photo to a supported file first. Preserve date information in the filename if the conversion strips metadata. An editing application can change a file's modification or container creation time. Yearcut does not treat either as the date the picture was taken.

By default the scanner uses capture metadata, calendar tokens such as `2026-03-19_garden.jpg`, or a year/month folder such as `2026/03/`. For a top-level `03/` folder, supply `--year 2026`. Inspect conflicts and undated items in the report. The initial year is inferred only when unambiguous. Names in the example album are fictional dates chosen to exercise every month.

A movie contributes a single still at the selected time. For three moments from a long clip, put three items with different times into the plan. The default time is zero. Preview the intended frames privately. The source audio is never copied.

## Recipes to give an agent

**“Make one square photo per month. Leave August blank if it’s missing.”** Use the slower motion for a month-by-month read. The last picture of each chapter stays on the page.

```sh
python scripts/yearcut.py make --media examples/album --out ../months --layout months --theme rose --shape square --pace gentle --title "twelve little things" --subtitle "one per month"
```

**“Give me a landscape recap in four seasons.”** These are calendar quarters. Give them local names in the plan if your seasons differ.

```sh
python scripts/yearcut.py make --media examples/album --out ../quarters --layout seasons --theme ink --shape landscape --pace gentle --title "four seasons" --subtitle "after hours"
```

**“My camera exports lost their dates. Keep my six folders in order.”** Use top-level folders prefixed with numbers such as `01-arrival` through `06-home`. Custom chapter mode maps each folder to one group and treats loose files as a separate group. Keep at most twelve. Add your own captions to the plan. For a simple sorted pile use `--mode chapters --layout contact`. In chapters mode an explicit year is a display label only.

```sh
python scripts/yearcut.py make --media ../trip --mode chapters --layout custom --out ../draft --poster-only
python scripts/yearcut.py render ../draft/plan.json --media ../trip --out ../finished --duration 15 --fps 30
```

## Edit the plan, keep the originals

Here is a complete one-group example. Save it as `trip.json` and use `render trip.json --media examples/album --out ../trip-cut` with the same Python entry point.

```json
{
  "version": 1,
  "layout": "custom",
  "theme": "paper",
  "title": "a little further",
  "subtitle": "by train",
  "year": "2026",
  "groups": [{
    "label": "spring",
    "short": "on the road",
    "items": [
      {"path": "2026-03-04_yellow.png", "focus": [0.5, 0.45]},
      {"path": "2026-04-14_train.png", "focus": [0.65, 0.5]}
    ]
  }]
}
```

- Each `path` is relative to the album with forward slashes. Use `focus` from 0 to 1 in x and y. The crop follows that point as far as the edges allow. Use `"time": 2.5` on a clip to select a frame near 2.5 seconds.
- Move the desired cover to the end of the group's `items` array. Clear `short` to hide its moving caption. Keep the permanent `label` short enough for the final tile. Long lines may be shortened. Check font coverage for your language and operating system.
- Keep six groups for `contact`, four for `seasons`, twelve for `months`, and one to twelve for `custom`. The list `[]` for a group's items preserves a blank space. No invented shots. Very large groups are sampled in order and the last picture is preserved.
- Use `--shape portrait|square|landscape`, `--pace reference|gentle`, `--fps` and `--duration` as export settings. Repeat them when revising a plan. The renderer rejects a pace that would lose a landing. For sound, explicitly supply `--audio ../permitted.wav`. Use only sound you have permission to use. It starts at zero, trims excess and pads a short track with silence.

## When something is missing

The command returns JSON. An exit code of 2 with `needs_input` means no usable selection was made. Check the report before changing the year or choosing chapters. A file may be skipped if hidden, linked outside the intended album, unreadable, unsupported, duplicated byte for byte or too large. Still and video frames are limited to 64 megapixels. The decoder uses a timeout per operation. Convert difficult sources to supported local copies first. Keep files offline and available during the run. Network mappings and automatic cloud sync are under the operating system's control.

A completed delivery has `poster.png`, `plan.json`, `timing.json` and `report.json`. A full export adds `yearcut.mp4`. Plans contain relative filenames. Share only the intended result. New output goes into a separate directory. If you have to rerun, choose a different name. The tool does not post, fetch remote media or remove source files.
