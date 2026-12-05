#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.elan/bin:$PATH"

echo "=== [1/4] Lean 4: Formal Spatial & Electrical Proofs + SSOT Export ==="
(cd "$ROOT/formal" && lake build && lake exe export-spec "$ROOT/spec/dboard_alice15.verified.json")

echo ""
echo "=== [2/4] Sync atopile matrix & MCU wiring from Lean-verified spec ==="
"$ROOT/.venv/bin/python" "$ROOT/ecad/sync_from_spec.py"

echo ""
echo "=== [3/4] atopile: Circuit Build, Physical Assertions, BOM & Netlist ==="
(cd "$ROOT/ecad" && "$ROOT/.venv/bin/ato" --non-interactive build)

echo ""
echo "=== [4/4] build123d: Parametric CAD Generation & Tier-2 3D Interference Check ==="
"$ROOT/.venv/bin/python" "$ROOT/mcad/generate_cad.py"

echo ""
echo "=== ALL FORMAL, ELECTRICAL, AND 3D MECHANICAL CHECKS PASSED ==="
