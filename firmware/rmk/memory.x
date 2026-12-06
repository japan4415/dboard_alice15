/* Memory layout for Seeed Studio XIAO nRF52840 with Adafruit UF2 bootloader + pure-Rust nrf-sdc BLE */
MEMORY
{
  FLASH : ORIGIN = 0x00027000, LENGTH = 0x000C1000
  RAM   : ORIGIN = 0x20000008, LENGTH = 255K
}
