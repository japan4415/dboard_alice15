"""Exercise the finished-plate check with a rotated 2U cutout and no extra holes."""

import unittest

from build123d import Box, Location
from generate_cad import verify_plate_slots


class SwitchPlateTests(unittest.TestCase):
    key = dict(ref="SW5", x_mm=108.7, y_mm=29.05, angle_deg=-15, stabilizer=True)

    def plate(self, *, slots=True, link_height=6, slot_width=7):
        plate = Box(48, 28, 1.5) - Box(14, 14, 3) - Box(23.876, link_height, 3)
        if slots:
            for x in (-11.938, 11.938):
                plate -= Box(slot_width, 15, 3).moved(Location((x, 0, 0)))
        return plate.moved(Location((108.7, 29.05, 11.85), (0, 0, -15)))

    def test_rotated_opening(self):
        verify_plate_slots(self.plate(), [self.key], 11.85, 1.5)

    def test_unexpected_window(self):
        frame = Location((108.7, 29.05, 11.85), (0, 0, -15))
        probe = Box(2, 2, 3).moved(frame * Location((20, 0, 0)))
        with self.assertRaisesRegex(AssertionError, "exactly one enclosed cutout"):
            verify_plate_slots(self.plate() - probe, [self.key], 11.85, 1.5)

    def test_missing_slots_or_restricted_links(self):
        for defect in (dict(slots=False), dict(link_height=3)):
            with self.subTest(defect=defect), self.assertRaisesRegex(AssertionError, "INTERFERENCE"):
                verify_plate_slots(self.plate(**defect), [self.key], 11.85, 1.5)

    def test_oversize_slots_still_form_a_single_hole(self):
        with self.assertRaisesRegex(AssertionError, "SW5"):
            verify_plate_slots(self.plate(slot_width=9), [self.key], 11.85, 1.5)
