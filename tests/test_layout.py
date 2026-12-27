"""Layout checks with in-memory colors and no local media dependencies."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import layout


def plan_for(count=6, items=1):
    return {
        "layout": {4: "seasons", 6: "contact", 12: "months"}.get(count, "custom"),
        "theme": "paper", "title": "a year in pieces", "subtitle": "still here",
        "year": "2026",
        "groups": [
            {"label": f"chapter {i + 1}", "short": f"cut {i + 1}",
             "items": [{"path": f"{i}-{j}.png"} for j in range(items)]}
            for i in range(count)
        ],
    }


class Timing(unittest.TestCase):
    def test_six_runs_with_one_shot_each(self):
        clip = layout.timeline(plan_for())
        states = clip["states"]
        self.assertEqual(len(states), 103)
        self.assertTrue(all(s["item"] == 0 for s in states))
        self.assertAlmostEqual(clip["duration"], 340 / 27.94)
        self.assertAlmostEqual(clip["duration"] - states[-1]["t"], 24 / 27.94)
        self.assertEqual(states[0]["t"], 0)
        self.assertTrue(all(a["t"] < b["t"] for a, b in zip(states, states[1:])))
        self.assertEqual([s["box"][0] for s in states[:4]], [0, 0, 9, 27])
        runs = [[s for s in states if s["group"] == i] for i in range(6)]
        self.assertEqual([len(r) for r in runs], [10, 16, 15, 19, 18, 25])
        self.assertEqual([round(r[0]["t"] * 27.94) for r in runs],
                         [0, 32, 81, 128, 187, 242])
        self.assertEqual([round(r[-1]["t"] * 27.94) for r in runs],
                         [28, 78, 124, 184, 239, 316])
        for i, run in enumerate(runs):
            self.assertEqual(run[0]["box"], [0, 555, 1080, 810])
            self.assertFalse(any(s["landed"] for s in run[:-1]))
            self.assertTrue(run[-1]["landed"])
            self.assertEqual(run[-1]["box"], [81 + i % 2 * 496, 422 + i // 2 * 480,
                                               422, 316])

    def test_sparse_groups_overfull_groups_and_edited_duration(self):
        plan = plan_for(items=0)
        plan["groups"][1]["items"] = [{}] * 2
        plan["groups"][3]["items"] = [{}] * 100
        clip = layout.timeline(plan, 7.5)
        self.assertEqual(json.loads(json.dumps(clip)), clip)
        self.assertEqual(clip["duration"], 7.5)
        states = clip["states"]
        self.assertEqual(states[0]["t"], 0)
        self.assertEqual([s["group"] for s in states], [1] * 16 + [3] * 19)
        self.assertEqual([s["item"] for s in states[:16]], [0] * 8 + [1] * 8)
        self.assertEqual([s["item"] for s in states[16:]], [round(i * 99 / 18)
                                                             for i in range(19)])
        self.assertLess(states[-1]["t"], clip["duration"])
        self.assertAlmostEqual(states[16]["t"], 7.5 * (81 - 32) / (49 + 56 + 24))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            layout.timeline(plan_for(items=0))
        for duration in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                layout.timeline(plan_for(), duration)


class Rendering(unittest.TestCase):
    def test_landing_freezes_and_empty_slots_stay_empty(self):
        plan = plan_for(items=2)
        plan["groups"][1]["items"] = []
        states = layout.timeline(plan)["states"]
        requests = []

        def image(i, j):
            requests.append((i, j))
            return Image.new("RGB", (200, 150), (i, j, 100))

        first = layout.paint(plan, states[9], image)
        self.assertEqual(requests, [(0, 1)])
        requests.clear()
        poster = layout.paint(plan, states[-1], image)
        self.assertEqual(requests, [(0, 1), (2, 1), (3, 1), (4, 1), (5, 1)])
        self.assertEqual(first.crop((81, 422, 503, 738)).tobytes(),
                         poster.crop((81, 422, 503, 738)).tobytes())
        blank = poster.crop((577, 422, 999, 738))
        self.assertEqual(blank.getcolors(), [(422 * 316, (223, 219, 207))])
        self.assertGreater(len(first.crop((577, 390, 999, 422)).getcolors(512)), 1)

    def test_caption_contrast_and_no_source_mutation(self):
        plan = plan_for()
        states = layout.timeline(plan)["states"]
        for color in ("black", "white"):
            photo = Image.new("RGB", (1080, 810), color)
            frame = layout.paint(plan, states[0], lambda i, j: photo)
            low, high = frame.crop((200, 880, 880, 1040)).convert("L").getextrema()
            self.assertGreater(high - low, 80)
            self.assertEqual(len(photo.getcolors()), 1)
            landed = layout.paint(plan, states[9], lambda i, j: photo)
            self.assertEqual(len(landed.crop((81, 422, 503, 738)).getcolors()), 1)

    def test_focal_point_keeps_the_subject_in_both_orientations(self):
        plan = plan_for()
        state = layout.timeline(plan)["states"][9]
        for axis in (0, 1):
            size = (300, 60) if axis == 0 else (60, 300)
            source = Image.new("RGB", size, "green")
            source.paste("red", (0, 0, 60, 60))
            source.paste("blue", (size[0] - 60, size[1] - 60, *size))
            for position, expected in [(0, (255, 0, 0)), (0.5, (0, 128, 0)), (1, (0, 0, 255))]:
                focus = [0.5, 0.5]
                focus[axis] = position
                plan["groups"][0]["items"][0]["focus"] = focus
                page = layout.paint(plan, state, lambda i, j: source)
                self.assertEqual(page.getpixel((292, 580)), expected)

    def test_adaptive_grids_preserve_every_slot(self):
        for count in range(1, 13):
            plan = plan_for(count)
            states = layout.timeline(plan)["states"]
            self.assertEqual(sum(s["landed"] for s in states), count)
            for theme, size in [("paper", (270, 480)), ("rose", (300, 300)),
                                ("ink", (480, 270))]:
                with self.subTest(count=count, size=size):
                    plan["theme"] = theme
                    page = layout.paint(plan, states[-1],
                                        lambda i, j: Image.new("RGB", (16, 12), (i, 1, 2)), size)
                    self.assertEqual(page.mode, "RGB")
                    self.assertEqual(page.size, size)
                    for i, (x, y, w, h) in enumerate(layout._grid(count, size)):
                        self.assertLessEqual(abs(w * 3 - h * 4), 4)
                        self.assertEqual(page.crop((x, y, x + w, y + h)).getcolors(),
                                         [(w * h, (i, 1, 2))])

    def test_scalable_fallback_and_long_edits(self):
        plan = plan_for(12)
        plan["title"] = plan["groups"][0]["short"] = "März · " * 22
        layout._font.cache_clear()
        self.addCleanup(layout._font.cache_clear)
        with patch.object(layout, "_face", return_value=None):
            page = layout.paint(plan, layout.timeline(plan)["states"][0],
                                lambda i, j: Image.new("RGB", (32, 24)), (400, 400))
            self.assertGreater(page.crop((0, 0, 400, 54)).convert("L").getextrema()[1],
                               page.crop((0, 0, 400, 54)).convert("L").getextrema()[0])


if __name__ == "__main__":
    unittest.main()
