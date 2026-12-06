import DboardAlice15.Geometry
import DboardAlice15.Electrical

namespace DboardAlice15

/-- Board outline polygon (CCW, Y-up CAD coordinates in µm), extracted from Edge.Cuts. -/
def boardOutline : List Pt :=
  [ { x := -36470, y := 131280 }
  , { x := -36470, y := 36570 }
  , { x := 131530, y := 13040 }
  , { x := 147390, y := 13080 }
  , { x := 315350, y := 36560 }
  , { x := 315260, y := 131270 }
  ]

/-- Full 65-key layout and 10×8 matrix mapping for dboard_alice15 ver.1.1. -/
def allKeys : List KeySpec :=
  [
    { ref := "SW1", diodeRef := "D1", widthQtrU := 4, center := { x := 130660, y := 101830 }, angle := .degNeg15, row := 0, col := 0 }
  , { ref := "SW2", diodeRef := "D2", widthQtrU := 4, center := { x := 116560, y := 85930 }, angle := .degNeg15, row := 1, col := 0 }
  , { ref := "SW3", diodeRef := "D3", widthQtrU := 4, center := { x := 116200, y := 66370 }, angle := .degNeg15, row := 2, col := 0 }
  , { ref := "SW4", diodeRef := "D4", widthQtrU := 4, center := { x := 120470, y := 45590 }, angle := .degNeg15, row := 3, col := 0 }
  , { ref := "SW5", diodeRef := "D5", widthQtrU := 11, center := { x := 108700, y := 29050 }, angle := .degNeg15, row := 4, col := 0 }
  , { ref := "SW6", diodeRef := "D6", widthQtrU := 11, center := { x := 170150, y := 29080 }, angle := .deg15, row := 5, col := 0 }
  , { ref := "SW7", diodeRef := "D7", widthQtrU := 4, center := { x := 158350, y := 45500 }, angle := .deg15, row := 6, col := 0 }
  , { ref := "SW8", diodeRef := "D8", widthQtrU := 4, center := { x := 162610, y := 66330 }, angle := .deg15, row := 7, col := 0 }
  , { ref := "SW9", diodeRef := "D9", widthQtrU := 4, center := { x := 153080, y := 83510 }, angle := .deg15, row := 8, col := 0 }
  , { ref := "SW10", diodeRef := "D10", widthQtrU := 4, center := { x := 157320, y := 104320 }, angle := .deg15, row := 9, col := 0 }
  , { ref := "SW11", diodeRef := "D11", widthQtrU := 4, center := { x := 112310, y := 106750 }, angle := .degNeg15, row := 0, col := 1 }
  , { ref := "SW12", diodeRef := "D12", widthQtrU := 4, center := { x := 98230, y := 90820 }, angle := .degNeg15, row := 1, col := 1 }
  , { ref := "SW13", diodeRef := "D13", widthQtrU := 4, center := { x := 97830, y := 71270 }, angle := .degNeg15, row := 2, col := 1 }
  , { ref := "SW14", diodeRef := "D14", widthQtrU := 4, center := { x := 102150, y := 50470 }, angle := .degNeg15, row := 3, col := 1 }
  , { ref := "SW15", diodeRef := "D15", widthQtrU := 4, center := { x := 176730, y := 50470 }, angle := .deg15, row := 6, col := 1 }
  , { ref := "SW16", diodeRef := "D16", widthQtrU := 4, center := { x := 180980, y := 71270 }, angle := .deg15, row := 7, col := 1 }
  , { ref := "SW17", diodeRef := "D17", widthQtrU := 4, center := { x := 171420, y := 88430 }, angle := .deg15, row := 8, col := 1 }
  , { ref := "SW18", diodeRef := "D18", widthQtrU := 4, center := { x := 175690, y := 109240 }, angle := .deg15, row := 9, col := 1 }
  , { ref := "SW19", diodeRef := "D19", widthQtrU := 4, center := { x := 93950, y := 111670 }, angle := .degNeg15, row := 0, col := 2 }
  , { ref := "SW20", diodeRef := "D20", widthQtrU := 4, center := { x := 79910, y := 95770 }, angle := .degNeg15, row := 1, col := 2 }
  , { ref := "SW21", diodeRef := "D21", widthQtrU := 4, center := { x := 79490, y := 76220 }, angle := .degNeg15, row := 2, col := 2 }
  , { ref := "SW22", diodeRef := "D22", widthQtrU := 4, center := { x := 83760, y := 55390 }, angle := .degNeg15, row := 3, col := 2 }
  , { ref := "SW23", diodeRef := "D23", widthQtrU := 5, center := { x := 71950, y := 38850 }, angle := .degNeg15, row := 4, col := 2 }
  , { ref := "SW24", diodeRef := "D24", widthQtrU := 5, center := { x := 206830, y := 38840 }, angle := .deg15, row := 5, col := 2 }
  , { ref := "SW25", diodeRef := "D25", widthQtrU := 4, center := { x := 195050, y := 55370 }, angle := .deg15, row := 6, col := 2 }
  , { ref := "SW26", diodeRef := "D26", widthQtrU := 4, center := { x := 199290, y := 76180 }, angle := .deg15, row := 7, col := 2 }
  , { ref := "SW27", diodeRef := "D27", widthQtrU := 4, center := { x := 189820, y := 93350 }, angle := .deg15, row := 8, col := 2 }
  , { ref := "SW28", diodeRef := "D28", widthQtrU := 4, center := { x := 194060, y := 114160 }, angle := .deg15, row := 9, col := 2 }
  , { ref := "SW29", diodeRef := "D29", widthQtrU := 4, center := { x := 75600, y := 116590 }, angle := .degNeg15, row := 0, col := 3 }
  , { ref := "SW30", diodeRef := "D30", widthQtrU := 4, center := { x := 61480, y := 100680 }, angle := .degNeg15, row := 1, col := 3 }
  , { ref := "SW31", diodeRef := "D31", widthQtrU := 4, center := { x := 61230, y := 81180 }, angle := .degNeg15, row := 2, col := 3 }
  , { ref := "SW32", diodeRef := "D32", widthQtrU := 4, center := { x := 65540, y := 60310 }, angle := .degNeg15, row := 3, col := 3 }
  , { ref := "SW33", diodeRef := "D33", widthQtrU := 4, center := { x := 213430, y := 60320 }, angle := .deg15, row := 6, col := 3 }
  , { ref := "SW34", diodeRef := "D34", widthQtrU := 4, center := { x := 217670, y := 81090 }, angle := .deg15, row := 7, col := 3 }
  , { ref := "SW35", diodeRef := "D35", widthQtrU := 4, center := { x := 208150, y := 98220 }, angle := .deg15, row := 8, col := 3 }
  , { ref := "SW36", diodeRef := "D36", widthQtrU := 4, center := { x := 212410, y := 119080 }, angle := .deg15, row := 9, col := 3 }
  , { ref := "SW37", diodeRef := "D37", widthQtrU := 4, center := { x := 55090, y := 121850 }, angle := .deg0, row := 0, col := 4 }
  , { ref := "SW38", diodeRef := "D38", widthQtrU := 4, center := { x := 234580, y := 63090 }, angle := .deg0, row := 6, col := 4 }
  , { ref := "SW39", diodeRef := "D39", widthQtrU := 4, center := { x := 238810, y := 82110 }, angle := .deg0, row := 7, col := 4 }
  , { ref := "SW40", diodeRef := "D40", widthQtrU := 4, center := { x := 231360, y := 102240 }, angle := .deg0, row := 8, col := 4 }
  , { ref := "SW41", diodeRef := "D41", widthQtrU := 4, center := { x := 233540, y := 121290 }, angle := .deg0, row := 9, col := 4 }
  , { ref := "SW42", diodeRef := "D42", widthQtrU := 4, center := { x := 36140, y := 120080 }, angle := .deg0, row := 0, col := 5 }
  , { ref := "SW43", diodeRef := "D43", widthQtrU := 4, center := { x := 40360, y := 101060 }, angle := .deg0, row := 1, col := 5 }
  , { ref := "SW44", diodeRef := "D44", widthQtrU := 4, center := { x := 40050, y := 82100 }, angle := .deg0, row := 2, col := 5 }
  , { ref := "SW45", diodeRef := "D45", widthQtrU := 4, center := { x := 44310, y := 63070 }, angle := .deg0, row := 3, col := 5 }
  , { ref := "SW46", diodeRef := "D46", widthQtrU := 5, center := { x := 41930, y := 44090 }, angle := .deg0, row := 4, col := 5 }
  , { ref := "SW47", diodeRef := "D47", widthQtrU := 4, center := { x := 253540, y := 44100 }, angle := .deg0, row := 5, col := 5 }
  , { ref := "SW48", diodeRef := "D48", widthQtrU := 4, center := { x := 253540, y := 63120 }, angle := .deg0, row := 6, col := 5 }
  , { ref := "SW49", diodeRef := "D49", widthQtrU := 4, center := { x := 257840, y := 82130 }, angle := .deg0, row := 7, col := 5 }
  , { ref := "SW50", diodeRef := "D50", widthQtrU := 4, center := { x := 250370, y := 101120 }, angle := .deg0, row := 8, col := 5 }
  , { ref := "SW51", diodeRef := "D51", widthQtrU := 4, center := { x := 252520, y := 120080 }, angle := .deg0, row := 9, col := 5 }
  , { ref := "SW52", diodeRef := "D52", widthQtrU := 4, center := { x := 17140, y := 120080 }, angle := .deg0, row := 0, col := 6 }
  , { ref := "SW53", diodeRef := "D53", widthQtrU := 6, center := { x := 16620, y := 101060 }, angle := .deg0, row := 1, col := 6 }
  , { ref := "SW54", diodeRef := "D54", widthQtrU := 7, center := { x := 13910, y := 82060 }, angle := .deg0, row := 2, col := 6 }
  , { ref := "SW55", diodeRef := "D55", widthQtrU := 9, center := { x := 13410, y := 63090 }, angle := .deg0, row := 3, col := 6 }
  , { ref := "SW56", diodeRef := "D56", widthQtrU := 5, center := { x := 18140, y := 44110 }, angle := .deg0, row := 4, col := 6 }
  , { ref := "SW57", diodeRef := "D57", widthQtrU := 4, center := { x := 272480, y := 44070 }, angle := .deg0, row := 5, col := 6 }
  , { ref := "SW58", diodeRef := "D58", widthQtrU := 4, center := { x := 272570, y := 63070 }, angle := .deg0, row := 6, col := 6 }
  , { ref := "SW59", diodeRef := "D59", widthQtrU := 4, center := { x := 269350, y := 101060 }, angle := .deg0, row := 8, col := 6 }
  , { ref := "SW60", diodeRef := "D60", widthQtrU := 4, center := { x := -6840, y := 121810 }, angle := .deg0, row := 0, col := 7 }
  , { ref := "SW63", diodeRef := "D63", widthQtrU := 4, center := { x := 291550, y := 44080 }, angle := .deg0, row := 5, col := 7 }
  , { ref := "SW64", diodeRef := "D64", widthQtrU := 7, center := { x := 298730, y := 63060 }, angle := .deg0, row := 6, col := 7 }
  , { ref := "SW65", diodeRef := "D65", widthQtrU := 9, center := { x := 288790, y := 82090 }, angle := .deg0, row := 7, col := 7 }
  , { ref := "SW66", diodeRef := "D66", widthQtrU := 6, center := { x := 293140, y := 101060 }, angle := .deg0, row := 8, col := 7 }
  , { ref := "SW67", diodeRef := "D67", widthQtrU := 8, center := { x := 281070, y := 120080 }, angle := .deg0, row := 9, col := 7 }
  ]

/-- Raytac MDBT50Q-1MV2 chip antenna Keep-Out Zone (no copper, no switches, no LiPo, no other components). -/
def bleAntennaKeepOut : KeepOutZone :=
  { name     := "MDBT50Q_BLE_Antenna_KeepOut"
  , center   := { x := -33500, y := 98000 }
  , widthUm  := 5500
  , heightUm := 14500
  }

/-- Non-key electronic components for ver.3 single-side Top Economic PCBA (USB-C + 1S thin LiPo + ZMK).
    All soldered SMD components sit on `.top` for JLCPCB Economic single-side PCBA ($8.18 setup).
    Only non-soldered `BAT1` (plug-in LiPo) and bare copper pads `J3` (SWD) sit on `.bottom`. -/
def nonKeyComponents : List ComponentSpec :=
  [ { ref := "U1",   part := "MDBT50Q_1MV2",    lcsc := "C5118826",  center := { x := -28000, y := 98000  }, widthUm := 15500, heightUm := 10500, angle := .deg0, side := .top }
  , { ref := "J1",   part := "TYPE_C_31_M_12",  lcsc := "C165948",   center := { x := -26000, y := 127000 }, widthUm := 9000,  heightUm := 7350,  angle := .deg0, side := .top }
  , { ref := "U2",   part := "USBLC6_2SC6",     lcsc := "C2827654",  center := { x := -26000, y := 119500 }, widthUm := 3000,  heightUm := 3000,  angle := .deg0, side := .top }
  , { ref := "K1",   part := "MSK12C02_PWR_SW", lcsc := "C431540",   center := { x := -34800, y := 115000 }, widthUm := 2700,  heightUm := 6700,  angle := .deg0, side := .top }
  , { ref := "PMU",  part := "MCP73831_AP2112", lcsc := "C424093",   center := { x := -24000, y := 111500 }, widthUm := 8000,  heightUm := 6000,  angle := .deg0, side := .top }
  , { ref := "SW68", part := "Reset_Switch",    lcsc := "C318884",   center := { x := -20000, y := 118000 }, widthUm := 4500,  heightUm := 3500,  angle := .deg0, side := .top }
  , { ref := "J2",   part := "JST_PH_2P",       lcsc := "C54582899", center := { x := -13500, y := 98000  }, widthUm := 7600,  heightUm := 5600,  angle := .deg0, side := .top }
  , { ref := "D68",  part := "Logo_LED",        lcsc := "C2286",     center := { x := -22210, y := 48030  }, widthUm := 5000,  heightUm := 5000,  angle := .deg0, side := .top }
  , { ref := "R1",   part := "R_0603_100R",     lcsc := "C22775",    center := { x := -17500, y := 48030  }, widthUm := 1600,  heightUm := 3200,  angle := .deg0, side := .top }
  , { ref := "BAT1", part := "LiPo_381634",     lcsc := "LIPO-250",  center := { x := -24500, y := 64000  }, widthUm := 16000, heightUm := 34000, angle := .deg0, side := .bottom }
  , { ref := "J3",   part := "SWD_4P_PADS",     lcsc := "SWD-4P",    center := { x := -23000, y := 98000  }, widthUm := 8000,  heightUm := 2500,  angle := .deg0, side := .bottom }
  ]

/-- Verified Raytac MDBT50Q-1MV2 (nRF52840, 61-pad) pin assignments for ECAD and ZMK Devicetree. -/
def mcuPinBindings : List McuPinBinding :=
  [ { netName := "GND",      padNum := 1,  nrfName := "GND",        zmkPort := "",      zmkPin := 0  }
  , { netName := "GND",      padNum := 2,  nrfName := "GND",        zmkPort := "",      zmkPin := 0  }
  , { netName := "vbat_adc", padNum := 11, nrfName := "P0.02/AIN0", zmkPort := "gpio0", zmkPin := 2  }
  , { netName := "GND",      padNum := 15, nrfName := "GND",        zmkPort := "",      zmkPin := 0  }
  , { netName := "row0",     padNum := 20, nrfName := "P0.04",      zmkPort := "gpio0", zmkPin := 4  }
  , { netName := "row1",     padNum := 21, nrfName := "P0.05",      zmkPort := "gpio0", zmkPin := 5  }
  , { netName := "row2",     padNum := 22, nrfName := "P0.06",      zmkPort := "gpio0", zmkPin := 6  }
  , { netName := "row3",     padNum := 23, nrfName := "P0.07",      zmkPort := "gpio0", zmkPin := 7  }
  , { netName := "row4",     padNum := 24, nrfName := "P0.08",      zmkPort := "gpio0", zmkPin := 8  }
  , { netName := "row5",     padNum := 25, nrfName := "P1.08",      zmkPort := "gpio1", zmkPin := 8  }
  , { netName := "row6",     padNum := 26, nrfName := "P1.09",      zmkPort := "gpio1", zmkPin := 9  }
  , { netName := "row7",     padNum := 27, nrfName := "P0.11",      zmkPort := "gpio0", zmkPin := 11 }
  , { netName := "VDD",      padNum := 28, nrfName := "VDD",        zmkPort := "",      zmkPin := 0  }
  , { netName := "VDD",      padNum := 30, nrfName := "VDDH",       zmkPort := "",      zmkPin := 0  }
  , { netName := "VBUS",     padNum := 31, nrfName := "VBUS",       zmkPort := "",      zmkPin := 0  }
  , { netName := "usb_dm",   padNum := 34, nrfName := "D-",         zmkPort := "",      zmkPin := 0  }
  , { netName := "usb_dp",   padNum := 35, nrfName := "D+",         zmkPort := "",      zmkPin := 0  }
  , { netName := "row8",     padNum := 36, nrfName := "P0.14",      zmkPort := "gpio0", zmkPin := 14 }
  , { netName := "row9",     padNum := 37, nrfName := "P0.13",      zmkPort := "gpio0", zmkPin := 13 }
  , { netName := "col0",     padNum := 38, nrfName := "P0.16",      zmkPort := "gpio0", zmkPin := 16 }
  , { netName := "col1",     padNum := 39, nrfName := "P0.15",      zmkPort := "gpio0", zmkPin := 15 }
  , { netName := "reset",    padNum := 40, nrfName := "P0.18/nRST", zmkPort := "gpio0", zmkPin := 18 }
  , { netName := "col2",     padNum := 41, nrfName := "P0.17",      zmkPort := "gpio0", zmkPin := 17 }
  , { netName := "col3",     padNum := 42, nrfName := "P0.19",      zmkPort := "gpio0", zmkPin := 19 }
  , { netName := "col4",     padNum := 43, nrfName := "P0.21",      zmkPort := "gpio0", zmkPin := 21 }
  , { netName := "col5",     padNum := 44, nrfName := "P0.20",      zmkPort := "gpio0", zmkPin := 20 }
  , { netName := "col6",     padNum := 45, nrfName := "P0.23",      zmkPort := "gpio0", zmkPin := 23 }
  , { netName := "col7",     padNum := 46, nrfName := "P0.22",      zmkPort := "gpio0", zmkPin := 22 }
  , { netName := "led_ctrl", padNum := 47, nrfName := "P1.00",      zmkPort := "gpio1", zmkPin := 0  }
  , { netName := "swdio",    padNum := 51, nrfName := "SWDIO",      zmkPort := "",      zmkPin := 0  }
  , { netName := "swdclk",   padNum := 53, nrfName := "SWDCLK",     zmkPort := "",      zmkPin := 0  }
  ]

/-- Ver.3 ultra-slim 3D-printed one-piece gasket-mount case specification (MDBT50Q onboard + 5 deg tilt).
    Outer width = 351.82 + 2 * 9.0 = 369.82 mm (< 370 mm JLC3DP MJF PA12-HP Nylon build bed limit!). -/
def gasketCaseSpec : GasketCaseSpec :=
  { typingTiltDeg             := 5
  , bottomFloorMinUm          := 2500   -- 2.5 mm uniform floor + 3.0 mm anti-warp ribs (ideal for MJF PA12)
  , underPcbCavityUm          := 6000   -- 3.8 mm thin LiPo + 1.5 mm gasket travel + 0.7 mm margin
  , pcbThicknessUm            := 1600
  , switchPlateGapUm          := 3500
  , topPlateUm                := 1500   -- separate 1.5 mm Aluminum 5052 / FR4 switch plate
  , topBezelAbovePlateUm      := 6000   -- slimmed down by 1.5 mm vs ver.2 (no 8.5 mm Pro Micro!)
  , electronicsDeckUm         := 2000   -- 2.0 mm top cover deck over MDBT50Q & USB-C bay
  , gasketUncompressedUm      := 3000   -- 3.0 mm PORON / silicone foam strip
  , gasketCompressedUm        := 2000   -- 2.0 mm compressed (33.3% compression)
  , gasketMaxTravelUm         := 1500
  , solderPinDepthUm          := 3300
  , lipoThicknessUm           := 3800   -- 381634 / 301535 thin 1S LiPo (250 mAh)
  , onboardMaxTopHeightUm     := 3200   -- USB-C receptacle (3.2 mm) > MDBT50Q (2.05 mm)
  , wallMarginUm              := 9000   -- 0.8 mm clearance + 4.0 mm gasket seat + 4.2 mm outer wall -> 369.82 mm (< 370 mm MJF!)
  , pcbClearanceUm            := 800
  , gasketTabProtrusionUm     := 4800
  , gasketTabWidthUm          := 18000
  , m3InsertHoleDiaUm         := 4200   -- M3 brass heat-set insert bore (Ø4.2 mm)
  , m3InsertRadiusFromBoardUm := 4900   -- centered in wall -> >= 2.0 mm solid wall each side
  , usbCutoutWidthUm          := 14000
  , usbCutoutHeightUm         := 8000
  , pwrSwCutoutWidthUm        := 9000
  , pwrSwCutoutHeightUm       := 5000
  }

/-- Electrical specifications for ver.3 MDBT50Q-1MV2 + 1S LiPo + USB-C. -/
def electricalSpec : ElectricalSpec :=
  { matrixRows         := 10
  , matrixCols         := 8
  , mcuPadCount        := 61
  , vddMv              := 3300
  , vddMinMv           := 1700
  , vddMaxMv           := 3600
  , lipoFullMv         := 4200
  , lipoChargeMa       := 100   -- 0.4C safe charge rate for 250 mAh thin LiPo
  , lipoCapacityMah    := 250
  , vbatDivTopKohm     := 1000  -- 1.0 MΩ / 2.0 MΩ Basic divider -> 2.80 V @ 4.2 V (<= 3.1 V safe, 1.40 uA)
  , vbatDivBotKohm     := 2000
  , adcMaxMv           := 3300
  , ledVfMv            := 2000
  , ledResistorDeciOhm := 1000  -- 100.0 Ω -> 13.0 mA @ 3.3 V (GPIO-switched by P1.00)
  , ledMinMa           := 5
  , ledMaxMa           := 20
  }

end DboardAlice15
