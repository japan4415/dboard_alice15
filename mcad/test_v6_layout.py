"""The approved split translates the cases, never the switches within a half."""
import json
import unittest

from build123d import Box, Compound, Location

from generate_cad import SPEC_PATH, make_offset_face, CORNER_FILLET_MM, verify_pair_gaskets


class SplitLayoutTests(unittest.TestCase):
    def test_count_each_gasket_group_once_per_half(self):
        def half(hand, count):
            strips = [Box(1, 1, 1).moved(Location((2 * i, 0, 0))) for i in range(count)]
            for i, strip in enumerate(strips, 1):
                strip.label = f"Gaskets-{i}"
            group = Compound(children=strips, label="Gaskets-0")
            return Compound(children=[group], label=f"{hand}-0")

        verify_pair_gaskets(Compound(children=[half("left", 12), half("right", 12)]))
        for left, right in [(2, 2), (11, 13)]:
            with self.assertRaisesRegex(AssertionError, "Incomplete gasket"):
                verify_pair_gaskets(Compound(children=[half("left", left), half("right", right)]))

    def test_approved_split(self):
        base = json.loads(SPEC_PATH.read_text())
        retained, bounds = {}, []
        for side, count in (("left", 30), ("right", 35)):
            board = json.loads(SPEC_PATH.with_name(f"v6-{side}.verified.json").read_text())
            self.assertEqual(len(board["keys"]), count)
            self.assertEqual(board["case_spec_mm"], base["case_spec_mm"])
            self.assertEqual({c["ref"] for c in board["components"]}, {"U1", "U2", "K1", "BAT1", "J2"})
            for k in board["keys"]:
                self.assertEqual(k["x_mm"] < 142, side == "left")
                retained[k["ref"]] = dict(k, col=k["col"] + board["matrix"]["col_offset"])
            outline = [(p["x_mm"] + board["preview_x_mm"], p["y_mm"]) for p in board["board_outline"]]
            deck = make_offset_face(outline, board["case_spec_mm"]["wall_margin"], CORNER_FILLET_MM)
            bounds.append(deck.bounding_box())
        self.assertEqual(retained, {k["ref"]: k for k in base["keys"]})
        self.assertAlmostEqual(bounds[1].min.X - bounds[0].max.X, 60.0, places=5)
