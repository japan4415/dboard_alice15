"""Check the routed ver.4 board against Lean, the netlist and KiCad's project rules."""

import argparse
import json
import shutil
import subprocess
from collections import Counter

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
    read,
)

PCB = ECAD / "dboard_alice15.kicad_pcb"


def verify(board, spec, netlist, libraries):
    origin = spec["pcb_origin_mm"]

    def xy(point):
        return (
            round(origin["x_mm"] + point["x_mm"], 3),
            round(origin["y_mm"] - point["y_mm"], 3),
        )

    corners = list(map(xy, spec["board_outline"]))
    expected = Counter(
        frozenset(pair) for pair in zip(corners, corners[1:] + corners[:1])
    )
    edges = Counter(
        frozenset(tuple(child(line, end)[1:]) for end in ("start", "end"))
        for line in children(board, "gr_line")
        if field(line, "layer") == "Edge.Cuts"
    )
    check(edges == expected, "Edge.Cuts differs from the Lean board outline")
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


def run_drc(required):
    cli = shutil.which("kicad-cli") or shutil.which(
        "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
    )
    if not cli:
        check(not required, "kicad-cli is required for PCB DRC")
        print(
            "[pcb] DRC skipped (kicad-cli unavailable). Run verify_board.py --require-drc with KiCad 9."
        )
        return

    report = ECAD / "build/drc.json"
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
            str(PCB),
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
    args = parser.parse_args()
    spec = json.loads(
        (ROOT / "spec/dboard_alice15.verified.json").read_text(encoding="utf-8")
    )
    verify(read(PCB), spec, read(ECAD / "build/default.net"), load_footprints())
    run_drc(args.require_drc)
