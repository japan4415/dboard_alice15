"""Regression tests using the routed board and the netlist built by verify_all.sh."""

import cmath
import json
import math
import unittest
from collections import defaultdict
from copy import deepcopy

import sexpdata
from verify_board import PCB, check_legend, verify
from verify_footprints import (
    ECAD,
    ROOT,
    check_edge_clearances,
    child,
    children,
    field,
    load_footprints,
    read,
)


class BoardChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = read(PCB)
        cls.spec = json.loads((ROOT / "spec/dboard_alice15.verified.json").read_text())
        cls.netlist = read(ECAD / "build/default.net")
        cls.libraries = load_footprints()

    def check_board(self, board):
        verify(board, self.spec, self.netlist, self.libraries)

    def test_routed_board(self):
        self.check_board(self.board)

    def test_front_labels(self):
        for fp in children(self.board, "footprint"):
            ref = next(p for p in children(fp, "property") if p[1] == "Reference")
            if ref[2].startswith("SW"):
                at = child(fp, "at")
                angle = at[3] if len(at) > 3 else 0
                self.assertEqual(child(ref, "at")[1:], [-0.65, -4.05, angle], ref[2])
                library = self.libraries[fp[1]]
                template = next(p for p in children(library, "property") if p[1] == "Reference")
                self.assertEqual(field(template, "layer"), "F.SilkS")
                self.assertFalse(children(template, "hide"))
                self.assertEqual(child(template, "at")[1:], [-0.65, -4.05, 0])
                self.assertEqual(child(template, "effects"), child(ref, "effects"))

    def test_reject_missing_or_duplicate_label(self):
        for name in ("USB-C", "GND"):
            label = next(g for g in children(self.board, "gr_text") if g[1] == name)
            for board in ([g for g in self.board if g is not label], [*self.board, label]):
                with self.subTest(name=name, size=len(board)), self.assertRaisesRegex(ValueError, name):
                    check_legend(board)

    def test_reject_back_hidden_and_mirrored_marks(self):
        for mark, error in [
            ('(gr_text "USB-C" (layer "B.SilkS"))', "B.SilkS"),
            ('(footprint "SW" (fp_line (layer "B.SilkS")))', "B.SilkS"),
            ('(footprint "SW" (pad "1" thru_hole circle (layers "*.Cu" "B.SilkS")))', "B.SilkS"),
            ('(zone (layers "F.SilkS" "B.SilkS"))', "B.SilkS"),
            ('(footprint "SW" (property "Reference" "SW1" (layer "F.SilkS") (hide yes)))', "SW1"),
            ('(gr_text "USB-C" (layer "F.SilkS") (effects (justify mirror)))', "Mirrored"),
            ('(gr_text_box "BAT" (layer "F.SilkS") (effects (justify mirror)))', "Mirrored"),
        ]:
            with self.subTest(mark=mark), self.assertRaisesRegex(ValueError, error):
                check_legend([sexpdata.loads(mark)])

    def test_smooth_track_joins(self):
        def point(item, tag):
            return complex(*child(item, tag)[1:])

        vias = {(field(v, "net"), point(v, "at")) for v in children(self.board, "via")}
        joins = defaultdict(list)
        arc_ends = set()
        for kind in ("segment", "arc"):
            for track in children(self.board, kind):
                layer, net = field(track, "layer"), field(track, "net")
                a, b = point(track, "start"), point(track, "end")
                for start, end in ((a, b), (b, a)):
                    if (net, start) in vias:
                        continue
                    tangent = end - start
                    if kind == "arc":
                        arc_ends.add((layer, net, start))
                        # Reflect the chord about the direction to the arc midpoint.
                        tangent = (point(track, "mid") - start) ** 2 / tangent
                    joins[layer, net, start].append(tangent)

        self.assertTrue(arc_ends)
        for key in arc_ends:
            self.assertEqual(len(joins[key]), 2, key)
        for key, directions in joins.items():
            if len(directions) == 2:  # Neither an endpoint nor a branch.
                a, b = directions
                error = abs(math.degrees(cmath.phase(-a / b)))
                self.assertLess(error, 0.05, key)

    def test_rear_usb_and_left_power_switch_clearance(self):
        refs = {
            field(comp, "ref"): field(comp, "footprint")
            for comp in children(child(self.netlist, "components"), "comp")
        }
        # Move each part outward until the closest land is 0.49 mm from its edge.
        for ref, axis, shift, edge in [
            ("U1", "y_mm", 2.17, "rear"),
            ("K1", "x_mm", -0.05, "left"),
        ]:
            with self.subTest(ref=ref):
                spec = deepcopy(self.spec)
                component = next(c for c in spec["components"] if c["ref"] == ref)
                component[axis] += shift
                with self.assertRaisesRegex(ValueError, f"{ref}: {edge} copper clearance 0.490"):
                    check_edge_clearances(spec, self.libraries, refs)

    def test_unexpected_internal_cutout(self):
        circle = sexpdata.loads(
            '(gr_circle (center 62 155) (end 63 155) (layer "Edge.Cuts"))'
        )
        with self.assertRaisesRegex(ValueError, "Edge.Cuts"):
            self.check_board([*self.board, circle])

    def test_outline_fillets(self):
        corners = self.spec["board_outline"]
        self.assertEqual(
            [p["pcb_radius_mm"] for p in corners],
            [2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 1.5, 2.5, 2.5, 1.5],
        )
        arcs = [a for a in children(self.board, "gr_arc") if field(a, "layer") == "Edge.Cuts"]
        self.assertEqual(len(arcs), len(corners))
        arc = arcs[0]
        changed = deepcopy(arc)
        child(changed, "mid")[1] += 0.1
        rest = [item for item in self.board if item is not arc]
        chord = [sexpdata.Symbol("gr_line"), child(arc, "start"), child(arc, "end"), child(arc, "layer")]
        for error, board in [
            ("gap", rest),
            ("duplicate", [*self.board, arc]),
            ("wrong bulge", [*rest, changed]),
            ("straight chord", [*rest, chord]),
        ]:
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, "Edge.Cuts"):
                self.check_board(board)

    def test_inner_copper_without_rf_protection(self):
        board = deepcopy(self.board)
        layers = child(board, "layers")
        layers.extend(sexpdata.loads('((4 "In1.Cu" power) (6 "In2.Cu" power))'))
        with self.assertRaisesRegex(ValueError, "stackup"):
            self.check_board(board)

    def test_unfilled_ground(self):
        board = deepcopy(self.board)
        zone = children(board, "zone")[0]
        zone[:] = [
            p for p in zone if not isinstance(p, list) or str(p[0]) != "filled_polygon"
        ]
        with self.assertRaisesRegex(ValueError, "Refill"):
            self.check_board(board)

    def test_declared_net_without_tracks(self):
        code = next(n[1] for n in children(self.board, "net") if n[2] == "spi_sck")
        board = [
            p
            for p in self.board
            if not (
                isinstance(p, list)
                and str(p[0]) in ("segment", "arc")
                and child(p, "net")[1] == code
            )
        ]
        with self.assertRaisesRegex(ValueError, "spi_sck"):
            self.check_board(board)

    def test_unused_output_rejects_leftover_copper(self):
        code = next(n[1] for n in children(self.board, "net") if n[2] == "q2")
        for kind in ("segment", "arc", "via", "zone"):
            with self.subTest(kind=kind):
                leftover = deepcopy(children(self.board, kind)[0])
                child(leftover, "net")[1] = code
                if kind == "zone":
                    child(leftover, "net_name")[1] = "q2"
                with self.assertRaisesRegex(ValueError, "Copper on isolated pins.*q2"):
                    self.check_board([*self.board, leftover])

    def test_small_part_envelope(self):
        spec = deepcopy(self.spec)
        next(p for p in spec["pcb_placements"] if p["ref"] == "C3")["width_mm"] = 2.4
        with self.assertRaisesRegex(ValueError, "C3.*outside Lean"):
            verify(self.board, spec, self.netlist, self.libraries)

    def test_duplicate_switch_land_on_wrong_net(self):
        board = deepcopy(self.board)
        switch = next(
            f
            for f in children(board, "footprint")
            if any(p[1:3] == ["Reference", "SW63"] for p in children(f, "property"))
        )
        pads = children(switch, "pad")
        wrong = child(next(p for p in pads if p[1] == "1"), "net")
        second = [p for p in pads if p[1] == "2"][1]
        child(second, "net")[1:] = wrong[1:]
        with self.assertRaisesRegex(ValueError, "SW63.2: unexpected net"):
            self.check_board(board)


if __name__ == "__main__":
    unittest.main()
