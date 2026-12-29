#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.elan/bin:$PATH"
run_python() {
    uv run --quiet "$ROOT/.venv/bin/python" "$@"
}

echo "=== [1/6] Lean 4: Formal Spatial, RF Keep-Out & Schematic Checklist Proofs (Sec 2-9) + SSOT Export ==="
(cd "$ROOT/formal" && lake build && lake exe export-spec "$ROOT/spec/dboard_alice15.verified.json")

echo ""
echo "=== [2/6] Sync atopile ver.5 (8x10) and ver.6 (2 x 8x5) matrices & XIAO nRF52840 wiring from Lean-verified spec ==="
run_python "$ROOT/ecad/sync_from_spec.py"

echo ""
echo "=== [3/6] atopile: Single-Side Economic PCBA Circuit Build, Physical Assertions, BOM & Netlist ==="
(cd "$ROOT/ecad" && "$ROOT/.venv/bin/ato" --non-interactive build)
run_python "$ROOT/ecad/verify_footprints.py"
run_python "$ROOT/ecad/verify_board.py"
run_python "$ROOT/ecad/verify_board.py" --split
run_python -m unittest discover -b -s "$ROOT/ecad" -p test_split_board.py

echo ""
echo "=== [4/6] Lean 4: Real-Netlist ERC Verifier (12 Rules, Schemalyzer Checklist Sec 2-10) ==="
(cd "$ROOT/formal" && lake exe verify-netlist "$ROOT/ecad/build/default.net")
for hand in left right; do
    (cd "$ROOT/formal" && lake exe verify-netlist "$ROOT/ecad/build/v6_$hand.net" "$hand")
done

echo ""
echo "=== [5/6] RMK: Generate & Validate Rust/Embassy/Vial Firmware (ver.5 and ver.6) ==="
run_python "$ROOT/firmware/generate_rmk.py"
run_python "$ROOT/firmware/generate_split.py"
run_python -m unittest discover -s "$ROOT/firmware"
if [[ "${BUILD_SPLIT_FIRMWARE:-0}" == 1 ]]; then
    (cd "$ROOT/firmware/split" && cargo build --release --locked --bins)
else
    echo "[RMK] Source checks only. Set BUILD_SPLIT_FIRMWARE=1 for both ARM binaries."
fi

echo ""
echo "=== [6/6] build123d: MJF Gasket CAD, 3D Interference Checks, ANSI Layout & K1 Finger Access ==="
run_python -m unittest discover -b -s "$ROOT/mcad"
run_python "$ROOT/mcad/generate_cad.py"
run_python "$ROOT/mcad/generate_cad.py" --split

echo ""
echo "=== ALL FORMAL, ELECTRICAL, FIRMWARE, AND 3D MECHANICAL CHECKS PASSED ==="
