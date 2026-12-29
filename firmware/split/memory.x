/* Adafruit nRF52 bootloader, MBR only. Reserve 0xe0000..0xe8000 for RMK. */
MEMORY
{
  FLASH : ORIGIN = 0x00001000, LENGTH = 0xDF000
  RAM   : ORIGIN = 0x20000008, LENGTH = 255K
}
