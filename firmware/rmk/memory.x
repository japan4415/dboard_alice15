/* Memory layout for Seeed Studio XIAO nRF52840 with SoftDevice S140 + Adafruit UF2 bootloader */
MEMORY
{
  FLASH : ORIGIN = 0x00027000, LENGTH = 0x000C1000
  RAM   : ORIGIN = 0x20020000, LENGTH = 0x00020000
}
