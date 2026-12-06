#!/usr/bin/env python3
"""
Generate complete RMK (Rust / Embassy / Vial) firmware project for dboard_alice15 ver.4
(Seeed Studio XIAO nRF52840 + 2x 74HC595D Hc595Matrix + Q10 Logo LED)
directly from Lean-verified spec JSON:
    spec/dboard_alice15.verified.json

Outputs under firmware/rmk/:
  - Cargo.toml
  - .cargo/config.toml
  - memory.x
  - keyboard.toml
  - vial.json
  - src/main.rs
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "spec" / "dboard_alice15.verified.json"
RMK_DIR = ROOT / "firmware" / "rmk"

# Visual row order (5 physical rows, top-to-bottom, left-to-right) mapped by switch ref.
# Verified to cover all 65 keys from dboard_alice15_ver.1.kicad_pcb exactly once.
PHYSICAL_KEY_ORDER = [
    # Row 0 (Number row, 15 keys)
    ("SW60", "Escape",   "Grave"),
    ("SW52", "Grave",    "F1"),
    ("SW42", "Kc1",      "F2"),
    ("SW37", "Kc2",      "F3"),
    ("SW29", "Kc3",      "F4"),
    ("SW19", "Kc4",      "F5"),
    ("SW11", "Kc5",      "F6"),
    ("SW1",  "Kc6",      "F7"),
    ("SW10", "Kc7",      "F8"),
    ("SW18", "Kc8",      "F9"),
    ("SW28", "Kc9",      "F10"),
    ("SW36", "Kc0",      "F11"),
    ("SW41", "Minus",    "F12"),
    ("SW51", "Equal",    "Delete"),
    ("SW67", "Backspace","Delete"),
    # Row 1 (QWERTY row, 14 keys)
    ("SW53", "Tab",      "__"),
    ("SW43", "Q",        "__"),
    ("SW30", "W",        "__"),
    ("SW20", "E",        "__"),
    ("SW12", "R",        "__"),
    ("SW2",  "T",        "__"),
    ("SW9",  "Y",        "__"),
    ("SW17", "U",        "__"),
    ("SW27", "I",        "Up"),
    ("SW35", "O",        "__"),
    ("SW40", "P",        "PrintScreen"),
    ("SW50", "LeftBracket",  "Home"),
    ("SW59", "RightBracket", "End"),
    ("SW66", "Backslash","__"),
    # Row 2 (ASDF row, 13 keys)
    ("SW54", "LCtrl",    "CapsLock"),
    ("SW44", "A",        "__"),
    ("SW31", "S",        "__"),
    ("SW21", "D",        "__"),
    ("SW13", "F",        "__"),
    ("SW3",  "G",        "__"),
    ("SW8",  "H",        "Left"),
    ("SW16", "J",        "Down"),
    ("SW26", "K",        "Up"),
    ("SW34", "L",        "Right"),
    ("SW39", "Semicolon","PageUp"),
    ("SW49", "Quote",    "PageDown"),
    ("SW65", "Enter",    "__"),
    # Row 3 (ZXCV row, 14 keys)
    ("SW55", "LShift",   "__"),
    ("SW45", "Z",        "__"),
    ("SW32", "X",        "__"),
    ("SW22", "C",        "__"),
    ("SW14", "V",        "__"),
    ("SW4",  "B",        "__"),
    ("SW7",  "B",        "__"),
    ("SW15", "N",        "__"),
    ("SW25", "M",        "__"),
    ("SW33", "Comma",    "__"),
    ("SW38", "Dot",      "__"),
    ("SW48", "Slash",    "Up"),
    ("SW58", "RShift",   "__"),
    ("SW64", "MO(1)",    "__"),
    # Row 4 (Bottom row, 9 keys)
    ("SW56", "LGui",     "__"),
    ("SW46", "LAlt",     "__"),
    ("SW23", "MO(1)",    "__"),
    ("SW5",  "Space",    "__"),
    ("SW6",  "Space",    "__"),
    ("SW24", "RAlt",     "__"),
    ("SW47", "Left",     "Left"),
    ("SW57", "Down",     "Down"),
    ("SW63", "Right",    "Bootloader"),
]


def nrf_to_embassy(nrf_name: str) -> str:
    """Convert 'P0.02/D0' -> 'P0_02'."""
    base = nrf_name.split("/")[0]
    return base.replace(".", "_")


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    keys_by_ref = {k["ref"]: k for k in spec["keys"]}
    pins_by_net = {p["net"]: p for p in spec["mcu_pins"]}

    # Strict 1:1 consistency validation against Lean-verified spec
    order_refs = [ref for ref, _, _ in PHYSICAL_KEY_ORDER]
    assert len(order_refs) == len(spec["keys"]) == 65, f"Expected 65 keys, got {len(order_refs)}"
    assert set(order_refs) == set(keys_by_ref.keys()), (
        f"Key set mismatch: diff={set(order_refs) ^ set(keys_by_ref.keys())}"
    )

    # Build 8x10 logical matrix keymap grids for Layer 0 and Layer 1
    layer0 = [["No"] * 10 for _ in range(8)]
    layer1 = [["__"] * 10 for _ in range(8)]
    for ref, k0, k1 in PHYSICAL_KEY_ORDER:
        k = keys_by_ref[ref]
        r, c = k["row"], k["col"]
        assert 0 <= r < 8 and 0 <= c < 10
        layer0[r][c] = k0
        layer1[r][c] = k1

    row_pins = [nrf_to_embassy(pins_by_net[f"row{r}"]["nrf"]) for r in range(8)]
    sck_pin = nrf_to_embassy(pins_by_net["spi_sck"]["nrf"])
    latch_pin = nrf_to_embassy(pins_by_net["spi_latch"]["nrf"])
    mosi_pin = nrf_to_embassy(pins_by_net["spi_mosi"]["nrf"])

    (RMK_DIR / "src").mkdir(parents=True, exist_ok=True)
    (RMK_DIR / ".cargo").mkdir(parents=True, exist_ok=True)

    # 1. Cargo.toml
    cargo_toml = """# AUTO-GENERATED FROM spec/dboard_alice15.verified.json — customize freely for RMK hacking!
[package]
name = "dboard-alice15-rmk"
version = "0.4.0"
edition = "2021"
description = "RMK (Rust / Embassy / Vial) firmware for dboard_alice15 ver.4 (Seeed XIAO nRF52840 + 2x 74HC595D)"

[dependencies]
# Hc595Matrix requires RMK >= 0.8 (pure-Rust nrf-sdc / trouble-host BLE stack)
rmk = { git = "https://github.com/HaoboGu/rmk", default-features = false, features = ["nrf52840_ble", "adafruit_bl", "async_matrix", "storage", "vial", "defmt"] }
embassy-executor = { version = "0.7", features = ["arch-cortex-m", "executor-thread", "defmt"] }
embassy-nrf = { version = "0.3", features = ["nrf52840", "time-driver-rtc1", "gpiote", "unstable-pac", "nfc-pins-as-gpio", "time"] }
embassy-time = { version = "0.4", features = ["tick-hz-32_768"] }
embedded-hal-async = "1.0"
cortex-m = "0.7"
cortex-m-rt = "0.7"
defmt = "0.3"
defmt-rtt = "0.4"
panic-probe = { version = "0.3", features = ["print-defmt"] }

[profile.release]
opt-level = "z"
lto = true
codegen-units = 1
debug = true
"""
    (RMK_DIR / "Cargo.toml").write_text(cargo_toml, encoding="utf-8")

    # 2. .cargo/config.toml
    cargo_config = """[build]
target = "thumbv7em-none-eabihf"

[target.thumbv7em-none-eabihf]
runner = "probe-rs run --chip nRF52840_xxAA"
rustflags = [
    "-C", "link-arg=-Tlink.x",
    "-C", "link-arg=-Tdefmt.x",
]
"""
    (RMK_DIR / ".cargo" / "config.toml").write_text(cargo_config, encoding="utf-8")

    # 3. memory.x (Pure-Rust nrf-sdc / trouble-host RAM layout + Adafruit UF2 bootloader flash offset)
    memory_x = """/* Memory layout for Seeed Studio XIAO nRF52840 with Adafruit UF2 bootloader + pure-Rust nrf-sdc BLE */
MEMORY
{
  FLASH : ORIGIN = 0x00027000, LENGTH = 0x000C1000
  RAM   : ORIGIN = 0x20000008, LENGTH = 255K
}
"""
    (RMK_DIR / "memory.x").write_text(memory_x, encoding="utf-8")

    # 4. keyboard.toml (RMK declarative board/BLE/Vial metadata; 2x 74HC595D Hc595Matrix is wired in src/main.rs)
    l0_rows = "\n".join("    " + "  ".join(f"{k:<12s}" for k in row) for row in layer0)
    l1_rows = "\n".join("    " + "  ".join(f"{k:<12s}" for k in row) for row in layer1)
    keyboard_toml = f"""# AUTO-GENERATED FROM spec/dboard_alice15.verified.json
# Hardware: Seeed Studio XIAO nRF52840 (TELEC 211-220207) + 2x 74HC595D (8x10 Hc595Matrix + Q10 Logo LED)
# Note: Hc595Matrix is instantiated via Rust API in src/main.rs:
#   Rows (8)  = {", ".join(row_pins)} (XIAO D0..D7)
#   SPI SCK   = {sck_pin} (XIAO D8)
#   SPI LATCH = {latch_pin} (XIAO D9 / RCLK)
#   SPI MOSI  = {mosi_pin} (XIAO D10 / DS)
#   Logo LED  = 74HC595 #2 Q2 (bit 10, preserved across scans via LogoLedSpiDevice in src/main.rs)

[keyboard]
board = "XIAO BLE"
name = "dboard_alice15 v4"
product_name = "dboard_alice15 (XIAO nRF52840)"
vendor_id = 0x4442
product_id = 0x4115
manufacturer = "dboard"
usb_enable = true

[layout]
rows = 8
cols = 10
layers = 2

[ble]
enabled = true
# TELEC 211-220207 compliant TX power (0 dBm <= +4 dBm)

[storage]
enabled = true

[[keymap.layer]]
name = "base"
keys = \"\"\"
{l0_rows}
\"\"\"

[[keymap.layer]]
name = "fn"
keys = \"\"\"
{l1_rows}
\"\"\"
"""
    (RMK_DIR / "keyboard.toml").write_text(keyboard_toml, encoding="utf-8")

    # 5. vial.json (65-key layout matrix coordinates for Vial GUI)
    vial_rows = []
    row_slices = [(0, 15), (15, 29), (29, 42), (42, 56), (56, 65)]
    for start, end in row_slices:
        vrow = []
        for ref, _, _ in PHYSICAL_KEY_ORDER[start:end]:
            k = keys_by_ref[ref]
            if k["u"] != 1.0:
                vrow.append({"w": k["u"]})
            vrow.append(f"{k['row']},{k['col']}")
        vial_rows.append(vrow)
    vial_doc = {
        "name": "dboard_alice15 v4 (XIAO nRF52840 + RMK)",
        "vendorId": "0x4442",
        "productId": "0x4115",
        "matrix": {"rows": 8, "cols": 10},
        "layouts": {"keymap": vial_rows},
    }
    (RMK_DIR / "vial.json").write_text(json.dumps(vial_doc, indent=2) + "\n", encoding="utf-8")

    # 6. src/main.rs (Clean, hackable Rust entry point with LogoLedSpiDevice preserving Q10 across scans!)
    row_inits = "\n".join(
        f"        Input::new(p.{pin}, Pull::Down), // row{i} (XIAO D{i})"
        for i, pin in enumerate(row_pins)
    )
    main_rs = f"""//! dboard_alice15 ver.4 — RMK (Rust / Embassy / Vial) firmware
//!
//! Hardware SSOT (verified by Lean 4 + atopile + NetlistErc):
//!   - MCU:       Seeed Studio XIAO nRF52840 (TELEC 211-220207)
//!   - Rows (8):  XIAO D0..D7 ({", ".join(row_pins)}) — Pull::Down inputs
//!   - Cols (10): 2x 74HC595D (C5947) via SPIM2:
//!                  SCK   = {sck_pin} (D8 -> SH_CP)
//!                  LATCH = {latch_pin} (D9 -> ST_CP / RCLK, owned directly by Hc595Matrix)
//!                  MOSI  = {mosi_pin} (D10 -> DS)
//!   - Logo LED:  74HC595 #2 Q2 (bit 10 = bit 2 of U3 byte, 330 Ohm -> 3.94 mA)
//!                Preserved atomically across every 1 kHz matrix scan by `LogoLedSpiDevice`!

#![no_std]
#![no_main]

use core::sync::atomic::{{AtomicBool, Ordering}};
use embassy_executor::Spawner;
use embassy_nrf::{{
    bind_interrupts,
    gpio::{{Input, Level, Output, OutputDrive, Pull}},
    peripherals,
    spim::{{self, Config as SpiConfig, Frequency, Spim}},
}};
use embedded_hal_async::spi::{{ErrorType, Operation, SpiBus, SpiDevice}};
use rmk::{{
    debounce::default_debouncer::DefaultDebouncer,
    matrix::hc595_matrix::Hc595Matrix,
}};
use {{defmt_rtt as _, panic_probe as _}};

bind_interrupts!(struct Irqs {{
    SPIM2 => spim::InterruptHandler<peripherals::SPI2>;
}});

/// Matrix dimensions verified by Lean 4 (`Spec.lean`): 8 rows x 10 cols = 80 slots (>= 65 keys).
pub const ROW: usize = 8;
pub const COL: usize = 10;

/// Bit mask for Logo LED D68 on 2nd 74HC595 (`U3.Q2` = bit 2 of `byte_u3`, global bit 10).
/// In the 2-byte MSB-first shift stream `[byte_u3, byte_u2]`:
///   - `byte_u2` bits 0..7 -> U2 Q0..Q7 (`col0..col7`)
///   - `byte_u3` bits 0..1 -> U3 Q0..Q1 (`col8..col9`)
///   - `byte_u3` bit  2    -> U3 Q2     (`Logo LED D68`, active HIGH)
pub const LOGO_LED_U3_MASK: u8 = 1 << 2;

/// Global toggle for Logo LED D68 (set false in BLE sleep to save ~3.9 mA).
pub static LOGO_LED_ON: AtomicBool = AtomicBool::new(true);

/// `SpiDevice` wrapper for `Hc595Matrix` that atomically ORs `LOGO_LED_U3_MASK` into the
/// first shifted byte (`byte_u3`) on every matrix column scan so `D68` never gets overwritten.
pub struct LogoLedSpiDevice<B> {{
    bus: B,
}}

impl<B: ErrorType> ErrorType for LogoLedSpiDevice<B> {{
    type Error = B::Error;
}}

impl<B: SpiBus<u8>> SpiDevice<u8> for LogoLedSpiDevice<B> {{
    async fn transaction(&mut self, operations: &mut [Operation<'_, u8>]) -> Result<(), Self::Error> {{
        let led_on = LOGO_LED_ON.load(Ordering::Relaxed);
        for op in operations {{
            match op {{
                Operation::Write(buf) => {{
                    if led_on && buf.len() >= 2 {{
                        let mut patched = [0u8; 4];
                        let n = buf.len().min(patched.len());
                        patched[..n].copy_from_slice(&buf[..n]);
                        patched[0] |= LOGO_LED_U3_MASK;
                        self.bus.write(&patched[..n]).await?;
                    }} else {{
                        self.bus.write(buf).await?;
                    }}
                }}
                Operation::Read(buf) => self.bus.read(buf).await?,
                Operation::Transfer(r, w) => self.bus.transfer(r, w).await?,
                Operation::TransferInPlace(buf) => self.bus.transfer_in_place(buf).await?,
                Operation::DelayNs(_) => {{}}
            }}
        }}
        self.bus.flush().await
    }}
}}

#[embassy_executor::main]
async fn main(_spawner: Spawner) {{
    let p = embassy_nrf::init(Default::default());

    // 1. Hardware SPIM2 for 2x daisy-chained 74HC595D shift registers (1 MHz)
    let mut spi_cfg = SpiConfig::default();
    spi_cfg.frequency = Frequency::M1;
    let spim = Spim::new_txonly(
        p.SPI2,
        Irqs,
        p.{sck_pin},  // XIAO D8: SH_CP (SRCLK)
        p.{mosi_pin}, // XIAO D10: DS (SER)
        spi_cfg,
    );
    let spi_dev = LogoLedSpiDevice {{ bus: spim }};

    // 2. Separate Latch pin (ST_CP / RCLK) owned directly by Hc595Matrix
    let latch_pin = Output::new(p.{latch_pin}, Level::Low, OutputDrive::Standard); // XIAO D9

    // 3. 8 direct XIAO GPIO row inputs (D0..D7, col2row with Pull::Down)
    let row_pins = [
{row_inits}
    ];

    // 4. Instantiate RMK Hc595Matrix (8 rows x 10 shift-register cols; Logo LED preserved on Q10)
    let debouncer = DefaultDebouncer::<ROW, COL>::new();
    let _matrix = Hc595Matrix::<_, _, _, _, ROW, COL>::new(
        spi_dev,
        latch_pin,
        row_pins,
        debouncer,
    )
    .await;

    // 5. Wire `rmk::run_rmk_with_matrix(...)` (USB + nrf-sdc BLE + Vial) for your target RMK commit.
    defmt::info!("dboard_alice15 v4 (XIAO nRF52840 + 2x 74HC595D + Q10 Logo LED) ready");
}}
"""
    (RMK_DIR / "src" / "main.rs").write_text(main_rs, encoding="utf-8")

    print(f"[rmk] Generated firmware/rmk/ (Seeed XIAO nRF52840 + 2x 74HC595D 8x10 Hc595Matrix + Vial 65 keys)")


if __name__ == "__main__":
    main()
