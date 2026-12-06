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

/-- Non-key electronic components for ver.2 wired Pro Micro:
    - U1 (Pro Micro 24-pin) moved to rear-left edge so USB-C exits directly through the rear case wall
    - SW68 (Reset tactile switch) placed below U1 (accessible via bottom case pinhole)
    - D68 (Logo LED) + R1 (150 ohm, dual 3.3V/5.0V safe)
    - Battery holders (BC1/BC2) and power slide switch (K1) removed for wired-only operation. -/
def nonKeyComponents : List ComponentSpec :=
  [ { ref := "U1",   part := "ProMicro_24pin", center := { x := -26000, y := 114000 }, widthUm := 18000, heightUm := 33000, angle := .deg0, side := .top }
  , { ref := "SW68", part := "Reset_Switch",   center := { x := -26000, y := 90000  }, widthUm := 4500,  heightUm := 3500,  angle := .deg0, side := .bottom }
  , { ref := "D68",  part := "Logo_LED",       center := { x := -22210, y := 48030  }, widthUm := 5000,  heightUm := 5000,  angle := .deg0, side := .top }
  , { ref := "R1",   part := "R_1206_150R",    center := { x := -12680, y := 52273  }, widthUm := 1600,  heightUm := 3200,  angle := .deg0, side := .bottom }
  ]

/-- Wired 24-pin Pro Micro (U1) pin assignments (pins 1..24; BLE battery pins 25/26 removed). -/
def mcuPinBindings : List McuPinBinding :=
  [
    { netName := "row4", pinNum := 1 }
  , { netName := "row5", pinNum := 2 }
  , { netName := "GND", pinNum := 3 }
  , { netName := "GND", pinNum := 4 }
  , { netName := "row6", pinNum := 5 }
  , { netName := "row3", pinNum := 6 }
  , { netName := "row2", pinNum := 7 }
  , { netName := "col7", pinNum := 8 }
  , { netName := "col6", pinNum := 9 }
  , { netName := "col5", pinNum := 10 }
  , { netName := "col4", pinNum := 11 }
  , { netName := "col3", pinNum := 12 }
  , { netName := "col0", pinNum := 13 }
  , { netName := "col1", pinNum := 14 }
  , { netName := "col2", pinNum := 15 }
  , { netName := "row7", pinNum := 16 }
  , { netName := "row1", pinNum := 17 }
  , { netName := "row8", pinNum := 18 }
  , { netName := "row0", pinNum := 19 }
  , { netName := "row9", pinNum := 20 }
  , { netName := "VCC", pinNum := 21 }
  , { netName := "reset", pinNum := 22 }
  , { netName := "GND", pinNum := 23 }
  ]

/-- 3D-printed one-piece gasket-mount case specification (5 deg tilt, M3 heat-set inserts, 3->2 mm gaskets). -/
def gasketCaseSpec : GasketCaseSpec :=
  { typingTiltDeg             := 5
  , bottomFloorMinUm          := 3000
  , underPcbCavityUm          := 6000   -- 3.3 mm solder pins + 1.5 mm gasket travel + 1.2 mm margin
  , pcbThicknessUm            := 1600
  , switchPlateGapUm          := 3500
  , topPlateUm                := 1500   -- separate 1.5 mm FR4 / aluminum / acrylic switch plate
  , topBezelAbovePlateUm      := 7500   -- 2.0 mm upper compressed gasket + 5.5 mm keycap bezel
  , electronicsDeckUm         := 2000   -- 2.0 mm integrated top deck hiding Pro Micro bay
  , gasketUncompressedUm      := 3000   -- 3.0 mm PORON / silicone foam strip
  , gasketCompressedUm        := 2000   -- 2.0 mm compressed (33.3% compression)
  , gasketMaxTravelUm         := 1500
  , solderPinDepthUm          := 3300
  , proMicroHeightUm          := 8500
  , wallMarginUm              := 11000  -- 1.0 mm clearance + 5.0 mm gasket seat + 5.0 mm outer wall
  , pcbClearanceUm            := 1000
  , gasketTabProtrusionUm     := 6000
  , gasketTabWidthUm          := 18000
  , m3InsertHoleDiaUm         := 4200   -- M3 brass heat-set insert bore (Ø4.2 mm)
  , m3InsertRadiusFromBoardUm := 5500   -- centered in wall -> >= 2.4 mm solid wall each side
  , usbCutoutWidthUm          := 14000
  , usbCutoutHeightUm         := 9000
  }

/-- Electrical specifications for ver.2 wired Pro Micro (safe for both 3.3V and 5.0V rails). -/
def electricalSpec : ElectricalSpec :=
  { matrixRows         := 10
  , matrixCols         := 8
  , mcuPinCount        := 24
  , vcc3v3Mv           := 3300
  , vcc5v0Mv           := 5000
  , ledVfMv            := 2000
  , ledResistorDeciOhm := 1500  -- 150.0 Ω (8.67 mA @ 3.3V, 20.0 mA @ 5.0V)
  , ledMinMa           := 5
  , ledMaxMa           := 25
  }

end DboardAlice15
