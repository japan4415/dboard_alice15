#!/usr/bin/env python3
"""Generate atopile 65-key matrix & Raytac MDBT50Q-1MV2 wiring from Lean-verified spec JSON."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "spec" / "dboard_alice15.verified.json"
OUT_PATH = ROOT / "ecad" / "elec" / "src" / "matrix_generated.ato"

PAD_TO_SIGNAL = {
    1: "gnd_1",
    2: "gnd_2",
    11: "p0_02_ain0",
    15: "gnd_15",
    20: "p0_04",
    21: "p0_05",
    22: "p0_06",
    23: "p0_07",
    24: "p0_08",
    25: "p1_08",
    26: "p1_09",
    27: "p0_11",
    28: "vdd",
    30: "vddh",
    31: "vbus",
    34: "usb_dm",
    35: "usb_dp",
    36: "p0_14",
    37: "p0_13",
    38: "p0_16",
    39: "p0_15",
    40: "p0_18_nrst",
    41: "p0_17",
    42: "p0_19",
    43: "p0_21",
    44: "p0_20",
    45: "p0_23",
    46: "p0_22",
    47: "p1_00",
    51: "swdio",
    53: "swdclk",
}


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    keys = spec["keys"]
    mcu_pins = spec["mcu_pins"]

    lines = [
        "# AUTO-GENERATED FROM spec/dboard_alice15.verified.json",
        "# Do not edit manually; update formal/DboardAlice15/Spec.lean and re-verify with Lean 4.",
        'from "components.ato" import KeyCell, MDBT50Q_1MV2',
        "",
        "module VerifiedKeyMatrix:",
        '    """65-key 10x8 switch matrix verified by Lean 4 (injective, bounds-checked)."""',
    ]

    for r in range(10):
        lines.append(f"    signal row{r}")
    for c in range(8):
        lines.append(f"    signal col{c}")
    lines.append("")

    for k in keys:
        cell_name = f"k_{k['ref'].lower()}"
        u = k["u"]
        u_str = f"{u:g}U"
        lines.append(f"    {cell_name} = new KeyCell")
        lines.append(f'    {cell_name}.sw.footprint = "discord_original:Switch_MX_Alps_{u_str}"')
        lines.append(f"    col{k['col']} ~ {cell_name}.col")
        lines.append(f"    {cell_name}.row ~ row{k['row']}")
    lines.append("")

    lines += [
        "module VerifiedMcuWiring:",
        '    """Raytac MDBT50Q-1MV2 (nRF52840, 61-pad) bindings verified by Lean 4."""',
        "    u1 = new MDBT50Q_1MV2",
        "    signal gnd",
        "    signal vdd",
        "    signal vbus",
        "    signal usb_dp",
        "    signal usb_dm",
        "    signal vbat_adc",
        "    signal reset",
        "    signal led_ctrl",
        "    signal swdio",
        "    signal swdclk",
    ]
    for r in range(10):
        lines.append(f"    signal row{r}")
    for c in range(8):
        lines.append(f"    signal col{c}")
    lines.append("")

    for b in mcu_pins:
        net = b["net"].lower()
        pad = b["pad"]
        sig = PAD_TO_SIGNAL[pad]
        lines.append(f"    {net} ~ u1.{sig}")

    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ecad] Generated {OUT_PATH.relative_to(ROOT)} ({len(keys)} keys, {len(mcu_pins)} MDBT50Q pads)")


if __name__ == "__main__":
    main()
