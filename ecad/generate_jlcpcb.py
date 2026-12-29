# /// script
# requires-python = ">=3.12"
# dependencies = ["gerbonara==1.6.3", "sexpdata==1.0.2"]
# ///
"""Build ver.5 or ver.6 JLCPCB upload files from the verified KiCad project."""

import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple
from zipfile import ZIP_DEFLATED, ZipFile

import verify_board
import verify_footprints
from verify_footprints import ECAD, ROOT, check, child, children, read

BUILD = ECAD / "build"
OUTPUT = BUILD / "jlcpcb"
BOM = "BOM.csv"
CPL = "CPL.csv"
GERBERS = "dboard_alice15_v5-Gerber.zip"
BOM_FIELDS = ["Comment", "Designator", "Footprint", "LCSC Part #"]
CPL_FIELDS = ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"]

# atopile 0.2 writes manufacturer part numbers into the LCSC column.
# Each entry records the reviewed JLCPCB order code, package and KiCad pad pair
# pointing to the right in the vendor's zero-degree view. See docs/JLCPCB.md.
PARTS = {
    "CC0603KRX7R9BB104": ("C14663", "0603", "2"),
    "CL10A105KB8NNNC": ("C15849", "0603", "2"),
    "1N4148W": ("C81598", "SOD-123", "2"),
    "XY-S2B-PH-SM4-TB": ("C54582899", "PH-2P 2.00mm SMD", "2"),
    "PCM12SMTR": ("C221841", "SMD 6.7x2.6mm", "3"),
    "102010448": ("C17209540", "SMD 21x17.8mm", "14"),
    "74HC595D": ("C5947", "SO-16", "8"),
}


class Placement(NamedTuple):
    comment: str
    package: str
    code: str
    x: float
    y: float
    rotation: float
    kicad_angle: float


def assembly_parts(board, spec):
    _, _, build = verify_footprints.project(spec.get("hand"))
    with (BUILD / f"{build}.csv").open(newline="", encoding="utf-8") as f:
        source = {r: row for row in csv.DictReader(f) for r in row["Designator"].split(",")}
    codes = {c["ref"]: c["lcsc"] for c in spec["components"]}
    hand = {k["ref"] for k in spec["keys"]}
    test = {f"TP{i}" for i in range(1, 6)}
    result = {}
    for fp in children(board, "footprint"):
        ref = next(p[2] for p in children(fp, "property") if p[1] == "Reference")
        attr = set(map(str, child(fp, "attr")[1:]))
        pads = {p[1]: p for p in children(fp, "pad") if p[1]}
        paste = any("F.Paste" in child(p, "layers") for p in children(fp, "pad"))
        if ref in hand or ref in test:
            check(not paste, f"Unexpected paste on excluded component {ref}")
            continue
        check(attr == {"smd"} and paste, f"Unexpected assembly flags or missing paste: {ref}")
        row = source[ref]
        mpn = row["LCSC"]
        check(mpn in PARTS, f"{ref}: review part number and orientation for {mpn}")
        code, package, right = PARTS[mpn]
        check(ref not in codes or code == codes[ref], f"{ref}: order code differs from Lean")
        # Convert local KiCad (Y down) land direction to CCW rotation for the CPL.
        x1, y1 = child(pads["1"], "at")[1:3]
        x2, y2 = child(pads[right], "at")[1:3]
        correction = math.degrees(math.atan2(y1 - y2, x2 - x1))
        check(abs(correction - round(correction)) < 0.001, f"{ref}: unexpected pad axis")
        at = child(fp, "at")
        angle = at[3] if len(at) > 3 else 0
        comment = row["Comment"]
        if mpn == "74HC595D":
            comment = "74HC595D,118"
        elif mpn != comment:
            comment += " " + mpn
        result[ref] = Placement(
            comment, package, code, at[1], -at[2], (angle + round(correction)) % 360, angle
        )
    expected = {"U1", "U2", "C1", "C3", "K1", "J2"} | {key["diode"] for key in spec["keys"]}
    if "hand" not in spec:
        expected |= {"U3", "C2"}
    check(set(source) == set(result) | hand | test and set(result) == expected, "Unexpected assembly set")
    check(
        {p.code for p in result.values()} == {p[0] for p in PARTS.values()}, "Unexpected BOM groups"
    )
    return result


def write_assembly(directory, parts, positions):
    with positions.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    check(Counter(p["Ref"] for p in rows) == Counter(parts.keys()), "KiCad placement list mismatch")
    groups = defaultdict(list)
    with (directory / CPL).open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f)
        writer.writerow(CPL_FIELDS)
        for p in rows:
            ref = p["Ref"]
            part = parts[ref]
            check(
                p["Side"] == "top"
                and (float(p["PosX"]), float(p["PosY"])) == (part.x, part.y)
                and (float(p["Rot"]) - part.kicad_angle) % 360 == 0,
                f"{ref}: KiCad centroid/side/orientation mismatch",
            )
            writer.writerow([ref, f"{part.x:.6f}", f"{part.y:.6f}", "Top", part.rotation])
            groups[part.comment, part.package, part.code].append(ref)
    with (directory / BOM).open("w", newline="", encoding="ascii") as f:
        writer = csv.writer(f)
        writer.writerow(BOM_FIELDS)
        for (comment, package, code), refs in groups.items():
            writer.writerow([comment, ",".join(refs), package, code])


def check_assembly(directory, parts):
    for filename, header in ((BOM, BOM_FIELDS), (CPL, CPL_FIELDS)):
        remaining = parts.copy()
        with (directory / filename).open(newline="", encoding="ascii") as f:
            reader = csv.reader(f)
            check(next(reader) == header, f"{filename}: invalid header")
            for row in reader:
                if filename == BOM:
                    comment, refs, package, code = row
                    for ref in refs.split(","):
                        item = remaining.pop(ref, None)
                        check(
                            item
                            and (item.comment, item.package, item.code) == (comment, package, code),
                            f"BOM mismatch: {ref}",
                        )
                else:
                    ref, x, y, side, angle = row
                    item = remaining.pop(ref, None)
                    check(
                        item
                        and side == "Top"
                        and (item.x, item.y, item.rotation) == (float(x), float(y), float(angle)),
                        f"CPL mismatch: {ref}",
                    )
        check(not remaining, f"{filename}: missing {sorted(remaining)}")


def export(directory, parts, pcb, archive_name):
    from verify_fabrication import LAYERS

    cli = verify_board.kicad_cli()
    plots = directory / "plots"
    plots.mkdir()
    pos = directory / "kicad.csv"
    for command in [
        [
            "gerbers",
            "--layers",
            ",".join(LAYERS.values()),
            "--no-x2",
            "--no-netlist",
            "--subtract-soldermask",
            "--precision",
            "6",
            "-o",
            str(plots),
        ],
        [
            "drill",
            "--format",
            "excellon",
            "--excellon-separate-th",
            "--drill-origin",
            "absolute",
            "--excellon-units",
            "mm",
            "--excellon-zeros-format",
            "decimal",
            "-o",
            str(plots),
        ],
        ["pos", "--smd-only", "--exclude-dnp", "--units", "mm", "--format", "csv", "-o", str(pos)],
    ]:
        subprocess.run(
            [cli, "pcb", "export", *command, str(pcb)], cwd=ECAD, check=True
        )
    with ZipFile(directory / archive_name, "w", ZIP_DEFLATED) as archive:
        for path in sorted(plots.iterdir()):
            if path.suffix != ".gbrjob":
                archive.write(path, path.name)
    write_assembly(directory, parts, pos)


def main():
    from verify_fabrication import check_fabrication

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-only", action="store_true", help="Check existing upload files without regenerating"
    )
    parser.add_argument("--hand", choices=["left", "right"], help="Export one ver.6 board")
    args = parser.parse_args()
    pcb, path, build = verify_footprints.project(args.hand)
    output = BUILD / f"jlcpcb-{build}" if args.hand else OUTPUT
    archive = f"dboard_alice15_{build}-Gerber.zip" if args.hand else GERBERS
    verify_footprints.verify(args.hand)
    board = read(pcb)
    spec = json.loads(path.read_text())
    check(spec.get("hand") == args.hand, "Unexpected board specification")
    verify_board.verify(
        board, spec, read(BUILD / f"{build}.net"), verify_footprints.load_footprints()
    )
    verify_board.run_drc(required=True, pcb=pcb)
    parts = assembly_parts(board, spec)
    with TemporaryDirectory(dir=BUILD) as tmp:
        directory = output if args.check_only else Path(tmp)
        if not args.check_only:
            export(directory, parts, pcb, archive)
        check_assembly(directory, parts)
        results = check_fabrication(directory / archive, board, Path(tmp))
        drc = json.loads(verify_board.drc_report(pcb).read_text())
        results["drc"] = {key: len(drc[key]) for key in ("violations", "unconnected_items")}
        results["board_mm"] = {
            dim: round(max(coords) - min(coords), 3)
            for dim, coords in (
                ("width", [pt["x_mm"] for pt in spec["board_outline"]]),
                ("height", [pt["y_mm"] for pt in spec["board_outline"]]),
            )
        }
        results["board_mm"]["thickness"] = spec["case_spec_mm"]["pcb_thickness"]
        results["top_placements"] = len(parts)
        results["parts_per_board"] = dict(sorted(Counter(p.code for p in parts.values()).items()))
        results["board_sha256"] = hashlib.sha256(pcb.read_bytes()).hexdigest()
        results["sha256"] = {
            name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
            for name in (archive, BOM, CPL)
        }
        if not args.check_only:
            output.mkdir(exist_ok=True)
            for name in (archive, BOM, CPL):
                shutil.copyfile(directory / name, output / name)
            (output / "verification.json").write_text(json.dumps(results, indent=2) + "\n")
        else:
            check(
                results == json.loads((output / "verification.json").read_text()),
                "Upload files differ from the verified export",
            )
        print(
            f"[JLCPCB] {len(parts)} placements, {len(PARTS)} part numbers, {results['holes']} holes verified"
        )


if __name__ == "__main__":
    main()
