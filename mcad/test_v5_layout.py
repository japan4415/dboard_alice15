"""Regression checks for the approved ver.5 thumb positions and ANSI keycap donors."""

import json
import math
import unittest
from collections import Counter
from pathlib import Path

from build123d import Box, Location
from generate_cad import battery_lead_gauge, edge_frame

ROOT = Path(__file__).resolve().parents[1]
PITCH = 19.05


class LayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = json.loads((ROOT / "spec/dboard_alice15.verified.json").read_text())
        cls.spec = spec
        cls.keys = {k["ref"]: k for k in spec["keys"]}

    def test_space_and_fn_anchors(self):
        # From ver.4 centres, advance along each key's own axis, in U.
        for ref, x, y, angle, shift, width in [
            ("SW5", 108.70, 29.05, -15, (2.75 - 2.25) / 2, 2.25),
            ("SW23", 71.95, 38.85, -15, 0.5, 1.25),
            ("SW6", 170.15, 29.08, 15, 0, 2.75),
            ("SW64", 298.73, 63.06, 0, (1.25 - 1.75) / 2, 1.25),
            ("SW55", 13.41, 63.09, 0, 0, 2),
        ]:
            with self.subTest(ref=ref):
                k = self.keys[ref]
                self.assertEqual((k["angle_deg"], k["u"]), (angle, width))
                a = math.radians(angle)
                self.assertAlmostEqual(k["x_mm"], x + PITCH * shift * math.cos(a), delta=0.001)
                self.assertAlmostEqual(k["y_mm"], y + PITCH * shift * math.sin(a), delta=0.001)

    def test_right_fn_is_adjacent_to_right_shift(self):
        shift, fn = self.keys["SW58"], self.keys["SW64"]
        self.assertEqual((shift["angle_deg"], fn["angle_deg"]), (0, 0))
        self.assertAlmostEqual(shift["y_mm"], fn["y_mm"], delta=0.02)
        # Adjacent keys are half the sum of their nominal widths apart.
        spacing = PITCH * (shift["u"] + fn["u"]) / 2
        self.assertAlmostEqual(fn["x_mm"] - shift["x_mm"], spacing, delta=0.05)

    def test_leads_reach_both_ends_and_pass_under_plate(self):
        outline = [(p["x_mm"], p["y_mm"]) for p in self.spec["board_outline"]]
        comps = {c["ref"]: c for c in self.spec["components"]}
        cs = self.spec["case_spec_mm"]
        z = cs["under_pcb_cavity"]
        gauge = battery_lead_gauge(edge_frame(outline, 8, 0.5), comps["BAT1"], comps["J2"],
                                   z, z + cs["pcb_thickness"])
        # A blockage at either end or at the elbow under the plate must be detected.
        for point in [(95.9, 138.4, 4.1), (87.6, 129.0, 9.35), (96.6, 130.3, 10.4)]:
            with self.subTest(point=point):
                probe = Box(0.1, 0.1, 0.1).moved(Location(point))
                self.assertAlmostEqual((gauge & probe).volume, probe.volume)

    def test_ansi_104_with_shared_shift_and_bottom_profile(self):
        # Vial stores physical rows and matrix addresses, including any width override.
        # Each row lists a distinct subset of ANSI 104 caps, left to right on this board.
        rows = [
            [1] * 14 + [2],  # Esc, grave, 1..0, minus, equals, Backspace
            [1.5] + [1] * 12 + [1.5],  # Tab through backslash
            [1.75] + [1] * 11 + [2.25],  # centred Caps through Enter
            [2] + [1] * 12 + [1.25],  # Num0, Z../ with Num1 as second B, Num2, RCtrl
            [1.25] * 3 + [2.25, 2.75, 1.25] + [1] * 3,  # both Shifts for Space
        ]
        vial = json.loads((ROOT / "firmware/rmk/vial.json").read_text())
        caps = {f"{k['row']},{k['col']}": k["u"] for k in self.keys.values()}
        used = []
        actual = []
        for row in vial["layouts"]["keymap"]:
            widths = []
            width = 1
            for item in row:
                if isinstance(item, dict):
                    width = item["w"]
                    continue
                self.assertEqual(width, caps[item], item)
                widths.append(width)
                used.append(item)
                width = 1
            actual.append(widths)
        self.assertCountEqual(used, caps.keys())
        self.assertEqual(actual, rows)
        self.assertEqual(Counter(caps.values()), {1: 52, 1.25: 5, 1.5: 2, 1.75: 1, 2: 2, 2.25: 2, 2.75: 1})
