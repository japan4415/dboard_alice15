"""The wireless link must preserve every existing key, including both B keys."""
import json
import unittest

from generate_split import OUT, RMK_DIR, SPEC_PATH, generate


class SplitFirmwareTests(unittest.TestCase):
    def setUp(self):
        self.base = json.loads(SPEC_PATH.read_text())
        self.left, self.right = [
            json.loads(SPEC_PATH.with_name(f"v6-{side}.verified.json").read_text())
            for side in ("left", "right")
        ]

    def test_keymap_and_vial(self):
        source = generate(self.base, self.left, self.right)
        self.assertEqual(source, (OUT / "src/layout.rs").read_text())
        self.assertEqual(source.count("k!(B)"), 2)
        self.assertEqual(source.count("k!(Space)"), 2)
        self.assertEqual(source.count("mo!(1)"), 2)
        base = json.loads((RMK_DIR / "vial.json").read_text())
        split = json.loads((OUT / "vial.json").read_text())
        self.assertEqual(base["matrix"], split["matrix"])
        self.assertEqual(base["layouts"], split["layouts"])
        self.assertNotEqual(base["productId"], split["productId"])

    def test_reject_duplicate_or_wrong_half(self):
        with self.assertRaises(AssertionError):
            generate(self.base, self.right, self.left)
        self.right["keys"][0] = self.left["keys"][0]
        with self.assertRaises(AssertionError):
            generate(self.base, self.left, self.right)

    def test_reject_missing_or_double_offset(self):
        for offset in (0, 10):
            self.right["matrix"]["col_offset"] = offset
            with self.assertRaises(AssertionError):
                generate(self.base, self.left, self.right)

    def test_reject_pin_drift(self):
        self.right["mcu_pins"][0]["nrf"] = "P0.03/D1"
        with self.assertRaises(AssertionError):
            generate(self.base, self.left, self.right)
