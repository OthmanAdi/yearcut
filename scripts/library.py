"""Read local originals and build Yearcut v1 manifests. Only the plan contains filenames."""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import shutil
import stat
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path

from PIL import Image, ImageOps

STILLS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
VIDEOS = {".mov": "mov", ".mp4": "mov", ".m4v": "mov", ".webm": "matroska", ".mkv": "matroska"}
LAYOUTS = {"contact": 6, "seasons": 4, "months": 12, "custom": 12}
THEMES = ("paper", "ink", "rose")
MONTHS = "january february march april may june july august september october november december".split()
SHORT = "jan feb mar apr may june july aug sept oct nov dec".split()
MAX_PIXELS = 64_000_000
TIMEOUT = 30
MAX_SEEK = 86_400

_HELP = {
    "unsafe": "Use ordinary local files inside the media folder, with portable names and no links.",
    "hidden": "Hidden entries and system folders are ignored.",
    "unsupported": "Use JPEG, PNG or static WebP, or MOV, MP4, M4V, WebM or MKV video.",
    "unreadable": "Check permissions and re-export damaged or undecodable media.",
    "oversize": "Export a copy at 64 megapixels or smaller.",
    "tools": "For video, put local ffmpeg and ffprobe executables on PATH.",
    "timeout": "A video operation exceeded 30 seconds. Try a shorter local copy.",
    "frame": "Choose a decodable frame inside the clip or export a still.",
    "undated": "Use YYYY-MM folders or YYYY-MM-DD filenames for undated shots, or choose chapters.",
    "invalid_date": "Check for invalid dates in names or capture metadata.",
    "conflict": "Resolve conflicting capture and path dates on a copy, or choose chapters.",
    "ambiguous": "Multiple years found. Specify --year or choose chapters.",
    "other_year": "Material outside the requested year was skipped.",
    "duplicate": "Only the first byte-identical copy in sequence is used.",
}


class _Skip(ValueError):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(_HELP[reason])


def _root(root):
    try:
        path = Path(root)
        if str(path).startswith(("//", "\\\\")):
            raise _Skip("unsafe")
        path = path.resolve(strict=True)
        if path.is_dir() and not str(path).startswith(("//", "\\\\")):
            return path
    except (OSError, RuntimeError, TypeError, ValueError):
        pass
    raise ValueError("Choose an existing, readable local media directory.")


def _portable(name):
    # Apply the same rules even when editing a plan on a different platform.
    return (name and not name.startswith(".") and not name.endswith((" ", "."))
            and not re.search(r'[\\/:*?"<>|\x00-\x1f\x7f\ud800-\udfff]', name)
            and not re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])",
                                 name.partition(".")[0].rstrip()))


def _mode(path):
    info = path.lstat()
    attrs = getattr(info, "st_file_attributes", 0)
    if stat.S_ISLNK(info.st_mode) or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise _Skip("unsafe")
    if attrs & stat.FILE_ATTRIBUTE_HIDDEN:
        raise _Skip("hidden")
    return info.st_mode


def _files(folder, skipped):
    try:
        children = list(folder.iterdir())
    except OSError:
        skipped["unreadable"] += 1
        return
    for child in children:
        try:
            if child.name.startswith(".") or child.name == "__MACOSX":
                raise _Skip("hidden")
            if not _portable(child.name):
                raise _Skip("unsafe")
            mode = _mode(child)
            if stat.S_ISDIR(mode):
                yield from _files(child, skipped)
            elif not stat.S_ISREG(mode):
                raise _Skip("unsafe")
            elif child.suffix.lower() not in STILLS | VIDEOS:
                raise _Skip("unsupported")
            else:
                yield child
        except _Skip as exc:
            skipped[exc.reason] += 1
        except OSError:
            skipped["unreadable"] += 1


def _number(value, limit):
    return type(value) in (float, int) and 0 <= value <= limit and math.isfinite(value)


def _resolve(root, item):
    if not isinstance(item, dict) or set(item) - {"path", "focus", "time"}:
        raise ValueError("Each item accepts path, focus and optional video time.")
    name = item.get("path")
    if not isinstance(name, str) or not all(_portable(part) for part in name.split("/")):
        raise _Skip("unsafe")
    focus = item.get("focus", [0.5, 0.5])
    if not isinstance(focus, list) or len(focus) != 2 or not all(_number(x, 1) for x in focus):
        raise ValueError("Use focus [x, y] with both coordinates between 0 and 1.")
    path = root
    try:
        for part in name.split("/"):
            path = path / part
            mode = _mode(path)
        if not stat.S_ISREG(mode) or not path.resolve(strict=True).is_relative_to(root):
            raise _Skip("unsafe")
    except (OSError, RuntimeError):
        raise ValueError("Media file missing or unreadable. Check path against the media root.") from None
    ext = path.suffix.lower()
    if ext not in STILLS | VIDEOS:
        raise _Skip("unsupported")
    if "time" in item and (ext not in VIDEOS or not _number(item["time"], MAX_SEEK)):
        raise ValueError("Use time only for videos, in seconds from 0 to 86400.")
    return path


def _run(tool, args):
    executable = shutil.which(tool + ".exe" if os.name == "nt" else tool)
    if not executable:
        raise _Skip("tools")
    try:
        return subprocess.run([executable, "-v", "error", *args], check=True, timeout=TIMEOUT,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL).stdout
    except subprocess.TimeoutExpired:
        raise _Skip("timeout") from None
    except subprocess.CalledProcessError:
        raise _Skip("unreadable") from None
    except OSError:
        raise _Skip("tools") from None


def _dimensions(width, height):
    if width <= 0 or height <= 0:
        raise _Skip("unreadable")
    if width * height > MAX_PIXELS:
        raise _Skip("oversize")


def _video(path, seconds):
    # Force a container demuxer. Never feed an autodetected playlist to FFmpeg.
    source = ["-protocol_whitelist", "file", "-f", VIDEOS[path.suffix.lower()], "-i", str(path)]
    tag = "com.apple.quicktime.creationdate"
    fields = f"stream=width,height,duration:format_tags={tag}"
    probe = json.loads(_run("ffprobe", ["-select_streams", "V:0", "-show_entries", fields,
                                        "-of", "json", *source]))
    stream = probe["streams"][0]
    _dimensions(stream["width"], stream["height"])
    if "duration" in stream and seconds >= float(stream["duration"]):
        raise _Skip("frame")
    frame = _run("ffmpeg", ["-ss", f"{seconds:.6f}", *source, "-map", "0:V:0", "-frames:v", "1",
                            "-an", "-sn", "-dn", "-map_metadata", "-1", "-f", "image2pipe",
                            "-c:v", "png", "pipe:1"])
    if not frame:
        raise _Skip("frame")
    # Container creation_time often records a transcode. Only use the camera tag.
    capture = probe.get("format", {}).get("tags", {}).get(tag)
    return io.BytesIO(frame), capture


def _read(path, seconds=0):
    ext = path.suffix.lower()
    try:
        source, capture = _video(path, seconds) if ext in VIDEOS else (path, None)
        with Image.open(source, formats=[STILLS.get(ext, "PNG")]) as im:
            _dimensions(*im.size)
            if getattr(im, "is_animated", False):
                raise _Skip("unsupported")
            if ext in STILLS:
                exif = im.getexif()
                capture = exif.get(36867) or exif.get_ifd(34665).get(36867)
            rgb = ImageOps.exif_transpose(im).convert("RGB")
            rgb.info.clear()
            return rgb, capture
    except _Skip:
        raise
    except Image.DecompressionBombError:
        raise _Skip("oversize") from None
    except (OSError, ValueError, TypeError, SyntaxError, IndexError, KeyError, OverflowError):
        raise _Skip("unreadable") from None


def load_image(root, item):
    """Return one detached, upright RGB still. Time is a seek in seconds, default 0."""
    path = _resolve(_root(root), item)
    return _read(path, item.get("time", 0))[0]


def _text(value):
    if not isinstance(value, str) or len(value) > 160 or re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", value):
        raise ValueError("Use single-line text up to 160 characters for titles and labels.")
    return value


def _style(layout, theme):
    if not isinstance(layout, str) or layout not in LAYOUTS or theme not in THEMES:
        raise ValueError("Choose contact, months, seasons or custom and paper, ink or rose.")


def validate(plan, root):
    """Check the complete v1 schema and decode each referenced shot, including video seeks."""
    root = _root(root)
    fields = {"version", "layout", "theme", "title", "subtitle", "year", "groups"}
    if (not isinstance(plan, dict) or set(plan) != fields
            or type(plan["version"]) is not int or plan["version"] != 1):
        raise ValueError("Expected a complete Yearcut v1 plan. Regenerate it and reapply edits.")
    layout = plan["layout"]
    _style(layout, plan["theme"])
    for key in ("title", "subtitle", "year"):
        _text(plan[key])
    groups = plan["groups"]
    if (not isinstance(groups, list) or not 1 <= len(groups) <= 12
            or (layout != "custom" and len(groups) != LAYOUTS[layout])):
        raise ValueError("Use 6 groups for contact, 4 for seasons, 12 for months or 1–12 for custom.")
    count = 0
    for i, group in enumerate(groups, 1):
        if (not isinstance(group, dict) or set(group) != {"label", "short", "items"}
                or not isinstance(group["items"], list)):
            raise ValueError(f"Group {i} requires label, short and an items list.")
        _text(group["label"])
        _text(group["short"])
        for j, item in enumerate(group["items"], 1):
            try:
                path = _resolve(root, item)
                _read(path, item.get("time", 0))[0].close()
            except ValueError as exc:
                raise ValueError(f"Group {i}, item {j}. {exc}") from None
            count += 1
    if not count:
        raise ValueError("No usable shots. Check the intake report and add media to at least one group.")


# Match common ISO names, Android screenshots and compact camera timestamps.
_DATE = re.compile(
    r"(?<!\d)(?P<year>[12]\d{3})(?:(?P<sep>[-_.])(?P<month>\d{2})"
    r"(?:(?P=sep)(?P<day>\d{2}))?|(?P<compact>\d{4})(?:\d{6})?)(?!\d)"
)


def _calendar_key(relative, capture, year):
    dates = []
    parts = (*relative.parts[:-1], relative.stem)
    for part in parts:
        for match in _DATE.finditer(part):
            compact = match["compact"]
            month = compact[:2] if compact else match["month"]
            day = compact[2:] if compact else match["day"]
            if day is not None and int(day) == 0:
                raise _Skip("invalid_date")
            dates.append((int(match["year"]), int(month), int(day or 0)))
    # YYYY/01/shot.jpg is explicit. A bare 01/ folder needs a user-supplied year.
    for i, folder in enumerate(parts[:-1]):
        if re.fullmatch(r"[0-9]{2}", folder):
            if i and re.fullmatch(r"[12][0-9]{3}", parts[i - 1]):
                dates.append((int(parts[i - 1]), int(folder), 0))
            elif i == 0 and year:
                dates.append((year, int(folder), 0))
    if capture:
        match = re.match(r"^(\d{4})[:-](\d{2})[:-](\d{2})(?:[ T]|$)", str(capture))
        if not match or match[3] == "00":
            raise _Skip("invalid_date")
        dates.append(tuple(map(int, match.groups())))
    if not dates:
        raise _Skip("undated")
    try:
        for y, m, d in dates:
            date(y, m, d or 1)
    except ValueError:
        raise _Skip("invalid_date") from None
    years = {y for y, _, _ in dates}
    years.update(int(p) for p in parts[:-1] if re.fullmatch(r"[12][0-9]{3}", p))
    if len(years) > 1 or len({m for _, m, _ in dates}) > 1 or len({d for _, _, d in dates if d}) > 1:
        raise _Skip("conflict")
    return max(dates)


def _group(index, count, calendar):
    if calendar:
        start = index * (12 // count)
        end = start + (12 // count) - 1
        label = " · ".join(MONTHS[start:end + 1])
        short = SHORT[start] if start == end else f"{SHORT[start]} - {SHORT[end]}"
    else:
        label = short = f"chapter {index + 1}"
    return {"label": label, "short": short, "items": []}


def _digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.digest()


def _order(entry):
    when, path = entry
    name = path.as_posix()
    natural = tuple(int(s) if s.isdecimal() else s for s in re.split(r"(\d+)", name.casefold()))
    return when, natural, name


def make_plan(root, year=None, layout="contact", theme="paper", mode="calendar",
              title=None, subtitle=None):
    """Build an editable v1 plan and a path-free report. Always inspect the report.

    Calendar mode leaves the plan empty when no single year is established.
    Chapters mode uses the year only as a display label. Custom chapters use
    top-level folders as groups, counting any loose files as one more group.
    """
    root = _root(root)
    _style(layout, theme)
    if mode not in ("calendar", "chapters"):
        raise ValueError("Choose calendar or chapters.")
    if year is not None and (type(year) is not int or not 1000 <= year <= 2999):
        raise ValueError("Use a four-digit year from 1000 to 2999.")
    calendar = mode == "calendar"
    plan = {"version": 1, "layout": layout, "theme": theme,
            "title": _text(title if title is not None else "a year in pieces"),
            "subtitle": _text(subtitle if subtitle is not None else "still here")}
    skipped = Counter()
    candidates = []
    for path in _files(root, skipped):
        relative = path.relative_to(root)
        try:
            image, capture = _read(path)
            image.close()
            when = _calendar_key(relative, capture, year) if calendar else None
            candidates.append((when, relative))
        except _Skip as exc:
            skipped[exc.reason] += 1

    years = sorted({when[0] for when, _ in candidates if when})
    if calendar and year is None and len(years) == 1:
        year = years[0]
    plan["year"] = str(year) if year else ""
    seen = set()
    selected = []
    for when, relative in sorted(candidates, key=_order):
        if when and when[0] != year:
            skipped["ambiguous" if year is None else "other_year"] += 1
            continue
        try:
            digest = _digest(root / relative)
        except OSError:
            skipped["unreadable"] += 1
            continue
        if digest in seen:
            skipped["duplicate"] += 1
            continue
        seen.add(digest)
        selected.append((when, relative))

    count = LAYOUTS[layout]
    by_folder = not calendar and layout == "custom"
    if by_folder:
        folders = list(dict.fromkeys(p.parts[0] if len(p.parts) > 1 else "" for _, p in selected))
        count = max(1, len(folders))
        if count > 12:
            raise ValueError("Custom chapters accept up to 12 top-level folders including loose files. "
                             "Regroup copies or choose another layout.")
    groups = plan["groups"] = [_group(i, count, calendar) for i in range(count)]
    months = set()
    for i, (when, relative) in enumerate(selected):
        if calendar:
            months.add(when[1])
            index = (when[1] - 1) * count // 12
        elif by_folder:
            index = folders.index(relative.parts[0] if len(relative.parts) > 1 else "")
        else:
            index = i * count // max(count, len(selected))
        item = {"path": relative.as_posix(), "focus": [0.5, 0.5]}
        if relative.suffix.lower() in VIDEOS:
            item["time"] = 0.0
        groups[index]["items"].append(item)
    notes = [_HELP[k] for k in sorted(skipped)]
    if not selected:
        notes.append("No usable shots. Add media and rescan before rendering.")
    return plan, {
        "mode": mode, "year": year, "years": years, "selected": len(selected),
        "skipped": dict(sorted(skipped.items())), "notes": notes,
        "missing_months": sorted(set(range(1, 13)) - months) if calendar else [],
        "empty_groups": [i for i, group in enumerate(groups, 1) if not group["items"]],
    }
