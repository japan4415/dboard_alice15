"""The approved split translates the cases, never the switches within a half."""
import json
import unittest

from generate_cad import SPEC_PATH, make_offset_face, CORNER_FILLET_MM


class SplitLayoutTests(unittest.TestCase):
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
