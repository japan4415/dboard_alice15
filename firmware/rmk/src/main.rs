//! dboard_alice15 ver.4 — RMK (Rust / Embassy / Vial) firmware
//!
//! Hardware SSOT (verified by Lean 4 + atopile + NetlistErc):
//!   - MCU:       Seeed Studio XIAO nRF52840 (TELEC 211-220207)
//!   - Rows (8):  XIAO D0..D7 (P0_02, P0_03, P0_28, P0_29, P0_04, P0_05, P1_11, P1_12) — Pull::Down inputs
//!   - Cols (10): 2x 74HC595D (C5947) via SPI0:
//!                  SCK   = P1_13 (D8)
//!                  LATCH = P1_14 (D9 / RCLK)
//!                  MOSI  = P1_15 (D10 / DS)
//!   - Logo LED:  74HC595 #2 Q2 (shift-register bit 10, 330 Ohm -> 3.94 mA)
//!
//! Customize this file freely to hack matrix scanning, custom macros, BLE profiles,
//! or toggle `LOGO_LED_BIT` (bit 10 of the 16-bit 74HC595 shift word)!

#![no_std]
#![no_main]

use embassy_executor::Spawner;
use embassy_nrf::{
    gpio::{Input, Level, Output, OutputDrive, Pull},
    spim::{Config as SpiConfig, Frequency, Spim},
};
use embedded_hal_bus::spi::ExclusiveDevice;
use rmk::{
    debounce::default_debouncer::DefaultDebouncer,
    matrix::hc595_matrix::Hc595Matrix,
};
use {defmt_rtt as _, panic_probe as _};

/// Matrix dimensions verified by Lean 4 (`Spec.lean`): 8 rows x 10 cols = 80 slots (>= 65 keys).
pub const ROW: usize = 8;
pub const COL: usize = 10;

/// Spare 74HC595 #2 output Q2 (bit 10 of the 16-bit daisy-chain word) drives the Logo LED (D68).
/// Bit layout of `[byte_u3, byte_u2]` shifted MSB-first:
///   - bits 0..7  (U2 Q0..Q7): col0..col7
///   - bits 8..9  (U3 Q0..Q1): col8..col9
///   - bit  10    (U3 Q2):     Logo LED (active HIGH, 3.94 mA @ 3.3V via 330 Ohm)
pub const LOGO_LED_BIT: u16 = 1 << 10;

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    let p = embassy_nrf::init(Default::default());

    // 1. Hardware SPI0 for 2x daisy-chained 74HC595D shift registers (1 MHz)
    let mut spi_cfg = SpiConfig::default();
    spi_cfg.frequency = Frequency::M1;
    let spim = Spim::new_txonly(
        p.SPI2,
        Irqs,
        p.P1_13,  // XIAO D8: SH_CP (SRCLK)
        p.P1_15, // XIAO D10: DS (SER)
        spi_cfg,
    );
    let latch_cs = Output::new(p.P1_14, Level::Low, OutputDrive::Standard); // XIAO D9: ST_CP (RCLK)
    let spi_dev = ExclusiveDevice::new_no_delay(spim, latch_cs).unwrap();

    // 2. 8 direct XIAO GPIO row inputs (D0..D7, col2row with Pull::Down)
    let row_pins = [
        Input::new(p.P0_02, Pull::Down), // row0 (XIAO D0)
        Input::new(p.P0_03, Pull::Down), // row1 (XIAO D1)
        Input::new(p.P0_28, Pull::Down), // row2 (XIAO D2)
        Input::new(p.P0_29, Pull::Down), // row3 (XIAO D3)
        Input::new(p.P0_04, Pull::Down), // row4 (XIAO D4)
        Input::new(p.P0_05, Pull::Down), // row5 (XIAO D5)
        Input::new(p.P1_11, Pull::Down), // row6 (XIAO D6)
        Input::new(p.P1_12, Pull::Down), // row7 (XIAO D7)
    ];

    // 3. Instantiate RMK Hc595Matrix (8 rows x 10 shift-register cols)
    let debouncer = DefaultDebouncer::<ROW, COL>::new();
    let _matrix = Hc595Matrix::<_, _, _, ROW, COL>::new(spi_dev, row_pins, debouncer);

    // Note: Bind `embassy_nrf::bind_interrupts!` for SPIM2 + USBD + SoftDevice BLE runner
    // and call `rmk::run_rmk_with_matrix(...)` matching your installed `rmk` crate release.
    defmt::info!("dboard_alice15 v4 (XIAO nRF52840 + 2x 74HC595D) initialized");
}
