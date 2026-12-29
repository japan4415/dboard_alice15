#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.elan/bin:$PATH"

echo "=== [1/6] Lean 4: Formal Spatial, RF Keep-Out & Schematic Checklist Proofs (Sec 2-9) + SSOT Export ==="
(cd "$ROOT/formal" && lake build && lake exe export-spec "$ROOT/spec/dboard_alice15.verified.json")

echo ""
echo "=== [2/6] Sync atopile 8x10 matrix & XIAO nRF52840 wiring from Lean-verified spec ==="
"$ROOT/.venv/bin/python" "$ROOT/ecad/sync_from_spec.py"

echo ""
echo "=== [3/6] atopile: Single-Side Economic PCBA Circuit Build, Physical Assertions, BOM & Netlist ==="
(cd "$ROOT/ecad" && "$ROOT/.venv/bin/ato" --non-interactive build)
"$ROOT/.venv/bin/python" "$ROOT/ecad/verify_footprints.py"
"$ROOT/.venv/bin/python" "$ROOT/ecad/verify_board.py"

echo ""
echo "=== [4/6] Lean 4: Real-Netlist ERC Verifier (12 Rules, Schemalyzer Checklist Sec 2-10) ==="
(cd "$ROOT/formal" && lake exe verify-netlist "$ROOT/ecad/build/default.net")

echo ""
echo "=== [5/6] RMK: Generate & Validate Rust/Embassy/Vial Firmware (XIAO nRF52840 + 2x 74HC595D) ==="
"$ROOT/.venv/bin/python" "$ROOT/firmware/generate_rmk.py"

echo ""
echo "=== [6/6] build123d: MJF Gasket CAD, 43 3D Interference Checks & K1 Finger Access ==="
"$ROOT/.venv/bin/python" -m unittest discover -s "$ROOT/mcad" -p 'test_k1_access.py'
"$ROOT/.venv/bin/python" "$ROOT/mcad/generate_cad.py"

echo ""
echo "=== ALL FORMAL, ELECTRICAL, FIRMWARE, AND 3D MECHANICAL CHECKS PASSED ==="
