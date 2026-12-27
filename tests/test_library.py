"""Run with python -m unittest discover -s tests. All originals are disposable fixtures."""

import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import library


class Intake(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "media"
        self.root.mkdir()
        self.color = 0

    def still(self, name, **options):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        self.color += 1
        with Image.new("RGB", (18, 12), (self.color * 10, 12, 24)) as im:
            im.save(path, **options)
        return path

    def test_calendar_and_portable_manifest(self):
        self.still("2026-01-03_scene-01.png")
        self.still("2026/02/One.jpg")
        self.still("IMG-20260101-WA0007.PNG")
        self.still("Screenshot_20261104-142151.png")
        self.still("2026-07/日本語.PNG")
        plan, report = library.make_plan(self.root)
        items = plan["groups"][0]["items"]
        self.assertEqual([x["path"] for x in items],
                         ["IMG-20260101-WA0007.PNG", "2026-01-03_scene-01.png", "2026/02/One.jpg"])
        self.assertEqual(plan["year"], "2026")
        self.assertEqual(report["missing_months"], [3, 4, 5, 6, 8, 9, 10, 12])
        self.assertEqual(report["empty_groups"], [2, 3, 5])
        self.assertEqual(report["selected"], 5)
        self.assertEqual(json.loads(json.dumps(report)), report)
        self.assertNotIn("One.jpg", json.dumps(report))
        self.assertNotIn(str(self.root), json.dumps(plan))
        self.assertIsNone(library.validate(json.loads(json.dumps(plan)), self.root))

    def test_year_required_and_no_mtime_guess(self):
        self.still("2025-11/a.png")
        self.still("2026_01_01.png")
        self.still("undated.png")
        self.still("03/folder.png")
        plan, report = library.make_plan(self.root)
        self.assertEqual(report["years"], [2025, 2026])
        self.assertEqual(report["skipped"], {"ambiguous": 2, "undated": 2})
        self.assertIn("--year", " ".join(report["notes"]))
        with self.assertRaisesRegex(ValueError, "No usable"):
            library.validate(plan, self.root)
        plan, report = library.make_plan(self.root, 2026, layout="months")
        self.assertEqual(report["skipped"], {"other_year": 1, "undated": 1})
        self.assertEqual(report["selected"], 2)
        self.assertEqual(plan["groups"][2]["items"][0]["path"], "03/folder.png")
        library.validate(plan, self.root)

    def test_exif_date_and_rotation_without_metadata_export(self):
        exif = Image.Exif()
        exif[34665] = {36867: "2024:02:29 07:15:00"}
        exif[306] = "2026:03:17 13:15:00"
        exif[315] = "private owner"
        exif[274] = 6
        path = self.still("portrait.jpg", exif=exif)
        before = path.read_bytes()
        plan, report = library.make_plan(self.root, layout="seasons")
        self.assertEqual(plan["year"], "2024")
        self.assertEqual(report["selected"], 1)
        self.assertNotIn("private owner", json.dumps([plan, report]))
        with library.load_image(self.root, plan["groups"][0]["items"][0]) as image:
            self.assertEqual(image.size, (12, 18))
            self.assertEqual(image.mode, "RGB")
            self.assertFalse(image.info)
            self.assertFalse(image.getexif())
        self.assertEqual(before, path.read_bytes())

    def test_conflicts_and_invalid_dates_left_out(self):
        exif = Image.Exif()
        exif[36867] = "2026:02:01 11:15:00"
        self.still("2026-02-02.jpg", exif=exif)
        self.still("2025-01/2026-01-03.png")
        self.still("2025/2026-01-02.png")
        self.still("2026-02-29.png")
        self.still("2026-02-00.png")
        self.still("2026-13.png")
        self.still("2026-11/2026-11-03.png")
        plan, report = library.make_plan(self.root, layout="custom")
        self.assertEqual(report["skipped"], {"conflict": 3, "invalid_date": 3})
        self.assertEqual(report["selected"], 1)
        library.validate(plan, self.root)

    def test_chapters_keep_folder_order_and_first_identical_copy(self):
        self.still("10 – fin/shot.png")
        later = self.still("2 – start/shot10.png")
        self.still("2 – start/shot2.png")
        (self.root / "10 – fin/copy.png").write_bytes(later.read_bytes())
        plan, report = library.make_plan(self.root, mode="chapters", layout="custom")
        self.assertEqual(report["skipped"], {"duplicate": 1})
        self.assertEqual(report["missing_months"], [])
        self.assertEqual(len(plan["groups"]), 2)
        self.assertEqual(plan["groups"][0]["items"][0]["path"], "2 – start/shot2.png")
        self.assertEqual(plan["groups"][0]["items"][1]["path"], "2 – start/shot10.png")
        self.assertEqual(plan["year"], "")
        self.assertEqual(plan, library.make_plan(self.root, mode="chapters", layout="custom")[0])
        library.validate(plan, self.root)

    def test_unreadable_hidden_and_unsupported(self):
        self.still(".archive/2026-03.png")
        (self.root / "2026-01.heic").write_bytes(b"")
        (self.root / "2026-04.png").write_bytes(b"broken")
        _, report = library.make_plan(self.root)
        self.assertEqual(report["skipped"], {"hidden": 1, "unsupported": 1, "unreadable": 1})

    def test_edited_paths_are_checked_before_decoding(self):
        self.still("2026-01.png")
        plan, _ = library.make_plan(self.root)
        for path in ["../secret.jpg", "./2026-01.png", "/outside.png", r"C:\file.png",
                     "C:foo", "//server/x", r"folder\name.png", "name.png:stream", "foo//bar",
                     "NUL.jpg", "COM1.png", ".hidden/x.png", "x\x00.png", "missing.jpg", "", None]:
            with self.subTest(path=path), patch.object(library, "_read") as decode:
                item = plan["groups"][0]["items"][0]
                item["path"] = path
                with self.assertRaises(ValueError):
                    library.validate(plan, self.root)
                with self.assertRaises(ValueError):
                    library.load_image(self.root, item)
                decode.assert_not_called()

    def test_directory_link_cannot_escape(self):
        outside = self.root.parent / "external"
        outside.mkdir()
        (outside / "2026-02.png").write_bytes(self.still("2026-01.png").read_bytes())
        try:
            (self.root / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("Host does not allow symlinks")
            # Windows junctions work on systems without symlink privileges.
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", r"media\link", "external"],
                           cwd=self.root.parent, check=True, stdout=subprocess.DEVNULL)
        _, report = library.make_plan(self.root)
        self.assertEqual(report["skipped"], {"unsafe": 1})
        with self.assertRaisesRegex(ValueError, "no links"):
            library.load_image(self.root, {"path": "link/2026-02.png"})

    def test_fixed_chapters_and_limits(self):
        for i in range(13):
            self.still(f"{i:02}/scene.png")
        plan, report = library.make_plan(self.root, mode="chapters", theme="rose", year=2025)
        self.assertEqual([len(g["items"]) for g in plan["groups"]], [3, 2, 2, 2, 2, 2])
        self.assertEqual(report["selected"], 13)
        self.assertEqual(plan["year"], "2025")
        with self.assertRaisesRegex(ValueError, "12"):
            library.make_plan(self.root, layout="custom", mode="chapters")
        with patch.object(library, "MAX_PIXELS", 8):
            _, report = library.make_plan(self.root, mode="chapters")
            self.assertEqual(report["skipped"], {"oversize": 13})

    def test_malformed_edits_fail_closed(self):
        self.still("2026-04.png")
        plan, _ = library.make_plan(self.root)
        for change in ({"version": True}, {"groups": []}, {"theme": "unknown"}, {"layout": []},
                       {"subtitle": "line\nbreak"}, {"title": 3}, {"unknown": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                library.validate({**plan, **change}, self.root)
        for change in ({"focus": [True, 1]}, {"focus": [0.2, float("nan")]}, {"focus": [1.01, 0]},
                       {"focus": [1]}, {"time": 0}, {"size": 0}):
            edited = copy.deepcopy(plan)
            edited["groups"][1]["items"][0].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "Group 2, item 1"):
                library.validate(edited, self.root)

    def test_video_preflight_without_tools(self):
        (self.root / "clip.mov").touch()
        with patch.object(library.shutil, "which", return_value=None):
            _, report = library.make_plan(self.root)
        self.assertEqual(report["skipped"], {"tools": 1})
        self.assertIn("ffprobe", " ".join(report["notes"]))

    def test_video_interface_with_mocked_subprocesses(self):
        (self.root / "clip.mov").touch()
        frame = io.BytesIO()
        Image.new("RGB", (4, 4)).save(frame, "PNG")
        probe = json.dumps({"streams": [{"width": 4, "height": 4, "duration": "1.25"}],
                            "format": {"tags": {"com.apple.quicktime.creationdate":
                                                "2025-07-01T10:01:11+0200"}}}).encode()
        with patch.object(library, "_run", side_effect=[probe, frame.getvalue(), probe]) as run:
            plan, report = library.make_plan(self.root)
            self.assertEqual(report["year"], 2025)
            item = plan["groups"][3]["items"][0]
            self.assertEqual(item["time"], 0)
            for call in run.call_args_list:
                args = call.args[1]
                self.assertEqual(args[args.index("-protocol_whitelist") + 1], "file")
                self.assertEqual(args[args.index("-f") + 1], "mov")
            with self.assertRaisesRegex(ValueError, "inside the clip"):
                library.load_image(self.root, {**item, "time": 1.25})
            for t in (None, float("inf"), -0.5, 86401, False):
                with self.subTest(t=t), self.assertRaises(ValueError):
                    library.load_image(self.root, {**item, "time": t})


if __name__ == "__main__":
    unittest.main()
