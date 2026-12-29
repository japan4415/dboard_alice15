#![no_std]
#![no_main]

use dboard_alice15_split::{RIGHT_CENTRAL, run};

#[embassy_executor::main]
async fn main(spawner: embassy_executor::Spawner) {
    run::<RIGHT_CENTRAL>(spawner).await;
}
