"""Ordering checks using the ECAD build produced by verify_all.sh."""

import json
import re
import unittest
from collections import Counter
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from generate_jlcpcb import BOM, CPL, GERBERS, OUTPUT, assembly_parts, check_assembly
from verify_board import PCB
from verify_footprints import ROOT, read


class JlcpcbChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = json.loads((ROOT / "spec/dboard_alice15.verified.json").read_text())
        cls.board = read(PCB)
        cls.parts = assembly_parts(cls.board, spec)
        cls.diodes = {k["diode"]: k["angle_deg"] % 360 for k in spec["keys"]}

    def test_order_codes_and_exclusions(self):
        self.assertEqual(
            Counter(p.code for p in self.parts.values()),
            {
                "C81598": 65,
                "C14663": 2,
                "C5947": 2,
                "C2286": 1,
                "C15849": 1,
                "C23138": 1,
                "C17209540": 1,
                "C54582899": 1,
                "C221841": 1,
            },
        )
        self.assertFalse(any(r.startswith(("SW", "TP", "BAT")) for r in self.parts))

    def test_vendor_orientation_and_origin(self):
        expected = {
            "U1": 0,
            "U2": 270,
            "U3": 270,
            "K1": 270,
            "J2": 0,
            "C1": 0,
            "C2": 0,
            "C3": 270,
            "D68": 0,
            "R1": 0,
            **self.diodes,
        }
        self.assertEqual({r: p.rotation for r, p in self.parts.items()}, expected)
        u1 = self.parts["U1"]
        self.assertEqual((u1.x, u1.y), (43.5, -100.0))

    def test_reject_wrong_code_rotation_and_duplicates(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            parts = {"K1": self.parts["K1"]}
            bom = "Comment,Designator,Footprint,LCSC Part #\nPCM12SMTR,K1,SMD 6.7x2.6mm,C221841\n"
            cpl = "Designator,Mid X,Mid Y,Layer,Rotation\nK1,35.6,-123,Top,270\n"
            (path / BOM).write_text(bom)
            (path / CPL).write_text(cpl)
            check_assembly(path, parts)
            for file, edit in [
                (BOM, bom.replace("C221841", "C431540")),
                (BOM, bom.replace("K1", '"K1,K1"')),
                (CPL, cpl.replace("270", "0")),
                (CPL, cpl.replace("-123", "123")),
                (CPL, cpl + cpl.splitlines()[1]),
            ]:
                with self.subTest(file=file, edit=edit):
                    (path / file).write_text(edit)
                    with self.assertRaises(ValueError):
                        check_assembly(path, parts)
                    (path / file).write_text(bom if file == BOM else cpl)

    @unittest.skipUnless(
        (OUTPUT / GERBERS).exists() and find_spec("gerbonara"),
        "Generate the upload ZIP and run with gerbonara (docs/JLCPCB.md)",
    )
    def test_reject_corrupt_uploads(self):
        from verify_fabrication import check_fabrication

        with ZipFile(OUTPUT / GERBERS) as source:
            files = {name: source.read(name) for name in source.namelist()}
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            check_fabrication(OUTPUT / GERBERS, self.board, path)
            for suffix, pattern, replacement, error in [
                ("-PTH.drl", rb"(?m)^X[\d.]+Y", b"X0.0Y", "PTH:"),
                ("-NPTH.drl", rb"T1C0\.900", b"T1C0.800", "NPTH:"),
                (".gtp", rb"(?m)^X\d+Y-\d+D03\*", b"", "F.Paste:"),
                (".gm1", rb"(?m)^X\d+Y", b"X0Y", "Edge.Cuts:"),
                (".gtl", rb"(?m)^X\d+Y(-\d+)D03\*", rb"X0Y\1D03*", "F.Cu:"),
                (".gbs", rb"FilePolarity,Negative", b"FilePolarity,Positive", "polarity"),
            ]:
                with self.subTest(suffix=suffix):
                    archive = path / GERBERS
                    with ZipFile(archive, "w") as out:
                        for name, data in files.items():
                            if name.endswith(suffix):
                                data, n = re.subn(pattern, replacement, data, count=1)
                                self.assertEqual(n, 1)
                            out.writestr(name, data)
                    with self.assertRaisesRegex(ValueError, error):
                        check_fabrication(archive, self.board, path)


if __name__ == "__main__":
    unittest.main()
