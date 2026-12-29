#![no_std]
#![no_main]

use dboard_alice15_split::{LEFT_CENTRAL, run};

#[embassy_executor::main]
async fn main(spawner: embassy_executor::Spawner) {
    run::<LEFT_CENTRAL>(spawner).await;
}
