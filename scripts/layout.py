"""Time and paint a contact sheet. No media paths or decoders are needed here."""

import math
import sys
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont


_PORTRAIT = (1080, 1920)
_THEMES = {
    "paper": ("#dfdbcf", "#28241a"),
    "ink": ("#1a2024", "#f7efdc"),
    "rose": ("#f0d7d2", "#471e2a"),
}

# Portrait change points, in frames at 27.94 fps. The last entry of each
# row is the landing. The final arrangement holds for another 24 frames.
_RUNS = (
    (0, 3, 4, 10, 13, 17, 19, 22, 26, 28),
    (32, 35, 38, 42, 44, 47, 51, 53, 56, 60, 63, 65, 69, 72, 75, 78),
    (81, 84, 87, 90, 94, 96, 100, 103, 106, 109, 112, 115, 119, 121, 124),
    (128, 131, 134, 137, 140, 143, 147, 149, 152, 156, 159, 162, 165, 168,
     171, 174, 177, 180, 184),
    (187, 190, 192, 196, 201, 202, 205, 208, 211, 214, 217, 220, 224, 227,
     230, 233, 237, 239),
    (242, 245, 248, 251, 254, 258, 261, 264, 267, 270, 273, 276, 279, 283,
     286, 289, 291, 295, 298, 301, 304, 307, 311, 313, 316),
)


def _runs(count):
    if count == 6:
        return _RUNS
    # Keep the cadence, sharing the available cuts evenly across chapters.
    frames = sum(_RUNS, ())
    edges = [round(i * len(frames) / count) for i in range(count + 1)]
    return [frames[a:b] for a, b in zip(edges, edges[1:])]


@lru_cache(maxsize=64)
def _grid(count, size):
    """Return one 4:3 slot per group, including those without media."""
    w, h = size
    if count == 6 and w * 16 == h * 9:
        return tuple(
            tuple(round(v * w / 1080) for v in (x, y, 422, 316))
            for y in (422, 902, 1382) for x in (81, 577)
        )

    portrait = w / h < 0.8
    top, bottom = (0.22, 0.885) if portrait else (0.195, 0.93)
    span = h * (bottom - top)
    unit = min(size)
    gutter = 0.055 * unit
    # Maximize the area of each photo while favoring complete rows.
    candidates = []
    for cols in range(1, count + 1):
        rows = math.ceil(count / cols)
        width = min((0.85 * w - gutter * (cols - 1)) / cols,
                    (span - 0.075 * unit * (rows - 1)) * 4 / (3 * rows))
        score = width * (count / (cols * rows)) ** 0.5
        candidates.append((score, width, cols, rows))
    _, width, cols, rows = max(candidates)
    height = width * 0.75
    left = (w - cols * width - (cols - 1) * gutter) / 2
    gap = min((span - rows * height) / max(1, rows - 1), height * 0.55)
    y = top * h + (span - rows * height - (rows - 1) * gap) / 2
    # Center an incomplete final row. Empty dated slots still retain their places.
    def row_start(index):
        in_row = min(cols, count - (index // cols) * cols)
        return left + (cols - in_row) * (width + gutter) / 2

    return tuple(
        (round(row_start(i) + i % cols * (width + gutter)),
         round(y + i // cols * (height + gap)), round(width), round(height))
        for i in range(count)
    )


def _step(size, slot, fraction):
    w, h = size
    width = min(w, h * 4 / 3)
    height = width * 0.75
    opening = ((w - width) / 2, (h - height) / 2, width, height)
    return [round(a + (b - a) * fraction) for a, b in zip(opening, slot)]


def timeline(plan, duration=None):
    """Generate discrete cuts in portrait coordinates, starting at zero.

    Blank slots keep their labels and take no time. Repeated items still move
    in steps. Overfull groups sample both endpoints, including the held shot.
    """
    groups = plan["groups"]
    count = len(groups)
    if not 1 <= count <= 12:
        raise ValueError("Choose between 1 and 12 groups.")
    runs = _runs(count)
    states = []
    cursor = 0
    for i, (run, slot) in enumerate(zip(runs, _grid(count, _PORTRAIT))):
        items = len(groups[i]["items"])
        if not items:
            continue
        for j, frame in enumerate(run):
            step = j
            if count == 6 and i == 0 and j in (1, 2):
                step -= 1  # An extra full-width cut, then a skipped position.
            box = _step(_PORTRAIT, slot, step / (len(run) - 1))
            if items <= len(run):
                item = j * items // len(run)
            else:
                item = round(j * (items - 1) / (len(run) - 1))
            states.append(dict(t=cursor + frame - run[0], group=i, item=item,
                               box=box, landed=j == len(run) - 1))
        if i + 1 < count:
            cursor += runs[i + 1][0] - run[0]

    if not states:
        raise ValueError("Add at least one photo or video.")
    frames = states[-1]["t"] + 24
    if duration is None:
        duration = frames / 27.94
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Duration must be a positive finite number of seconds.")
    for state in states:
        state["t"] *= duration / frames
    return {"duration": float(duration), "states": states}


@lru_cache(maxsize=2)
def _face(mono):
    # Pillow searches the platform's installed font directories.
    if sys.platform == "win32":
        names = ("consola.ttf", "cour.ttf") if mono else ("segoeuil.ttf", "arial.ttf")
    elif sys.platform == "darwin":
        names = ("Menlo.ttc", "Monaco.ttf") if mono else ("Helvetica.ttc", "Arial.ttf")
    else:
        names = (("DejaVuSansMono.ttf", "LiberationMono-Regular.ttf") if mono else
                 ("Lato-Light.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"))
    for name in names:
        try:
            return ImageFont.truetype(name, 24).path
        except OSError:
            continue
    return None


@lru_cache(maxsize=128)
def _font(mono, pixels):
    face = _face(mono)
    if face:
        return ImageFont.truetype(face, pixels)
    return ImageFont.load_default(size=pixels)


def _fit(text, pixels, width, mono=True):
    """Fit a single line. Keep long edits readable by eliding the tail."""
    text = " ".join(str(text).split())
    pixels = max(1, round(pixels))
    font = _font(mono, pixels)
    length = font.getlength(text)
    if length > width:
        pixels = max(1, math.floor(pixels * max(0.65, width / length)))
        font = _font(mono, pixels)
        if font.getlength(text) > width:
            lo, hi = 0, len(text)
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if font.getlength(text[:mid] + "…") <= width:
                    lo = mid
                else:
                    hi = mid
            text = text[:lo].rstrip() + "…"
    return text, font


def _lettering(page, plan, slots, ink):
    draw = ImageDraw.Draw(page)
    w, h = page.size
    scale = min(page.size) / 1080
    # Match the character advance across local monospaced faces.
    em = scale * 100 / _font(True, 100).getlength("0")
    y = h * 0.13 if w / h < 0.8 else h * 0.044

    def line(value, x, top, size, width):
        if value:
            text, font = _fit(value, size * em, width)
            left, above, _, _ = font.getbbox(text)
            draw.text((round(x) - left, round(top) - above), text, ink, font)

    line(plan.get("title"), w * 0.077, y, 14.3, w * 0.59)
    line(plan.get("subtitle"), w * 0.686, y + 25 * scale, 14.3, w * 0.24)
    line(plan.get("year"), w * 0.393, y + 65 * scale, 14.3, w * 0.53)
    for group, (left, top, width, _) in zip(plan["groups"], slots):
        line(group["label"], left, top - 31 * scale, 12.6, width)


def _cover(source, size, focus):
    """Center a crop on a normalized subject position, clamped to the edges."""
    w, h = source.size
    scale = min(w / size[0], h / size[1])
    cw, ch = min(w, size[0] * scale), min(h, size[1] * scale)
    x = min(max(focus[0] * w - cw / 2, 0), w - cw)
    y = min(max(focus[1] * h - ch / 2, 0), h - ch)
    return source.resize(size, Image.Resampling.LANCZOS,
                         box=(x, y, min(w, x + cw), min(h, y + ch)), reducing_gap=3)


def _caption(photo, value):
    """Keep fine white type legible on snow and other light backgrounds."""
    w, h = photo.size
    text, font = _fit(value, w * 0.078, w * 0.9, mono=False)
    baseline = (w // 2, round(h / 2 + w / 30))
    radius = max(1, round(w / 300))
    left, top, right, bottom = font.getbbox(text, anchor="ms", stroke_width=4 * radius)
    shade = Image.new("L", (right - left, bottom - top))
    ImageDraw.Draw(shade).text((-left, -top), text, 175, font, anchor="ms",
                               stroke_width=radius)
    # A bright patch needs a stronger edge than an already dark photograph.
    x, y = baseline[0] + left, baseline[1] + top
    light = photo.crop((x, y, x + shade.width, y + shade.height)).convert("L")
    edge = Image.new("L", shade.size)
    edge.paste(shade.filter(ImageFilter.GaussianBlur(radius)), (0, 0), light)
    photo.paste("#100e0b", (x, y), edge)
    ImageDraw.Draw(photo).text(baseline, text, "white", font, anchor="ms")


def paint(plan, state, get_image, size=_PORTRAIT):
    """Composite one independent state, with earlier groups frozen in place."""
    size = tuple(size)
    groups = plan["groups"]
    slots = _grid(len(groups), size)
    paper, ink = _THEMES[plan["theme"]]
    page = Image.new("RGB", size, paper)
    _lettering(page, plan, slots, ink)
    current = state["group"]
    for i in range(current + 1):
        group = groups[i]
        if not group["items"]:
            continue
        moving = i == current and not state["landed"]
        item = state["item"] if i == current else len(group["items"]) - 1
        box = slots[i]
        if moving:
            # Recover the step from the portrait width so the same public
            # timeline drives a reflowed square or landscape contact sheet.
            target = _grid(len(groups), _PORTRAIT)[i][2]
            fraction = (1080 - state["box"][2]) / (1080 - target)
            box = state["box"] if size == _PORTRAIT else _step(size, box, fraction)
        x, y, width, height = box
        focus = group["items"][item].get("focus", (0.5, 0.5))
        photo = _cover(get_image(i, item), (width, height), focus)
        if moving and group.get("short"):
            _caption(photo, group["short"])
        page.paste(photo, (x, y))
    return page
