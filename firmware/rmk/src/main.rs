//! dboard_alice15 ver.5 — RMK (Rust / Embassy / Vial) firmware
//!
//! Hardware SSOT (verified by Lean 4 + atopile + NetlistErc):
//!   - MCU:       Seeed Studio XIAO nRF52840 (TELEC 211-220207)
//!   - Rows (8):  XIAO D0..D7 (P0_02, P0_03, P0_28, P0_29, P0_04, P0_05, P1_11, P1_12) — Pull::Down inputs
//!   - Cols (10): 2x 74HC595D (C5947) via SPIM2:
//!                  SCK   = P1_13 (D8 -> SH_CP)
//!                  LATCH = P1_14 (D9 -> ST_CP / RCLK, owned directly by Hc595Matrix)
//!                  MOSI  = P1_15 (D10 -> DS)

#![no_std]
#![no_main]

use embassy_executor::Spawner;
use embassy_nrf::{
    bind_interrupts,
    gpio::{Input, Level, Output, OutputDrive, Pull},
    peripherals,
    spim::{self, Config as SpiConfig, Frequency, Spim},
};
use embedded_hal_async::spi::{ErrorType, Operation, SpiBus, SpiDevice};
use rmk::{
    debounce::default_debouncer::DefaultDebouncer,
    matrix::hc595_matrix::Hc595Matrix,
};
use {defmt_rtt as _, panic_probe as _};

bind_interrupts!(struct Irqs {
    SPIM2 => spim::InterruptHandler<peripherals::SPI2>;
});

/// Matrix dimensions verified by Lean 4 (`Spec.lean`): 8 rows x 10 cols = 80 slots (>= 65 keys).
pub const ROW: usize = 8;
pub const COL: usize = 10;

/// Hc595Matrix owns the latch pin. Forward the scan bytes unchanged on this dedicated bus.
pub struct MatrixSpiDevice<B> {
    bus: B,
}

impl<B: ErrorType> ErrorType for MatrixSpiDevice<B> {
    type Error = B::Error;
}

impl<B: SpiBus<u8>> SpiDevice<u8> for MatrixSpiDevice<B> {
    async fn transaction(&mut self, operations: &mut [Operation<'_, u8>]) -> Result<(), Self::Error> {
        for op in operations {
            match op {
                Operation::Write(buf) => self.bus.write(buf).await?,
                Operation::Read(buf) => self.bus.read(buf).await?,
                Operation::Transfer(r, w) => self.bus.transfer(r, w).await?,
                Operation::TransferInPlace(buf) => self.bus.transfer_in_place(buf).await?,
                Operation::DelayNs(_) => {}
            }
        }
        self.bus.flush().await
    }
}

#[embassy_executor::main]
async fn main(_spawner: Spawner) {
    let p = embassy_nrf::init(Default::default());

    // 1. Hardware SPIM2 for 2x daisy-chained 74HC595D shift registers (1 MHz)
    let mut spi_cfg = SpiConfig::default();
    spi_cfg.frequency = Frequency::M1;
    let spim = Spim::new_txonly(
        p.SPI2,
        Irqs,
        p.P1_13,  // XIAO D8: SH_CP (SRCLK)
        p.P1_15, // XIAO D10: DS (SER)
        spi_cfg,
    );
    let spi_dev = MatrixSpiDevice { bus: spim };

    // 2. Separate Latch pin (ST_CP / RCLK) owned directly by Hc595Matrix
    let latch_pin = Output::new(p.P1_14, Level::Low, OutputDrive::Standard); // XIAO D9

    // 3. 8 direct XIAO GPIO row inputs (D0..D7, col2row with Pull::Down)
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

    // 4. Instantiate RMK Hc595Matrix (8 rows x 10 shift-register cols)
    let debouncer = DefaultDebouncer::<ROW, COL>::new();
    let _matrix = Hc595Matrix::<_, _, _, _, ROW, COL>::new(
        spi_dev,
        latch_pin,
        row_pins,
        debouncer,
    )
    .await;

    // 5. Wire `rmk::run_rmk_with_matrix(...)` (USB + nrf-sdc BLE + Vial) for your target RMK commit.
    defmt::info!("dboard_alice15 v5 (XIAO nRF52840 + 2x 74HC595D) ready");
}
