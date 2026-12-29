//! XIAO nRF52840 split transport, adapted from RMK 0.9.0's
//! examples/use_rust/nrf52840_ble_split (see LICENSE-RMK).
#![no_std]
mod bus;
mod layout;
pub use layout::{LEFT_CENTRAL, RIGHT_CENTRAL};
mod vial;
use defmt::unwrap;
use defmt_rtt as _;
use embassy_executor::Spawner;
use embassy_nrf::gpio::{Input, Level, Output, OutputDrive, Pull};
use embassy_nrf::interrupt::{self, InterruptExt, Priority};
use embassy_nrf::mode::Async;
use embassy_nrf::peripherals::{RNG, SPI2, USBD};
use embassy_nrf::usb::Driver;
use embassy_nrf::usb::vbus_detect::HardwareVbusDetect;
use embassy_nrf::{bind_interrupts, rng, spim, usb};
use layout::{COLS, ROWS};
use nrf_mpsl::Flash;
use nrf_sdc::mpsl::MultiprotocolServiceLayer;
use nrf_sdc::{self as sdc, mpsl};
use panic_probe as _;
use rmk::ble::BleTransport;
use rmk::config::{
    BehaviorConfig, DeviceConfig, PositionalConfig, RmkConfig, StorageConfig, VialConfig,
};
use rmk::debounce::default_debouncer::DefaultDebouncer;
use rmk::host::HostService;
use rmk::keyboard::Keyboard;
use rmk::matrix::hc595_matrix::Hc595Matrix;
use rmk::split::{PeripheralMatrixConfig, peripheral::run_rmk_split_peripheral};
use rmk::storage::new_storage_without_keymap;
use rmk::usb::UsbTransport;
use rmk::watchdog::Nrf52Watchdog;
use rmk::{KeymapData, initialize_keymap_and_storage, run_all};
use static_cell::StaticCell;
use vial::{VIAL_KEYBOARD_DEF, VIAL_KEYBOARD_ID};

bind_interrupts!(struct Irqs {
    USBD => usb::InterruptHandler<USBD>;
    SPI2 => spim::InterruptHandler<SPI2>;
    RNG => rng::InterruptHandler<RNG>;
    EGU0_SWI0 => nrf_sdc::mpsl::LowPrioInterruptHandler;
    CLOCK_POWER => nrf_sdc::mpsl::ClockInterruptHandler, usb::vbus_detect::InterruptHandler;
    RADIO => nrf_sdc::mpsl::HighPrioInterruptHandler;
    TIMER0 => nrf_sdc::mpsl::HighPrioInterruptHandler;
    RTC0 => nrf_sdc::mpsl::HighPrioInterruptHandler;
});

#[embassy_executor::task]
async fn mpsl_task(mpsl: &'static MultiprotocolServiceLayer<'static>) -> ! {
    mpsl.run().await
}

/// How many outgoing L2CAP buffers per link
const L2CAP_TXQ: u8 = 3;

/// How many incoming L2CAP buffers per link
const L2CAP_RXQ: u8 = 3;

/// Size of L2CAP packets
const L2CAP_MTU: usize = 251;

fn build_sdc<'d, const CENTRAL: bool, const N: usize>(
    p: nrf_sdc::Peripherals<'d>,
    rng: &'d mut rng::Rng<Async>,
    mpsl: &'d MultiprotocolServiceLayer,
    mem: &'d mut sdc::Mem<N>,
) -> Result<nrf_sdc::SoftdeviceController<'d>, nrf_sdc::Error> {
    let mut builder = sdc::Builder::new()?;
    if CENTRAL {
        builder = builder
            .support_scan()
            .support_central()
            .support_dle_central()
            .support_phy_update_central()
            .central_count(1)?;
    }
    builder
        .support_adv()
        .support_peripheral()
        .support_dle_peripheral()
        .support_phy_update_peripheral()
        .support_le_2m_phy()
        .peripheral_count(1)?
        .buffer_cfg(L2CAP_MTU as u16, L2CAP_MTU as u16, L2CAP_TXQ, L2CAP_RXQ)?
        .build(p, rng, mpsl, mem)
}

fn ble_addr() -> [u8; 6] {
    let ficr = embassy_nrf::pac::FICR;
    let high = u64::from(ficr.deviceid(1).read());
    let addr = high << 32 | u64::from(ficr.deviceid(0).read());
    let addr = addr | 0x0000_c000_0000_0000;
    unwrap!(addr.to_le_bytes()[..6].try_into())
}

macro_rules! matrix_pins {
    ($p:ident, [$($row:ident),+], $clock:ident, $data:ident, $latch:ident) => {{
        let mut config = spim::Config::default();
        config.frequency = spim::Frequency::M1;
        let spi = spim::Spim::new_txonly($p.SPI2, Irqs, $p.$clock, $p.$data, config);
        let latch = Output::new($p.$latch, Level::Low, OutputDrive::Standard);
        let rows = [$(Input::new($p.$row, Pull::Down)),+];
        (bus::Dedicated(spi), latch, rows)
    }};
}

pub async fn run<const CENTRAL: bool>(spawner: Spawner) {
    // MPSL reserves P0 for the radio, TIMER0 and RTC0. Embassy's timer
    // and GPIO interrupts otherwise default to P0, as do the unconfigured IRQs.
    let mut config = embassy_nrf::config::Config::default();
    config.gpiote_interrupt_priority = Priority::P3;
    config.time_interrupt_priority = Priority::P3;
    let p = embassy_nrf::init(config);
    interrupt::SPI2.set_priority(Priority::P3);
    interrupt::RNG.set_priority(Priority::P3);
    if CENTRAL {
        interrupt::USBD.set_priority(Priority::P3);
    }
    let mpsl_p =
        mpsl::Peripherals::new(p.RTC0, p.TIMER0, p.TEMP, p.PPI_CH19, p.PPI_CH30, p.PPI_CH31);
    let lfclk_cfg = mpsl::raw::mpsl_clock_lfclk_cfg_t {
        source: mpsl::raw::MPSL_CLOCK_LF_SRC_RC as u8,
        rc_ctiv: mpsl::raw::MPSL_RECOMMENDED_RC_CTIV as u8,
        rc_temp_ctiv: mpsl::raw::MPSL_RECOMMENDED_RC_TEMP_CTIV as u8,

        accuracy_ppm: 500,
        skip_wait_lfclk_started: mpsl::raw::MPSL_DEFAULT_SKIP_WAIT_LFCLK_STARTED != 0,
    };
    static MPSL: StaticCell<MultiprotocolServiceLayer> = StaticCell::new();
    static SESSION_MEM: StaticCell<mpsl::SessionMem<1>> = StaticCell::new();
    let mpsl = MPSL.init(unwrap!(mpsl::MultiprotocolServiceLayer::with_timeslots(
        mpsl_p,
        Irqs,
        lfclk_cfg,
        SESSION_MEM.init(mpsl::SessionMem::new())
    )));
    spawner.spawn(mpsl_task(&*mpsl).unwrap());
    let sdc_p = sdc::Peripherals::new(
        p.PPI_CH17, p.PPI_CH18, p.PPI_CH20, p.PPI_CH21, p.PPI_CH22, p.PPI_CH23, p.PPI_CH24,
        p.PPI_CH25, p.PPI_CH26, p.PPI_CH27, p.PPI_CH28, p.PPI_CH29,
    );
    let mut rng = rng::Rng::new(p.RNG, Irqs);
    let mut sdc_mem = sdc::Mem::<8192>::new();
    let sdc = unwrap!(build_sdc::<CENTRAL, _>(sdc_p, &mut rng, mpsl, &mut sdc_mem));

    let (spi, latch, rows) = layout::scan_pins!(p);
    let mut matrix =
        Hc595Matrix::<_, _, _, _, ROWS, COLS>::new(spi, latch, rows, DefaultDebouncer::new()).await;
    let mut watchdog = Nrf52Watchdog::default_runner(p.WDT);
    let flash = Flash::take(mpsl, p.NVMC);
    let storage_config = StorageConfig {
        start_addr: 0xe0000, // reserved above the application by memory.x
        num_sectors: 8,
        ..Default::default()
    };

    if !CENTRAL {
        // The right half publishes local coordinates. Apply the offset once,
        // in BleTransport on the left. The right USB-C port is for power/DFU.
        let mut storage = new_storage_without_keymap(flash, storage_config).await;
        rmk::futures::future::join(
            run_all!(matrix, storage, watchdog),
            run_rmk_split_peripheral(0, sdc, ble_addr()),
        )
        .await;
        return;
    }

    let driver = Driver::new(p.USBD, Irqs, HardwareVbusDetect::new(Irqs));
    let rmk_config = RmkConfig {
        device_config: DeviceConfig {
            vid: 0x4442,
            pid: 0x4116,
            manufacturer: "dboard",
            product_name: "alice15 v6 split",
            ..Default::default()
        },
        vial_config: VialConfig::new(VIAL_KEYBOARD_ID, VIAL_KEYBOARD_DEF, layout::VIAL_UNLOCK),
        ble_battery_config: Default::default(),
        storage_config,
    };
    let mut keymap_data = KeymapData::new(layout::LAYERS);
    let mut behavior_config = BehaviorConfig::default();
    let key_config = PositionalConfig::default();
    let (keymap, mut storage) = initialize_keymap_and_storage(
        &mut keymap_data,
        flash,
        &storage_config,
        &mut behavior_config,
        &key_config,
    )
    .await;
    let mut keyboard = Keyboard::new(&keymap);
    let host_service = HostService::new(&keymap, &rmk_config);
    let mut usb_transport =
        UsbTransport::new(driver, rmk_config.device_config).with_host_service(&host_service);
    let mut ble_transport = BleTransport::new(
        sdc,
        ble_addr(),
        rmk_config,
        [PeripheralMatrixConfig {
            rows: ROWS as u8,
            cols: COLS as u8,
            row_offset: 0,
            col_offset: layout::RIGHT_OFFSET as u8,
        }],
    )
    .with_host_service(&host_service);
    run_all!(
        matrix,
        storage,
        usb_transport,
        ble_transport,
        keyboard,
        watchdog
    )
    .await;
}
