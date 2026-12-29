//! SPIM2 is a write-only, dedicated bus. Hc595Matrix pulses RCLK directly.
use embedded_hal_async::spi::{ErrorType, Operation, SpiBus, SpiDevice};

pub struct Dedicated<B>(pub B);

impl<B: ErrorType> ErrorType for Dedicated<B> {
    type Error = B::Error;
}

impl<B: SpiBus<u8>> SpiDevice<u8> for Dedicated<B> {
    async fn transaction(&mut self, ops: &mut [Operation<'_, u8>]) -> Result<(), Self::Error> {
        for op in ops {
            match op {
                Operation::Write(buf) => self.0.write(buf).await?,
                Operation::Read(buf) => self.0.read(buf).await?,
                Operation::Transfer(r, w) => self.0.transfer(r, w).await?,
                Operation::TransferInPlace(buf) => self.0.transfer_in_place(buf).await?,
                Operation::DelayNs(ns) => {
                    self.0.flush().await?;
                    embassy_time::Timer::after_nanos(*ns as u64).await;
                }
            }
        }
        self.0.flush().await
    }
}
