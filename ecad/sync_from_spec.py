"""Generate atopile single-board and split matrices & Seeed Studio XIAO nRF52840 wiring from Lean-verified spec JSON."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "spec" / "dboard_alice15.verified.json"
OUT_PATH = ROOT / "ecad" / "elec" / "src" / "matrix_generated.ato"

PAD_TO_SIGNAL = {
    1: "d0_p0_02",
    2: "d1_p0_03",
    3: "d2_p0_28",
    4: "d3_p0_29",
    5: "d4_p0_04",
    6: "d5_p0_05",
    7: "d6_p1_11",
    8: "d7_p1_12",
    9: "d8_p1_13",
    10: "d9_p1_14",
    11: "d10_p1_15",
    12: "v3v3",
    13: "gnd",
    14: "v5v",
    15: "bat_pos",
    16: "bat_neg",
}


def generate(spec_path: Path, output: Path) -> None:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    columns = spec.get("matrix", {}).get("cols", 10)
    keys = spec["keys"]
    mcu_pins = spec["mcu_pins"]

    imports = "KeyCell, XIAO_nRF52840"
    if "hand" in spec:
        imports += ", SplitColDriver, BatteryPowerSwitch, PowerTestPoints, Capacitor0603"
    lines = [
        f"# AUTO-GENERATED FROM spec/{spec_path.name}",
        "# Do not edit manually; update formal/DboardAlice15/Spec.lean and re-verify with Lean 4.",
        f'from "components.ato" import {imports}',
        "",
        "module VerifiedKeyMatrix:",
        f'    """{len(keys)}-key 8x{columns} switch matrix verified by Lean 4 (col2row, RMK Hc595Matrix native)."""',
    ]

    for r in range(8):
        lines.append(f"    signal row{r}")
    for c in range(columns):
        lines.append(f"    signal col{c}")
    lines.append("")

    for k in keys:
        cell_name = f"k_{k['ref'].lower()}"
        u = k["u"]
        u_str = f"{u:g}U"
        lines.append(f"    {cell_name} = new KeyCell")
        # Preserve the original numbering (61 and 62 are deliberately absent).
        lines.append(f'    {cell_name}.sw.designator = "{k["ref"]}"')
        lines.append(f'    {cell_name}.d.designator = "{k["diode"]}"')
        # atopile 0.2 groups the BOM by MPN alone. Give each mechanical
        # variant a distinct internal part name so widths cannot be mixed.
        lines.append(f'    {cell_name}.sw.mpn = "MX-ALPS-SW-{u_str}"')
        lines.append(f'    {cell_name}.sw.description = "MX/Alps {u_str}"')
        lines.append(f'    {cell_name}.sw.footprint = "discord_original:Switch_MX_Alps_{u_str}"')
        lines.append(f"    col{k['col']} ~ {cell_name}.col")
        lines.append(f"    {cell_name}.row ~ row{k['row']}")
    lines.append("")

    lines += [
        "module VerifiedMcuWiring:",
        '    """Seeed Studio XIAO nRF52840 (14 castellated + 2 BAT pads) bindings verified by Lean 4."""',
        "    u1 = new XIAO_nRF52840",
        '    u1.designator = "U1"',
        "    signal gnd",
        "    signal vdd",
        "    signal vbus",
        "    signal vbat_raw",
        "    signal spi_sck",
        "    signal spi_latch",
        "    signal spi_mosi",
    ]
    for r in range(8):
        lines.append(f"    signal row{r}")
    lines.append("")

    for b in mcu_pins:
        net = b["net"].lower()
        pad = b["pad"]
        sig = PAD_TO_SIGNAL[pad]
        lines.append(f"    {net} ~ u1.{sig}")

    if "hand" in spec:
        lines.append((OUT_PATH.parent / "split_board.ato.in").read_text().rstrip())

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ecad] Generated {output.relative_to(ROOT)} ({len(keys)} keys, {len(mcu_pins)} XIAO pads)")


if __name__ == "__main__":
    generate(SPEC_PATH, OUT_PATH)
    for hand in ("left", "right"):
        generate(SPEC_PATH.with_name(f"v6-{hand}.verified.json"),
                 OUT_PATH.with_name(f"v6_{hand}_generated.ato"))
