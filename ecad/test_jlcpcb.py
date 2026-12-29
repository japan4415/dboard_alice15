"""Ordering checks using the ECAD build produced by verify_all.sh."""

import json
import re
import subprocess
import unittest
from collections import Counter
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import sexpdata
from generate_jlcpcb import BOM, CPL, GERBERS, OUTPUT, assembly_parts, check_assembly
from verify_board import PCB
from verify_footprints import ECAD, ROOT, child, children, field, read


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
                "C15849": 1,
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
            **self.diodes,
        }
        self.assertEqual({r: p.rotation for r, p in self.parts.items()}, expected)
        for ref, xy in {"U1": (211.9, -88), "K1": (55.6, -123), "J2": (166.6, -85)}.items():
            self.assertEqual((self.parts[ref].x, self.parts[ref].y), xy, ref)

    def test_spare_output_must_be_present_and_isolated(self):
        verifier = ROOT / "formal/.lake/build/bin/verify-netlist"
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "changed.net"
            for fault in ("missing", "connected", "duplicated"):
                with self.subTest(fault=fault):
                    netlist = read(ECAD / "build/default.net")
                    nets = child(netlist, "nets")
                    by_name = {field(n, "name"): n for n in children(nets, "net")}
                    spare = by_name["q2"]
                    node = child(spare, "node")
                    self.assertEqual((field(node, "ref"), field(node, "pin")), ("U3", "2"))
                    if fault != "duplicated":
                        nets.remove(spare)
                    if fault != "missing":
                        by_name["gnd"].append(node)
                    path.write_text(sexpdata.dumps(netlist))
                    result = subprocess.run(
                        [verifier, path], check=False, capture_output=True, text=True
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("ERC-9:", result.stderr)

    def test_battery_switch_netlist(self):
        verifier = ROOT / "formal/.lake/build/bin/verify-netlist"
        source = ECAD / "build/default.net"
        subprocess.run([verifier, source], check=True, capture_output=True)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "changed.net"
            for fault in ("old part", "bypass", "grounded OFF"):
                with self.subTest(fault=fault):
                    netlist = read(source)
                    if fault == "old part":
                        comps = children(child(netlist, "components"), "comp")
                        k1 = next(c for c in comps if field(c, "ref") == "K1")
                        child(child(k1, "libsource"), "part")[1] = "MSK12C02"
                    else:
                        pin, target = ("2", "vbat_raw") if fault == "bypass" else ("3", "gnd")
                        nets = child(netlist, "nets")
                        by_name = {field(n, "name"): n for n in children(nets, "net")}
                        original = next(
                            net
                            for net in by_name.values()
                            if any(
                                field(p, "ref") == "K1" and field(p, "pin") == pin
                                for p in children(net, "node")
                            )
                        )
                        nets.remove(original)
                        by_name[target].extend(children(original, "node"))
                    path.write_text(sexpdata.dumps(netlist))
                    result = subprocess.run(
                        [verifier, path], check=False, capture_output=True, text=True
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("ERC-5:", result.stderr)

    def test_reject_wrong_code_rotation_and_duplicates(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            parts = {"K1": self.parts["K1"]}
            bom = "Comment,Designator,Footprint,LCSC Part #\nPCM12SMTR,K1,SMD 6.7x2.6mm,C221841\n"
            cpl = "Designator,Mid X,Mid Y,Layer,Rotation\nK1,55.6,-123,Top,270\n"
            (path / BOM).write_text(bom)
            (path / CPL).write_text(cpl)
            check_assembly(path, parts)
            for file, edit in [
                (BOM, bom.replace("C221841", "C431540")),
                (BOM, bom.replace("K1", '"K1,K1"')),
                (CPL, cpl.replace("270", "0")),
                (CPL, cpl.replace("-123", "123")),
                (CPL, cpl.replace("55.6", "35.6")),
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

        # Alter the four corner centres in one tilted RoundRect definition.
        # Both alterations leave the bounding box dimensions unchanged.
        def change_aperture(match, transform):
            params = match[1].split(b"X")
            for i in (1, 3, 5, 7):
                params[i] = b"%.6f" % transform(float(params[i]))
            return b"RoundRect," + b"X".join(params)

        def curve_edge(match):
            # Replace the first polygon edge by a semicircle with the same endpoints.
            x, y, u, v = map(int, match.groups())
            return b"G36*\nX%dY%dD02*\nG75*\nG02*\nX%dY%dI%dJ%dD01*\nG01*" % (
                x,
                y,
                u,
                v,
                round((u - x) / 2),
                round((v - y) / 2),
            )

        first_edge = rb"G36\*\s+X(-?\d+)Y(-?\d+)D02\*\s+G01\*\s+X(-?\d+)Y(-?\d+)D01\*"
        # Reverse a sweep without changing either endpoint, width or centre.
        arc_direction = rb"G75\*\s+G0([23])\*"
        arc_plot = rb"(?m)^X\d+Y-\d+D02\*\s+G75\*\s+G0[23]\*\s+X[^\n]*D01\*\s+G01\*"

        def reverse_arc(match):
            return b"G75*\nG03*" if match[1] == b"2" else b"G75*\nG02*"

        tilted = rb"RoundRect,(0\.225000X-0\.120276X[^*]+)"
        with ZipFile(OUTPUT / GERBERS) as source:
            files = {name: source.read(name) for name in source.namelist()}
        extensions = [Path(name).suffix for name in files]
        self.assertEqual(extensions.count(".gto"), 1)
        self.assertNotIn(".gbo", extensions)
        # Drop the first run of 0.15 mm switch text while keeping the waves and rings.
        silk = next(data for name, data in files.items() if name.endswith(".gto"))
        aperture = re.search(rb"%ADD(\d+)C,0\.150000\*%", silk)[1]
        switch_text = rb"(?m)^D" + aperture + rb"\*\s+(?:X\d+Y-\d+D0[12]\*\s+)+"
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            check_fabrication(OUTPUT / GERBERS, self.board, path)
            for suffix, pattern, replacement, error in [
                ("-PTH.drl", rb"(?m)^X[\d.]+Y", b"X0.0Y", "PTH:"),
                ("-NPTH.drl", rb"T1C0\.900", b"T1C0.800", "NPTH:"),
                (".gtp", rb"(?m)^X\d+Y-\d+D03\*", b"", "F.Paste:"),
                (".gtp", tilted, lambda m: change_aperture(m, lambda x: -x), "F.Paste:"),
                (".gtp", tilted, lambda m: change_aperture(m, lambda x: x + 0.2), "F.Paste:"),
                (".gm1", rb"(?m)^X\d+Y", b"X0Y", "Edge.Cuts:"),
                (".gm1", arc_direction, reverse_arc, "Edge.Cuts: arcs"),
                (".gtl", rb"(?m)^X\d+Y(-\d+)D03\*", rb"X0Y\1D03*", "F.Cu:"),
                (".gtl", arc_direction, reverse_arc, "F.Cu: arcs"),
                (".gbl", arc_direction, reverse_arc, "B.Cu: arcs"),
                (".gto", switch_text, b"", "F.Silkscreen: missing strokes for SW"),
                (".gto", arc_direction, reverse_arc, "F.Silkscreen: arcs"),
                (".gto", arc_plot, rb"\g<0>\n\g<0>", "F.Silkscreen: arcs"),
                (".gbl", first_edge, curve_edge, "B.Cu:"),
                (".gbs", rb"FilePolarity,Negative", b"FilePolarity,Positive", "polarity"),
            ]:
                with self.subTest(suffix=suffix, replacement=replacement):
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
