#!/usr/bin/env python3
"""Turn a private folder into an editable contact sheet and a local MP4."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess as sp
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

try:
    from library import make_plan, validate, load_image
    from layout import timeline, paint
except ModuleNotFoundError as e:
    if e.name == "PIL":
        sys.exit("Yearcut needs Pillow. See requirements.txt for the local dependency.")
    raise

SIZES = {"portrait": (1080, 1920), "square": (1080, 1080), "landscape": (1920, 1080)}
PACE = {"reference": 27.94, "gentle": 30.0}


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate key in the plan. Keep a single value for each field.")
        obj[key] = value
    return obj


def dump(path, obj):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def clock_for(plan, pace, duration):
    if duration is not None and not 1 <= duration <= 180:
        raise ValueError("Use a duration from 1 to 180 seconds.")
    clock = timeline(plan, duration)
    if pace == "gentle":
        # Retain the entrance, a midpoint, and landing. No rapid photo bursts.
        by_group = {}
        for state in clock["states"]:
            by_group.setdefault(state["group"], []).append(state)
        slow = []
        for run in by_group.values():
            slow += [run[0], run[len(run) // 2], run[-1]]
        clock["duration"] = duration or max(6, len(slow) * 0.62)
        if clock["duration"] < len(slow) * 0.5:
            raise ValueError("Gentle timing needs at least half a second per state. Increase the duration.")
        for n, state in enumerate(slow):
            state["t"] = clock["duration"] * n / len(slow)
        clock["states"] = slow
    return clock


def quantize(clock, fps):
    cuts = [round(s["t"] * fps) for s in clock["states"]]
    end = round(clock["duration"] * fps)
    if not cuts or end <= 0 or cuts[0] != 0:
        raise ValueError("Invalid timeline.")
    ranges = []
    for i, (start, stop) in enumerate(zip(cuts, cuts[1:] + [end])):
        if stop <= start:
            if clock["states"][i]["landed"]:
                raise ValueError("This duration loses a landing. Give the sequence more time.")
            continue
        ranges.append((i, start, stop))
    return ranges


def painter(plan, root, size):
    @lru_cache(maxsize=13)
    def get(group, index):
        im = load_image(root, plan["groups"][group]["items"][index])
        im.thumbnail((2048, 2048))
        return im
    return lambda state: paint(plan, state, get, size)


def capabilities():
    import PIL
    ready = {"pillow": PIL.__version__, "python": sys.version.split()[0]}
    for name in ("ffmpeg", "ffprobe"):
        ready[name] = bool(shutil.which(name))
    if ready["ffmpeg"]:
        result = sp.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, timeout=15)
        ready["libx264"] = b"libx264 " in result.stdout
        ready["aac"] = b" aac " in result.stdout
    return ready


def encode(folder, render, clock, size, fps, sound):
    schedule = quantize(clock, fps)
    count = schedule[-1][2]
    output = folder / "yearcut.mp4"
    raw = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pixel_format",
           "rgb24", "-video_size", f"{size[0]}x{size[1]}", "-framerate", str(fps), "-i", "pipe:0"]
    if sound:
        if sound.is_symlink() or not sound.is_file() or sound.suffix.lower() not in {
                ".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg"}:
            raise ValueError("Select an approved local audio file, such as a WAV or MP3.")
        raw += ["-protocol_whitelist", "file", "-format_whitelist", "wav,mp3,mov,flac,aac,ogg",
                "-i", str(sound.resolve()), "-map", "0:v:0", "-map", "1:a:0", "-af",
                f"apad,atrim=duration={count / fps:.8f}", "-c:a", "aac", "-b:a", "192k"]
    else:
        raw += ["-map", "0:v:0", "-an"]
    raw += ["-map_metadata", "-1", "-map_chapters", "-1", "-c:v", "libx264", "-threads", "4",
            "-crf", "17", "-preset", "veryfast", "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709",
            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-movflags", "+faststart", str(output)]
    with tempfile.TemporaryFile() as err:
        proc = sp.Popen(raw, stdin=sp.PIPE, stderr=err)
        try:
            with proc.stdin:
                for index, start, stop in schedule:
                    frame = render(clock["states"][index]).tobytes()
                    for _ in range(stop - start):
                        proc.stdin.write(frame)
            if proc.wait(timeout=120):
                raise BrokenPipeError
        except BaseException as exc:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            if isinstance(exc, BrokenPipeError):
                raise ValueError("FFmpeg failed. Check free space, H.264 and any audio input.") from exc
            raise
    probe = sp.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                    "stream=codec_type,width,height,nb_read_frames,duration", "-of", "json", str(output)],
                   capture_output=True, timeout=180, check=True)
    streams = json.loads(probe.stdout)["streams"]
    vids = [s for s in streams if s["codec_type"] == "video"]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    if (len(vids) != 1 or len(audio) != int(bool(sound)) or
            (vids[0]["width"], vids[0]["height"]) != size or
            int(vids[0]["nb_read_frames"]) != count or
            abs(float(vids[0]["duration"]) - count / fps) > 1 / fps or
            (audio and abs(float(audio[0]["duration"]) - count / fps) > 0.10)):
        raise ValueError("The decoded file does not match the requested export.")
    return {"frames": count, "fps": fps, "seconds": count / fps, "encoded_states": len(schedule),
            "audio_tracks": len(audio), "bytes": output.stat().st_size}


def build(args):
    if any(str(i).startswith(("//", chr(92)*2)) for i in [args.media, args.out, args.audio, getattr(args, "plan", None)] if i):
        raise ValueError("Choose local paths for your media, cut and destination.")
    root = args.media.resolve(strict=True)
    dest = args.out.resolve()
    if args.out.is_symlink() or dest.exists() or dest.is_relative_to(root):
        raise ValueError("Choose a new output folder outside the source folder. Existing work is preserved.")
    if args.command == "render":
        plan = json.loads(args.plan.read_text("utf-8-sig"), object_pairs_hook=unique)
        report = {"mode": "edited"}
    else:
        plan, report = make_plan(root, args.year, args.layout, args.theme, args.mode, args.title, args.subtitle)
        if not report["selected"]:
            return {"status": "needs_input", "intake": report,
                    "next": "Check the year and file dates, or choose --mode chapters for undated media."}
    validate(plan, root)
    clock = clock_for(plan, args.pace, args.duration)
    size = SIZES[args.shape]
    fps = args.fps if args.fps is not None else PACE[args.pace]
    if not math.isfinite(fps) or not 1 <= fps <= 60:
        raise ValueError("Use a frame rate from 1 to 60.")
    if args.poster_only and args.audio:
        raise ValueError("Remove --audio when making only a poster.")
    if not args.poster_only and not all(shutil.which(t) for t in ("ffmpeg", "ffprobe")):
        raise ValueError("Install FFmpeg and ffprobe or use --poster-only for photos.")
    drawn = {(s["group"], s["item"]) for s in clock["states"]}
    result = {"status": "poster" if args.poster_only else "rendered", "intake": report,
              "pace": args.pace, "size": list(size), "states": len(clock["states"]),
              "planned_items_used": len(drawn),
              "planned_items_unused": sum(len(g["items"]) for g in plan["groups"]) - len(drawn),
              "empty_groups": [i+1 for i,g in enumerate(plan["groups"]) if not g["items"]]}
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Stage beside the destination. An incomplete render must never look finished.
    with tempfile.TemporaryDirectory(prefix=".yearcut-", dir=dest.parent) as tmp:
        stage = Path(tmp) / "delivery"
        stage.mkdir()
        draw = painter(plan, root, size)
        draw(clock["states"][-1]).save(stage / "poster.png")
        dump(stage / "plan.json", plan)
        dump(stage / "timing.json", clock)
        if not args.poster_only:
            result["video"] = encode(stage, draw, clock, size, fps, args.audio)
        dump(stage / "report.json", result)
        if dest.exists() or dest.is_symlink():
            raise ValueError("Output appeared while rendering. Choose another destination.")
        stage.rename(dest)
    return result


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="check the local runtime and encoders")
    for action in ("make", "render"):
        cmd = commands.add_parser(action, help="build from a folder" if action=="make" else "use an edited plan")
        if action == "render":
            cmd.add_argument("plan", type=Path)
        else:
            cmd.add_argument("--year", type=int)
            cmd.add_argument("--mode", choices=["calendar", "chapters"], default="calendar")
            cmd.add_argument("--layout", choices=["contact", "seasons", "months", "custom"], default="contact")
            cmd.add_argument("--theme", choices=["paper", "rose", "ink"], default="paper")
            cmd.add_argument("--title")
            cmd.add_argument("--subtitle")
        cmd.add_argument("--media", type=Path, required=True)
        cmd.add_argument("--out", type=Path, required=True)
        cmd.add_argument("--shape", choices=list(SIZES), default="portrait")
        cmd.add_argument("--pace", choices=list(PACE), default="reference")
        cmd.add_argument("--duration", type=float)
        cmd.add_argument("--fps", type=float)
        cmd.add_argument("--audio", type=Path, help="a permitted local soundtrack, otherwise silent")
        cmd.add_argument("--poster-only", action="store_true", help="return the plan, poster and timing without encoding")
    return p


def main():
    args = parser().parse_args()
    try:
        data = capabilities() if args.command == "doctor" else build(args)
        print(json.dumps(data, ensure_ascii=True, indent=2, allow_nan=False))
        return 2 if data.get("status") == "needs_input" else 0
    except (ValueError, KeyError, TypeError, OSError, sp.SubprocessError) as e:
        print(json.dumps({"status": "error", "reason": str(e)}, ensure_ascii=True), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
