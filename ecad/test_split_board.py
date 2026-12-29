"""Regression tests for independent boards and assembly lists."""
import json
import unittest
from collections import Counter

import sexpdata

from generate_jlcpcb import BUILD, assembly_parts
from verify_board import check_legend, check_smooth_track_joins, verify
from verify_footprints import child, children, field, load_footprints, project, read


class SplitBoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.libraries = load_footprints()

    def test_reject_exposed_kink_between_segments(self):
        # The original left row1 took a 0.125 mm detour between diagonals.
        board = read(project("left")[0])
        board.extend(sexpdata.loads("""
            ((segment (start 164.875 124) (end 163.875 125)
                      (width 0.2) (layer "F.Cu") (net 2))
             (segment (start 163.875 125) (end 163.875 125.125)
                      (width 0.2) (layer "F.Cu") (net 2)))
        """))
        with self.assertRaisesRegex(ValueError, "Sharp track join"):
            check_smooth_track_joins(board, allow_pad_ends=True)

    def test_independent_boards(self):
        for hand, count in (("left", 30), ("right", 35)):
            with self.subTest(hand=hand):
                path, source, build = project(hand)
                spec = json.loads(source.read_text())
                board = read(path)
                netlist = read(BUILD / f"{build}.net")
                verify(board, spec, netlist, self.libraries)
                with self.assertRaises(ValueError):
                    check_legend(board, "left" if hand == "right" else "right")
                parts = assembly_parts(board, spec)
                self.assertEqual(len(parts), count + 6)
                self.assertEqual(Counter(p.code for p in parts.values()), {
                    "C81598": count, "C14663": 1, "C5947": 1, "C15849": 1,
                    "C17209540": 1, "C54582899": 1, "C221841": 1,
                })
                for ref, angle in {"U1": 0, "U2": 270, "K1": 270, "J2": 0}.items():
                    self.assertEqual(parts[ref].rotation, angle)
                for key in spec["keys"]:
                    self.assertEqual(parts[key["diode"]].rotation, key["angle_deg"] % 360)

                # Detect a mostly empty layer even when a tiny connected
                # ground island technically passes the filled-polygon test.
                def area(polygon):
                    pts = children(child(polygon, "pts"), "xy")
                    return abs(sum(a[1]*b[2] - a[2]*b[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2

                pours = {}
                for zone in children(board, "zone"):
                    if field(zone, "net_name") == "gnd":
                        filled = sum(area(p) for p in children(zone, "filled_polygon"))
                        pours[field(zone, "layer")] = filled / area(child(zone, "polygon"))
                self.assertEqual(set(pours), {"F.Cu", "B.Cu"})
                self.assertGreater(min(pours.values()), 0.7)
