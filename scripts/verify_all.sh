#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.elan/bin:$PATH"

echo "=== [1/5] Lean 4: Formal Spatial, RF Keep-Out & Electrical Proofs + SSOT Export ==="
(cd "$ROOT/formal" && lake build && lake exe export-spec "$ROOT/spec/dboard_alice15.verified.json")

echo ""
echo "=== [2/5] Sync atopile matrix & MDBT50Q-1MV2 wiring from Lean-verified spec ==="
"$ROOT/.venv/bin/python" "$ROOT/ecad/sync_from_spec.py"

echo ""
echo "=== [3/5] atopile: JLCPCB PCBA Circuit Build, Physical Assertions, BOM & Netlist ==="
(cd "$ROOT/ecad" && "$ROOT/.venv/bin/ato" --non-interactive build)

echo ""
echo "=== [4/5] ZMK: Generate & Validate nRF52840 Board, Studio Layout & Keymap ==="
"$ROOT/.venv/bin/python" "$ROOT/firmware/generate_zmk.py"

echo ""
echo "=== [5/5] build123d: Ultra-Slim 3D-Printed Gasket CAD & 28-Item 3D Interference Check ==="
"$ROOT/.venv/bin/python" "$ROOT/mcad/generate_cad.py"

echo ""
echo "=== ALL FORMAL, ELECTRICAL, FIRMWARE, AND 3D MECHANICAL CHECKS PASSED ==="
