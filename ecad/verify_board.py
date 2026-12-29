"""Check routed ver.5 and ver.6 boards against Lean, the netlist and KiCad's project rules."""

import argparse
import cmath
import json
import math
import shutil
import subprocess
from collections import Counter, defaultdict

from verify_footprints import (
    ECAD,
    ROOT,
    check,
    check_rf_zone,
    child,
    children,
    field,
    load_footprints,
    pad_geometry,
    project,
    read,
)

PCB = ECAD / "dboard_alice15.kicad_pcb"


def rounded_outline(corners, radii):
    """Construct the tangent points and arc midpoints in KiCad's Y-down frame."""
    def point(z):
        # KiCad stores coordinates in integer nm.
        return round(z.real, 6), round(z.imag, 6)

    vertices = [complex(*p) for p in corners]
    arcs = []
    for i, (vertex, radius) in enumerate(zip(vertices, radii, strict=True)):
        u = vertices[i - 1] - vertex
        v = vertices[(i + 1) % len(vertices)] - vertex
        u, v = u / abs(u), v / abs(v)
        # The bisector points to the centre for both convex and concave corners.
        bisector = (u + v) / abs(u + v)
        trim = radius * abs(u + v) / abs(u - v)
        mid = vertex + bisector * (math.hypot(trim, radius) - radius)
        arcs.append((point(vertex + u * trim), point(mid), point(vertex + v * trim)))

    edges = {}
    for i, (start, mid, end) in enumerate(arcs):
        edges[frozenset((arcs[i - 1][2], start))] = None
        edges[frozenset((start, end))] = mid
    return edges


def outline_edges(board):
    # KiCad also uses Edge.Cuts for internal milling, including footprint graphics.
    edges = {}
    for owner in [board, *children(board, "footprint")]:
        for item in owner:
            if not isinstance(item, list) or not children(item, "layer"):
                continue
            if field(item, "layer") != "Edge.Cuts":
                continue
            check(
                owner is board and str(item[0]) in ("gr_line", "gr_arc"),
                f"Unexpected Edge.Cuts geometry: {item[0]}",
            )
            ends = frozenset(tuple(child(item, end)[1:]) for end in ("start", "end"))
            check(ends not in edges, "Duplicate Edge.Cuts geometry")
            mid = tuple(child(item, "mid")[1:]) if str(item[0]) == "gr_arc" else None
            edges[ends] = mid
    return edges


def assigned_layers(item):
    return {
        str(layer)
        for tag in ("layer", "layers")
        for entry in children(item, tag)
        for layer in entry[1:]
    }


def check_legend(board, hand=None):
    """Reject back artwork before plotting a front-only silkscreen."""
    labels = Counter()
    for owner in [board, *children(board, "footprint")]:
        for item in owner:
            if not isinstance(item, list):
                continue
            layers = assigned_layers(item)
            check(not layers & {"B.SilkS", "*.SilkS"}, f"Unexpected B.SilkS item: {item[0]}")
            kind = str(item[0])
            if kind == "property" and item[1] == "Reference":
                hidden = children(item, "hide") and field(item, "hide") == "yes"
                check(
                    "F.SilkS" in layers and not hidden,
                    f"{item[2]}: expected visible reference on F.SilkS",
                )
            if "F.SilkS" not in layers:
                continue
            if kind == "gr_text":
                labels[" ".join(item[1].split())] += 1
            for effects in children(item, "effects"):
                for flags in children(effects, "justify"):
                    check("mirror" not in map(str, flags), "Mirrored text on F.SilkS")
    revision = {"left": "V6 L", "right": "V6 R", None: "V5"}[hand]
    required = Counter(
        ["USB-C", "1S LiPo", "dboard / ALICE 15", revision, "+", "-",
         "3V3", "5V", "BAT", "GND", "GND"]
    )
    for label, count in required.items():
        check(labels[label] == count, f"F.SilkS: expected {count} × {label}, found {labels[label]}")


def check_copper(board, nets, pins):
    # The antenna rule area covers F.Cu and B.Cu only.
    layers = {
        layer[1] for layer in child(board, "layers")[1:] if layer[1].endswith(".Cu")
    }
    check(layers == {"F.Cu", "B.Cu"}, f"Unexpected copper stackup: {sorted(layers)}")
    poured = set()
    for zone in children(board, "zone"):
        if children(zone, "keepout") or field(zone, "net_name") != "gnd":
            continue
        check(nets.get(child(zone, "net")[1]) == "gnd", "GND zone net mismatch")
        assigned = assigned_layers(zone)
        filled = {field(poly, "layer") for poly in children(zone, "filled_polygon")}
        check(
            field(zone, "fill") == "yes" and filled == assigned,
            "Refill GND zone after edits",
        )
        poured.update(filled)
    check(poured == layers, "Refill and save GND zones on both copper layers")

    # A declared net alone is not routing. KiCad DRC checks actual connectivity.
    routed = {
        nets[child(track, "net")[1]]
        for kind in ("segment", "arc")
        for track in children(board, kind)
    }
    # A netlist with the correct isolated outputs can still leave stubs or vias
    # on those pins in the PCB. All single-pin nets here are intentional NCs.
    counts = Counter(pins.values())
    isolated = {name for name, count in counts.items() if count == 1}
    copper = routed | {
        nets[child(item, "net")[1]]
        for kind in ("via", "zone")
        for item in children(board, kind)
        if not children(item, "keepout")
    }
    unexpected = isolated & copper
    check(not unexpected, f"Copper on isolated pins: {sorted(unexpected)}")
    required = {name for name, count in counts.items() if count > 1}
    missing = required - routed - {"gnd"}
    check(not missing, f"Nets missing tracks: {sorted(missing)}")


def check_smooth_track_joins(board, *, allow_pad_ends=False):
    """Check tangent continuity except at branches, vias and optional pad endpoints."""
    def point(item, tag):
        return complex(*child(item, tag)[1:])

    vias = {(field(v, "net"), point(v, "at")) for v in children(board, "via")}
    # The split router can terminate two independent tracks inside the
    # same land. Only exempt straight segment ends inside its inscribed
    # circle, on the correct layer and net. Arc tangents are always checked.
    pads = defaultdict(list)
    if allow_pad_ends:
        for fp in children(board, "footprint"):
            at = child(fp, "at")
            rotation = cmath.rect(1, -math.radians(at[3] if len(at) > 3 else 0))
            for pad in children(fp, "pad"):
                if not children(pad, "net"):
                    continue
                center = complex(*at[1:3]) + complex(*child(pad, "at")[1:3]) * rotation
                radius = min(child(pad, "size")[1:]) / 2
                layers = child(pad, "layers")[1:]
                for layer in ("F.Cu", "B.Cu"):
                    if layer in layers or "*.Cu" in layers:
                        pads[layer, field(pad, "net")].append((center, radius))

    joins = defaultdict(list)
    arc_ends = set()
    for kind in ("segment", "arc"):
        for track in children(board, kind):
            layer, net = field(track, "layer"), field(track, "net")
            a, b = point(track, "start"), point(track, "end")
            for start, end in ((a, b), (b, a)):
                if (net, start) in vias:
                    continue
                check(a != b, f"Zero-length track at {start}")
                tangent = end - start
                if kind == "arc":
                    arc_ends.add((layer, net, start))
                    # Reflect the chord about the direction to the arc midpoint.
                    tangent = (point(track, "mid") - start) ** 2 / tangent
                joins[layer, net, start].append((tangent, child(track, "width")[1] / 2))

    check(arc_ends, "Missing copper arcs")
    for key in arc_ends:
        check(len(joins[key]) == 2, f"Broken arc join: {key}")
    for key, directions in joins.items():
        if len(directions) == 2:  # Neither an endpoint nor a branch.
            (a, wa), (b, wb) = directions
            layer, net, start = key
            if key not in arc_ends and any(
                abs(start - center) + max(wa, wb) <= radius
                for center, radius in pads.get((layer, net), ())
            ):
                continue
            error = abs(math.degrees(cmath.phase(-a / b)))
            check(error < 0.05, f"Sharp track join: {key} ({error:.3f} degrees)")


def check_land_envelope(pos, library):
    """Check the local land bounds assumed by Lean before footprint rotation."""
    for pad in children(library, "pad"):
        at = child(pad, "at")
        angle = at[3] if len(at) > 3 else 0
        check(angle % 90 == 0, f"{pos['ref']}: unsupported local pad angle")
        _, w, h = child(pad, "size")
        if angle % 180:
            w, h = h, w
        check(
            abs(at[1]) * 2 + w <= pos["width_mm"] + 1e-9
            and abs(at[2]) * 2 + h <= pos["height_mm"] + 1e-9,
            f"{pos['ref']}.{pad[1]}: land outside Lean placement envelope",
        )


def verify(board, spec, netlist, libraries):
    origin = spec["pcb_origin_mm"]

    def xy(point):
        return (
            round(origin["x_mm"] + point["x_mm"], 3),
            round(origin["y_mm"] - point["y_mm"], 3),
        )

    check_legend(board, spec.get("hand"))
    corners = list(map(xy, spec["board_outline"]))
    expected = rounded_outline(corners, [p["pcb_radius_mm"] for p in spec["board_outline"]])
    actual = outline_edges(board)
    check(actual.keys() == expected.keys(), "Edge.Cuts differs from the Lean board outline")
    # KiCad 9 recomputes arc midpoints on save. Allow 50 nm there only.
    for ends, mid in expected.items():
        other = actual[ends]
        check(
            mid == other or (mid and other and math.dist(mid, other) <= 0.00005),
            f"Edge.Cuts: wrong line or arc at {ends}",
        )
    check(
        child(child(board, "general"), "thickness")[1]
        == spec["case_spec_mm"]["pcb_thickness"],
        "PCB thickness differs from the case stackup",
    )

    parts = [c for c in spec["components"] if c["ref"] != "BAT1"]
    positions = {c["ref"]: c for c in parts + spec["keys"] + spec["pcb_placements"]}
    components = {
        field(c, "ref"): c for c in children(child(netlist, "components"), "comp")
    }
    check(components.keys() == positions.keys(), "Lean and netlist references differ")
    for pos in spec["pcb_placements"]:
        check_land_envelope(pos, libraries[field(components[pos["ref"]], "footprint")])

    nets = {n[1]: n[2] for n in children(board, "net")}
    pins = {}
    for net in children(child(netlist, "nets"), "net"):
        for node in children(net, "node"):
            pin = (field(node, "ref"), field(node, "pin"))
            check(pin not in pins, f"Duplicate netlist pin {pin}")
            pins[pin] = field(net, "name")
    check(
        set(nets.values()) - {""} == set(pins.values()), "PCB and netlist nets differ"
    )
    check_copper(board, nets, pins)
    if spec.get("hand"):
        check_smooth_track_joins(board, allow_pad_ends=True)

    physical_pads = 0
    seen = set()
    for fp in children(board, "footprint"):
        props = {p[1]: p[2] for p in children(fp, "property")}
        ref = props["Reference"]
        pos = positions.pop(ref, None)
        check(pos is not None, f"Unexpected or duplicate footprint {ref}")
        comp = components[ref]
        check(
            fp[1] == field(comp, "footprint")
            and props["Value"] == field(comp, "value"),
            f"{ref}: footprint or value differs from netlist",
        )
        at = child(fp, "at")
        angle = at[3] if len(at) > 3 else 0
        check(
            field(fp, "layer") == "F.Cu"
            and pos.get("side", "top") == "top"
            and tuple(at[1:3]) == xy(pos)
            and (angle - pos["angle_deg"]) % 360 == 0,
            f"{ref}: expected top at {xy(pos)}, {pos['angle_deg']} degrees, found {at[1:]}",
        )
        if ref == "U1":
            rf = spec["rf_keepout_mm"]
            check_rf_zone(fp, rf, *xy(rf))

        # Rotated footprints can move by a few nanometres on a KiCad save.
        check(
            pad_geometry(fp, round_to_um=True)
            == pad_geometry(libraries[fp[1]], round_to_um=True),
            f"{ref}: pad geometry differs from library",
        )
        for pad in children(fp, "pad"):
            if not pad[1]:
                check(not children(pad, "net"), f"{ref}: net on mechanical pad")
                continue
            # Both MX and Alps lands must carry the net of the same logical pin.
            pin = (ref, str(pad[1]))
            _, code, name = child(pad, "net")
            check(
                name == pins.get(pin) == nets.get(code),
                f"{ref}.{pad[1]}: unexpected net {name}",
            )
            seen.add(pin)
            physical_pads += 1

    check(not positions, f"Missing footprints: {sorted(positions)}")
    check(seen == pins.keys(), f"Missing pins: {pins.keys() - seen}")
    print(
        f"[pcb] {len(components)} placements, {len(pins)} pins, {physical_pads} numbered pads, "
        f"{len(set(pins.values()))} nets verified"
    )


def kicad_cli():
    return shutil.which("kicad-cli") or shutil.which(
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    )


def drc_report(pcb):
    return ECAD / "build" / ("drc.json" if pcb == PCB else f"{pcb.stem}-drc.json")


def run_drc(required, pcb=PCB):
    cli = kicad_cli()
    if not cli:
        check(not required, "kicad-cli is required for PCB DRC")
        print(
            "[pcb] DRC skipped (kicad-cli unavailable). Run verify_board.py --require-drc with KiCad 9."
        )
        return

    report = drc_report(pcb)
    subprocess.run(
        [
            cli,
            "pcb",
            "drc",
            "--all-track-errors",
            "--severity-all",
            "--exit-code-violations",
            "--format",
            "json",
            "--output",
            str(report),
            str(pcb),
        ],
        cwd=ECAD,
        check=True,
    )
    result = json.loads(report.read_text(encoding="utf-8"))
    check(not result["violations"] and not result["unconnected_items"], f"See {report}")
    print(f"[pcb] KiCad {result['kicad_version']}: 0 violations, 0 unconnected items")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-drc", action="store_true", help="Fail if kicad-cli is unavailable"
    )
    parser.add_argument("--split", action="store_true", help="Check both ver.6 boards")
    args = parser.parse_args()
    libraries = load_footprints()
    for hand in (("left", "right") if args.split else (None,)):
        pcb, path, build = project(hand)
        spec = json.loads(path.read_text())
        check(spec.get("hand") == hand, "Unexpected board specification")
        verify(read(pcb), spec, read(ECAD / "build" / f"{build}.net"), libraries)
        run_drc(args.require_drc, pcb)
