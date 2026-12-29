"""Cross-check the actual atopile exports and the project-local KiCad libraries."""

import csv
import json
from collections import Counter
from math import isclose
from pathlib import Path

import sexpdata

ECAD = Path(__file__).resolve().parent
ROOT = ECAD.parent


def project(hand=None):
    if hand is None:
        return ECAD / "dboard_alice15.kicad_pcb", ROOT / "spec/dboard_alice15.verified.json", "default"
    if hand not in ("left", "right"):
        raise ValueError(f"Unexpected half: {hand}")
    return ECAD / f"v6_{hand}.kicad_pcb", ROOT / f"spec/v6-{hand}.verified.json", f"v6_{hand}"


def read(path: Path) -> list:
    return sexpdata.loads(path.read_text(encoding="utf-8"))


def children(expr, tag):
    return [item for item in expr if isinstance(item, list) and str(item[0]) == tag]


def child(expr, tag):
    matches = children(expr, tag)
    if len(matches) != 1:
        raise ValueError(f"Expected one {tag} in {expr[0]}, found {len(matches)}")
    return matches[0]


def field(expr, tag):
    return str(child(expr, tag)[1])


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pad_geometry(fp, *, round_to_um=False):
    """Compare local coordinates, including the duplicate MX/Alps pads and NPTH drills."""
    rotation = children(fp, "at")
    angle = rotation[0][3] if rotation and len(rotation[0]) > 3 else 0

    def geometry(pad):
        at = child(pad, "at")
        local_angle = ((at[3] if len(at) > 3 else 0) - angle) % 360
        drills = children(pad, "drill")
        layers = set(map(str, child(pad, "layers")[1:]))
        if str(fp[0]) == "module" and str(pad[2]) == "np_thru_hole":
            layers.discard("F.SilkS")
        return (
            str(pad[1]),
            str(pad[2]),
            str(pad[3]),
            *(round(v, 3) if round_to_um else v for v in at[1:3]),
            local_angle,
            *child(pad, "size")[1:],
            *(drills[0][1:] if drills else ()),
            tuple(sorted(layers)),
        )

    return Counter(geometry(p) for p in children(fp, "pad"))


def polygons(fp):
    return Counter(
        (field(poly, "layer"), tuple(tuple(xy[1:]) for xy in children(child(poly, "pts"), "xy")))
        for poly in children(fp, "fp_poly")
    )


def load_footprints():
    footprints = {}
    for lib in children(read(ECAD / "fp-lib-table"), "lib"):
        name = field(lib, "name")
        directory = ECAD / "elec" / "footprints" / f"{name}.pretty"
        expected = "${KIPRJMOD}/" + directory.relative_to(ECAD).as_posix()
        check(field(lib, "uri") == expected and field(lib, "type") == "KiCad", f"Non-local library: {name}")
        for path in directory.glob("*.kicad_mod"):
            fp = read(path)
            check(str(fp[0]) == "footprint" and fp[1] == path.stem, f"Wrong footprint name: {path}")
            check(
                not any(children(fp, tag) for tag in ("at", "path", "model", "sheetname", "sheetfile"))
                and not any(children(p, "net") for p in children(fp, "pad")),
                f"Board or model link: {path}",
            )
            footprints[f"{name}:{path.stem}"] = fp

    # Each of the repeated, differently rotated board instances must still match.
    board = read(ROOT / "dboard_alice15_ver.1.kicad_pcb")
    for module in children(board, "module"):
        fid = str(module[1])
        if fid.startswith(("discord_original:", "dboard_logo:")):
            check(fid in footprints, f"Missing legacy footprint: {fid}")
            fp = footprints[fid]
            check(pad_geometry(module) == pad_geometry(fp), f"Changed legacy pads: {fid}")
            check(polygons(module) == polygons(fp), f"Changed graphics: {fid}")
    return footprints


def check_connector_envelope(spec, fp):
    """The connector's asymmetric housing and both mounting tabs must fit its CAD envelope."""
    j2 = next(c for c in spec["components"] if c["ref"] == "J2")
    half_w, half_h = j2["width_mm"] / 2, j2["height_mm"] / 2
    for line in children(fp, "fp_line"):
        if field(line, "layer") == "F.Fab":
            for end in ("start", "end"):
                _, x, y = child(line, end)
                check(abs(x) <= half_w and abs(y) <= half_h, "J2 housing outside CAD envelope")
    for pad in children(fp, "pad"):
        _, x, y = child(pad, "at")
        _, w, h = child(pad, "size")
        check(
            abs(x) + w / 2 <= half_w + 1e-9 and abs(y) + h / 2 <= half_h + 1e-9,
            "J2 pad outside CAD envelope",
        )


def check_edge_clearances(spec, footprints, references):
    """Check copper beyond the body envelopes used by Lean, including K1's mounting tabs."""
    pcb, _, _ = project(spec.get("hand"))
    settings = json.loads(pcb.with_suffix(".kicad_pro").read_text())
    limit = settings["board"]["design_settings"]["rules"]["min_copper_edge_clearance"]
    outline = spec["board_outline"]
    left_x = min(point["x_mm"] for point in outline)
    left = [p["y_mm"] for p in outline if p["x_mm"] == left_x]
    rear_y = max(point["y_mm"] for point in outline)
    rear = [point["x_mm"] for point in outline if point["y_mm"] == rear_y]
    check(len(rear) == 2, "Expected a horizontal USB edge")
    check(len(left) == 2, "Expected a vertical left edge")
    for ref in ("U1", "K1"):
        component = next(c for c in spec["components"] if c["ref"] == ref)
        fp = footprints[references[ref]]
        check(component["angle_deg"] == 0, f"{ref}: expected a body-centred, unrotated footprint")
        gaps = []
        edge = "rear" if ref == "U1" else "left"
        for pad in children(fp, "pad"):
            if str(pad[2]) == "np_thru_hole":
                continue
            at = child(pad, "at")
            check(len(at) == 3 or at[3] % 180 == 0, f"{ref}: pad is not axis aligned")
            _, w, h = child(pad, "size")
            x = component["x_mm"] + at[1]
            y = component["y_mm"] - at[2]  # KiCad pad Y is down.
            if ref == "U1":
                check(min(rear) <= x - w / 2 and x + w / 2 <= max(rear), "U1 outside USB bay")
                gaps.append(rear_y - (y + h / 2))
            else:
                check(min(left) <= y - h / 2 and y + h / 2 <= max(left), "K1 outside vertical edge")
                gaps.append(x - w / 2 - left_x)
        gap = min(gaps)
        check(gap + 1e-9 >= limit, f"{ref}: {edge} copper clearance {gap:.3f} mm below {limit} mm")
        print(f"[ecad] {ref} {edge} copper clearance: {gap:.3f} mm")


def check_rf_keepout(spec, fp):
    """Check U1's own pads, which the Lean component-body separation proof excludes."""
    u1 = next(c for c in spec["components"] if c["ref"] == "U1")
    check(u1["angle_deg"] == 0 and u1["side"] == "top", "Expected U1 unrotated on top")
    rf = spec["rf_keepout_mm"]
    # Convert the Y-up board rectangle to KiCad's Y-down footprint coordinates.
    x, y = rf["x_mm"] - u1["x_mm"], u1["y_mm"] - rf["y_mm"]
    w, h = rf["width_mm"] / 2, rf["height_mm"] / 2
    gaps = []
    for pad in children(fp, "pad"):
        at = child(pad, "at")
        check(
            str(pad[3]) in ("rect", "roundrect") and (len(at) == 3 or at[3] % 180 == 0),
            f"U1 pad {pad[1]}: expected an axis-aligned rectangular land",
        )
        _, width, height = child(pad, "size")
        # Separating the enclosing rectangles also clears the rounded corners.
        gap = max(abs(at[1] - x) - w - width / 2, abs(at[2] - y) - h - height / 2)
        check(gap > 1e-9, f"U1 pad {pad[1]}: RF keepout clearance {gap:.3f} mm")
        gaps.append((gap, pad[1]))

    check_rf_zone(fp, rf, x, y)
    gap, number = min(gaps)
    print(f"[ecad] U1 minimum RF keepout clearance: {gap:.3f} mm (pad {number})")


def check_rf_zone(fp, rf, x, y):
    """The library uses relative coordinates, the PCB uses sheet coordinates."""
    w, h = rf["width_mm"] / 2, rf["height_mm"] / 2
    zone = child(fp, "zone")
    check(
        field(zone, "name") == rf["name"] and set(child(zone, "layers")[1:]) == {"F.Cu", "B.Cu"},
        "U1: expected RF keepout on both copper layers",
    )
    rules = child(zone, "keepout")
    for item in ("tracks", "vias", "pads", "copperpour", "footprints"):
        check(field(rules, item) == "not_allowed", f"U1: RF keepout allows {item}")
    points = child(child(zone, "polygon"), "pts")
    actual = [xy[1:] for xy in children(points, "xy")]
    expected = [(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)]
    check(len(actual) == 4, "U1: expected rectangular RF keepout")
    for (px, py), (cx, cy) in zip(actual, expected):
        check(
            isclose(px, cx, abs_tol=1e-9) and isclose(py, cy, abs_tol=1e-9),
            "U1: footprint RF keepout differs from the Lean specification",
        )


def verify(hand=None):
    footprints = load_footprints()
    _, spec_path, build = project(hand)
    spec = json.loads(spec_path.read_text())
    check(spec.get("hand") == hand, "Unexpected board specification")
    expected = {
        "mcu.u1": "U1",
        "shifter.u2": "U2",
        "shifter.u3": "U3",
        "pwr.k1": "K1",
        "pwr.j2": "J2",
        "shifter.c_u2": "C1",
        "shifter.c_u3": "C2",
        "c_vdd_bulk": "C3",
        "tps.tp_vbus": "TP1",
        "tps.tp_vdd": "TP2",
        "tps.tp_vbat": "TP3",
        "tps.tp_gnd1": "TP4",
        "tps.tp_gnd2": "TP5",
    }
    if hand:
        del expected["shifter.u3"], expected["shifter.c_u3"]
    for key in spec["keys"]:
        base = "matrix.k_" + key["ref"].lower()
        expected[base + ".sw"] = key["ref"]
        expected[base + ".d"] = key["diode"]

    netlist = read(ECAD / "build" / f"{build}.net")
    pins = {
        field(part, "part"): {field(pin, "num") for pin in children(child(part, "pins"), "pin")}
        for part in children(child(netlist, "libparts"), "libpart")
    }
    actual = {}
    bom_expected = {}
    for comp in children(child(netlist, "components"), "comp"):
        ref = field(comp, "ref")
        path = field(child(comp, "sheetpath"), "names").rsplit("::", 1)[-1]
        check(ref == expected.pop(path, None) and ref not in actual, f"Invalid reference: {path} -> {ref}")
        fid = field(comp, "footprint")
        check(fid in footprints, f"{ref}: unresolved footprint {fid}")
        pads = {str(pad[1]) for pad in children(footprints[fid], "pad")} - {""}
        part = field(child(comp, "libsource"), "part")
        check(pads == pins[part], f"{ref}: {fid} pads {pads} do not match {part} pins {pins[part]}")
        value = field(comp, "value")
        check(value not in ("", "?"), f"{ref}: missing KiCad value")
        bom_expected[ref] = (fid, part, value)
        actual[ref] = fid
    check(not expected, f"Missing components: {expected}")
    check_edge_clearances(spec, footprints, actual)
    check_rf_keepout(spec, footprints[actual["U1"]])
    check_connector_envelope(spec, footprints[actual["J2"]])
    check(
        pad_geometry(footprints[actual["C1"]]) == pad_geometry(footprints[actual["C3"]]),
        "C3 must use the same 0603 lands as C1",
    )
    # BAT1 is the plug-in battery. Only its connector belongs to the PCB.
    pcb_refs = {c["ref"] for c in spec["components"] if c["ref"] != "BAT1"}
    check(pcb_refs <= actual.keys(), f"Missing spec references: {pcb_refs - actual.keys()}")
    for key in spec["keys"]:
        fid = f"discord_original:Switch_MX_Alps_{key['u']:g}U"
        check(actual[key["ref"]] == fid, f"{key['ref']}: expected {fid}")

    with (ECAD / "build" / f"{build}.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            # atopile 0.2 writes the MPN into the column named LCSC.
            item = (row["Footprint"], row["LCSC"], row["Comment"])
            for ref in row["Designator"].split(","):
                check(
                    bom_expected.pop(ref, None) == item, f"BOM/netlist mismatch or duplicate: {ref}"
                )
    check(not bom_expected, f"Missing BOM references: {sorted(bom_expected)}")
    print(
        f"[ecad] {len(actual)} BOM/netlist references and {len(footprints)} local KiCad footprints verified"
    )


if __name__ == "__main__":
    for target in (None, "left", "right"):
        verify(target)
