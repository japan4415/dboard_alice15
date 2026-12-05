#!/usr/bin/env python3
"""Generate atopile 65-key matrix & MCU pinout module from Lean-verified spec JSON."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "spec" / "dboard_alice15.verified.json"
OUT_PATH = ROOT / "ecad" / "elec" / "src" / "matrix_generated.ato"

PIN_TO_SIGNAL = {
    1: "tx0_d3",
    2: "rx1_d2",
    3: "gnd_3",
    4: "gnd_4",
    5: "d1_sda",
    6: "d0_scl",
    7: "d4",
    8: "c6",
    9: "d7",
    10: "e6",
    11: "b4",
    12: "b5",
    13: "b6",
    14: "b2",
    15: "b3",
    16: "b1",
    17: "f7_a0",
    18: "f6_a1",
    19: "f5_a2",
    20: "f4_a3",
    21: "vcc",
    22: "rst",
    23: "gnd_23",
    24: "raw",
    25: "gnd_25",
    26: "bat",
}


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    keys = spec["keys"]
    mcu_pins = spec["mcu_pins"]

    lines = [
        "# AUTO-GENERATED FROM spec/dboard_alice15.verified.json",
        "# Do not edit manually; update formal/DboardAlice15/Spec.lean and re-verify with Lean 4.",
        'from "components.ato" import KeyCell, BLEMicroPro',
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
        '    """BLE Micro Pro pin bindings verified by Lean 4 (unique, in 1..26)."""',
        "    u1 = new BLEMicroPro",
        "    signal gnd",
        "    signal vcc",
        "    signal bat",
        "    signal reset",
    ]
    for r in range(10):
        lines.append(f"    signal row{r}")
    for c in range(8):
        lines.append(f"    signal col{c}")
    lines.append("")

    for b in mcu_pins:
        net = b["net"].lower()
        pin = b["pin"]
        sig = PIN_TO_SIGNAL[pin]
        lines.append(f"    {net} ~ u1.{sig}")

    OUT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[ecad] Generated {OUT_PATH.relative_to(ROOT)} ({len(keys)} keys, {len(mcu_pins)} MCU pins)")


if __name__ == "__main__":
    main()
