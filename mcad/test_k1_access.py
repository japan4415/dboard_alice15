"""Regression checks for the left-hand PCM12SMTR finger recess."""

import json
import math
import unittest
from dataclasses import replace

from build123d import Box, Location, Sphere
from generate_cad import SPEC_PATH, K1Access


class K1AccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = json.loads(SPEC_PATH.read_text())
        k1 = next(c for c in spec["components"] if c["ref"] == "K1")
        cs = spec["case_spec_mm"]
        cls.edge = min(p["x_mm"] for p in spec["board_outline"])
        cls.outer = cls.edge - cs["wall_margin"]
        cls.access = K1Access(
            k1["x_mm"], k1["y_mm"], cs["under_pcb_cavity"] + cs["pcb_thickness"],
            cs["gasket_max_travel"], cs["pwr_sw_finger_below_pcb"],
        )
        # Solid wall around the opening, without relying on the assembly generator.
        depth = cs["wall_margin"] - cs["pcb_clearance"]
        cls.inner = cls.edge - cs["pcb_clearance"]
        cls.wall = Box(depth, 40, 30).moved(Location((cls.outer + depth / 2, k1["y_mm"], 6)))
        cls.recess = cls.access.recess(cls.edge, cs["pwr_sw_cutout_width"], cs["pwr_sw_cutout_height"])

    def test_pcm12_datums_and_travel(self):
        k = self.access
        self.assertAlmostEqual(self.edge - k.tip_x, 0.73)
        self.assertAlmostEqual(k.tip_x - self.outer, 8.27)
        model = k.assembly_model()
        self.assertEqual(len(model.solids()), 1)
        self.assertAlmostEqual(model.bounding_box().min.X, k.tip_x)
        self.assertAlmostEqual(model.bounding_box().size.X, 2.6 + 1.5)
        bounds = k.lever_sweep().bounding_box()
        self.assertAlmostEqual(bounds.size.Y, 2.8)
        self.assertAlmostEqual(bounds.min.Z, 6.5)
        self.assertAlmostEqual(bounds.max.Z, 8.8)

    def test_old_slot_blocks_finger_but_new_recess_clears_sweep(self):
        k = self.access
        old_slot = Box(15, 9, 5).moved(Location((self.outer + 4.5, k.y, k.pcb_z + 2)))
        probe = k.finger_sweep()
        self.assertGreater((probe & (self.wall - old_slot)).volume, 0)
        self.assertGreater(probe.distance_to(self.wall - self.recess), 0.35)
        self.assertGreaterEqual(self.edge - probe.bounding_box().max.X, 0.4)

    def test_clearance_alone_cannot_prove_contact(self):
        self.access.verify_contact()
        missed = replace(self.access, finger_drop=4.0)
        with self.assertRaisesRegex(AssertionError, "cannot engage"):
            missed.verify_contact()

    def test_recess_has_a_straight_inner_rim_across_the_case_split(self):
        # Cover both halves, from the PCB floor up past the 11.1 mm split.
        # At the inner wall the spherical cut alone left a feather edge.
        depth = 1.5
        band = Box(depth, 26, 16.6).moved(Location((
            self.inner - depth / 2, self.access.y, 8.3,
        )))
        opening = band & self.recess
        area = 16 * 14 - (4 - math.pi) * 3 ** 2
        self.assertAlmostEqual(opening.volume, area * depth, places=5)
        # The same opening must persist all the way to the inside face.
        half = depth / 2
        overlap = opening & opening.moved(Location((half, 0, 0)))
        self.assertAlmostEqual(overlap.volume, area * half, places=5)

    def test_touching_the_tip_without_reaching_the_push_face_fails(self):
        k = replace(self.access, finger_drop=1.0)
        finger = Sphere(9).moved(Location((k.tip_x - 8.7, k.y + 1.5, k.pcb_z - 1.0)))
        self.assertGreater((finger & k.lever(0.75, 0)).volume, 1e-3)
        with self.assertRaisesRegex(AssertionError, "push face"):
            k.verify_contact()

    def test_sweeps_contain_the_physical_end_positions(self):
        k = self.access
        finger_sweep = k.finger_sweep()
        lever_sweep = k.lever_sweep()
        for drop in (0, k.flex):
            for sign in (-1, 1):
                with self.subTest(drop=drop, sign=sign):
                    lever = k.lever(sign * 0.75, drop)
                    finger = Sphere(9).moved(Location((
                        k.tip_x - 8.7, k.y + sign * 1.5, k.pcb_z - k.finger_drop - drop,
                    )))
                    self.assertLess((finger - finger_sweep).volume, 1e-6)
                    self.assertLess((lever - lever_sweep).volume, 1e-6)
