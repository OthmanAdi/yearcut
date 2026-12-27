import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import yearcut as yc  # noqa: E402


class Commands(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.root = ROOT / "examples" / "album"
        self.out = self.folder / "result"

    def arguments(self, *args):
        return yc.parser().parse_args(["make", "--media", str(self.root),
                                       "--out", str(self.out), "--poster-only", *args])

    def test_poster_and_revision(self):
        report = yc.build(self.arguments())
        self.assertEqual(report["states"], 103)
        self.assertEqual(report["planned_items_used"], 30)
        previous = (self.out / "poster.png").read_bytes()
        plan = json.loads((self.out / "plan.json").read_text("utf8"))
        plan["groups"][-1]["items"].reverse()
        edited = self.folder / "edit.json"
        yc.dump(edited, plan)
        other = self.folder / "v2"
        yc.build(yc.parser().parse_args(["render", str(edited), "--media", str(self.root),
                                         "--out", str(other), "--poster-only"]))
        self.assertEqual(previous, (self.out / "poster.png").read_bytes())
        with Image.open(self.out / "poster.png") as a, Image.open(other / "poster.png") as b:
            self.assertEqual(a.crop((0, 0, 1080, 1300)).tobytes(),
                             b.crop((0, 0, 1080, 1300)).tobytes())
            self.assertNotEqual(a.tobytes(), b.tobytes())

    def test_exact_schedule_and_gentle(self):
        plan, _ = yc.make_plan(self.root)
        steps = yc.quantize(yc.clock_for(plan, "reference", None), 27.94)
        self.assertEqual((len(steps), steps[-1]), (103, (102, 316, 340)))
        self.assertEqual(len(yc.clock_for(plan, "gentle", None)["states"]), 18)
        with self.assertRaises(ValueError):
            yc.clock_for(plan, "gentle", 1)
        with self.assertRaises(ValueError):
            yc.quantize(yc.clock_for(plan, "reference", None), 1)

    def test_preserve_work_and_forbid_nested_output(self):
        self.out.mkdir()
        with self.assertRaises(ValueError):
            yc.build(self.arguments())
        args = self.arguments()
        args.out = self.root / "nested"
        with self.assertRaises(ValueError):
            yc.build(args)

    def test_no_guessed_dates(self):
        args = self.arguments()
        args.media = self.folder / "undated"
        args.media.mkdir()
        Image.new("RGB", (20, 20), "red").save(args.media / "trip.png")
        result = yc.build(args)
        self.assertEqual(result["status"], "needs_input")
        self.assertFalse(self.out.exists())

    def test_center_short_final_row(self):
        import layout
        x, _, width, _ = layout._grid(3, (1080, 1080))[-1]
        self.assertAlmostEqual(x + width / 2, 540, delta=1)

    def test_malformed_input(self):
        with self.assertRaises(ValueError):
            yc.unique([("version", 1), ("version", 2)])
        for value in ("nan", "0", "61"):
            with self.assertRaises(ValueError):
                yc.build(self.arguments("--fps", value))


if __name__ == "__main__":
    unittest.main()
