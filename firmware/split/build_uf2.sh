#!/usr/bin/env bash
# Build only. Never write to a mounted keyboard.
set -euo pipefail
cd "$(dirname "$0")"
cargo build --release --locked --bins
out="${CARGO_TARGET_DIR:-target}/thumbv7em-none-eabihf/release"
for hand in left right; do
    arm-none-eabi-objcopy -O ihex "$out/$hand" "$out/$hand.hex"
    cargo hex-to-uf2 --input-path "$out/$hand.hex" \
        --output-path "$out/alice15-v6-$hand.uf2" --family nrf52840
done
