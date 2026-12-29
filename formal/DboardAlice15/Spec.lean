import DboardAlice15.Geometry
import DboardAlice15.Electrical

namespace DboardAlice15

/-- The rear edge is straight except for a 12 mm USB-C extension. Build the
    outside contour and its two overlapping convex regions from the same points. -/
def rearY : Int := 131280
-- Match the Esc and Enter side margins to 0.01 mm. The front corner
-- stays on the original sloped edge, rounded to the nearest micrometre.
def rightX : Int := 310330
def bodyOutline : List Pt :=
  [ ⟨-16470, rearY⟩, ⟨-16470, 33760⟩, ⟨131530, 13040⟩,
    ⟨147390, 13080⟩, ⟨rightX, 35858⟩, ⟨rightX, rearY⟩ ]

def rearRight : Pt := ⟨171000, rearY⟩
def rearLeft : Pt := ⟨79000, rearY⟩
def raisedEdge : List Pt :=
  [rearRight, ⟨157000, rearY + 12000⟩, ⟨87000, rearY + 12000⟩, rearLeft]
def boardOutline : List Pt := bodyOutline ++ raisedEdge

-- Virtual intersections above still locate the plate, gaskets and case.
-- Only the PCB has these tangent fillets, in µm.
def pcbOuterRadius : Int := 2500
def pcbInnerRadius : Int := 1500

def pcbCornerRadius (prev vertex next : Pt) : Int :=
  if cross2 prev vertex next > 0 then pcbOuterRadius else pcbInnerRadius

/-- Extend the rear trapezoid into the body to cover parts straddling the
    join. The lower two vertices are certified inside the main body. -/
def overlapCorners : List Pt := [⟨rearLeft.x, 117000⟩, ⟨rearRight.x, 117000⟩]
def electronicsOutline : List Pt := overlapCorners ++ raisedEdge

def insideBoard (margin : Int) (box : OBB) : Bool :=
  -- The two concave fillets only add material at the join.
  insideRoundedConvex bodyOutline pcbOuterRadius margin box ||
  insideRoundedConvex electronicsOutline pcbOuterRadius margin box

/-- SW5 shrinks by 0.5U. Project half of that change along the -15° key
    axis so the right edge stays fixed to the nearest micrometre. -/
def leftSpaceCenter : Pt := ⟨108700 + 4600, 29050 - 1233⟩

/-- ANSI 104-key donors, retaining the 65-key 10×8 matrix and dual B keys. -/
def allKeys : List KeySpec :=
  [
    { ref := "SW1", diodeRef := "D1", widthQtrU := 4, center := { x := 130660, y := 101830 }, angle := .degNeg15, row := 0, col := 0 }
  , { ref := "SW2", diodeRef := "D2", widthQtrU := 4, center := { x := 116560, y := 85930 }, angle := .degNeg15, row := 0, col := 1 }
  , { ref := "SW3", diodeRef := "D3", widthQtrU := 4, center := { x := 116200, y := 66370 }, angle := .degNeg15, row := 0, col := 2 }
  , { ref := "SW4", diodeRef := "D4", widthQtrU := 4, center := { x := 120470, y := 45590 }, angle := .degNeg15, row := 0, col := 3 }
  , { ref := "SW5", diodeRef := "D5", widthQtrU := 9, center := leftSpaceCenter, angle := .degNeg15, row := 0, col := 4 }
  , { ref := "SW6", diodeRef := "D6", widthQtrU := 11, center := { x := 170150, y := 29080 }, angle := .deg15, row := 0, col := 5 }
  , { ref := "SW7", diodeRef := "D7", widthQtrU := 4, center := { x := 158350, y := 45500 }, angle := .deg15, row := 0, col := 6 }
  , { ref := "SW8", diodeRef := "D8", widthQtrU := 4, center := { x := 162610, y := 66330 }, angle := .deg15, row := 0, col := 7 }
  , { ref := "SW9", diodeRef := "D9", widthQtrU := 4, center := { x := 153080, y := 83510 }, angle := .deg15, row := 0, col := 8 }
  , { ref := "SW10", diodeRef := "D10", widthQtrU := 4, center := { x := 157320, y := 104320 }, angle := .deg15, row := 0, col := 9 }
  , { ref := "SW11", diodeRef := "D11", widthQtrU := 4, center := { x := 112310, y := 106750 }, angle := .degNeg15, row := 1, col := 0 }
  , { ref := "SW12", diodeRef := "D12", widthQtrU := 4, center := { x := 98230, y := 90820 }, angle := .degNeg15, row := 1, col := 1 }
  , { ref := "SW13", diodeRef := "D13", widthQtrU := 4, center := { x := 97830, y := 71270 }, angle := .degNeg15, row := 1, col := 2 }
  , { ref := "SW14", diodeRef := "D14", widthQtrU := 4, center := { x := 102150, y := 50470 }, angle := .degNeg15, row := 1, col := 3 }
  , { ref := "SW15", diodeRef := "D15", widthQtrU := 4, center := { x := 176730, y := 50470 }, angle := .deg15, row := 1, col := 6 }
  , { ref := "SW16", diodeRef := "D16", widthQtrU := 4, center := { x := 180980, y := 71270 }, angle := .deg15, row := 1, col := 7 }
  , { ref := "SW17", diodeRef := "D17", widthQtrU := 4, center := { x := 171420, y := 88430 }, angle := .deg15, row := 1, col := 8 }
  , { ref := "SW18", diodeRef := "D18", widthQtrU := 4, center := { x := 175690, y := 109240 }, angle := .deg15, row := 1, col := 9 }
  , { ref := "SW19", diodeRef := "D19", widthQtrU := 4, center := { x := 93950, y := 111670 }, angle := .degNeg15, row := 2, col := 0 }
  , { ref := "SW20", diodeRef := "D20", widthQtrU := 4, center := { x := 79910, y := 95770 }, angle := .degNeg15, row := 2, col := 1 }
  , { ref := "SW21", diodeRef := "D21", widthQtrU := 4, center := { x := 79490, y := 76220 }, angle := .degNeg15, row := 2, col := 2 }
  , { ref := "SW22", diodeRef := "D22", widthQtrU := 4, center := { x := 83760, y := 55390 }, angle := .degNeg15, row := 2, col := 3 }
  , { ref := "SW23", diodeRef := "D23", widthQtrU := 5, center := { x := 81150, y := 36385 }, angle := .degNeg15, row := 2, col := 4 }
  , { ref := "SW24", diodeRef := "D24", widthQtrU := 5, center := { x := 206830, y := 38840 }, angle := .deg15, row := 2, col := 5 }
  , { ref := "SW25", diodeRef := "D25", widthQtrU := 4, center := { x := 195050, y := 55370 }, angle := .deg15, row := 2, col := 6 }
  , { ref := "SW26", diodeRef := "D26", widthQtrU := 4, center := { x := 199290, y := 76180 }, angle := .deg15, row := 2, col := 7 }
  , { ref := "SW27", diodeRef := "D27", widthQtrU := 4, center := { x := 189820, y := 93350 }, angle := .deg15, row := 2, col := 8 }
  , { ref := "SW28", diodeRef := "D28", widthQtrU := 4, center := { x := 194060, y := 114160 }, angle := .deg15, row := 2, col := 9 }
  , { ref := "SW29", diodeRef := "D29", widthQtrU := 4, center := { x := 75600, y := 116590 }, angle := .degNeg15, row := 3, col := 0 }
  , { ref := "SW30", diodeRef := "D30", widthQtrU := 4, center := { x := 61480, y := 100680 }, angle := .degNeg15, row := 3, col := 1 }
  , { ref := "SW31", diodeRef := "D31", widthQtrU := 4, center := { x := 61230, y := 81180 }, angle := .degNeg15, row := 3, col := 2 }
  , { ref := "SW32", diodeRef := "D32", widthQtrU := 4, center := { x := 65540, y := 60310 }, angle := .degNeg15, row := 3, col := 3 }
  , { ref := "SW33", diodeRef := "D33", widthQtrU := 4, center := { x := 213430, y := 60320 }, angle := .deg15, row := 3, col := 6 }
  , { ref := "SW34", diodeRef := "D34", widthQtrU := 4, center := { x := 217670, y := 81090 }, angle := .deg15, row := 3, col := 7 }
  , { ref := "SW35", diodeRef := "D35", widthQtrU := 4, center := { x := 208150, y := 98220 }, angle := .deg15, row := 3, col := 8 }
  , { ref := "SW36", diodeRef := "D36", widthQtrU := 4, center := { x := 212410, y := 119080 }, angle := .deg15, row := 3, col := 9 }
  , { ref := "SW37", diodeRef := "D37", widthQtrU := 4, center := { x := 55090, y := 121850 }, angle := .deg0, row := 4, col := 0 }
  , { ref := "SW38", diodeRef := "D38", widthQtrU := 4, center := { x := 234580, y := 63090 }, angle := .deg0, row := 4, col := 6 }
  , { ref := "SW39", diodeRef := "D39", widthQtrU := 4, center := { x := 238810, y := 82110 }, angle := .deg0, row := 4, col := 7 }
  , { ref := "SW40", diodeRef := "D40", widthQtrU := 4, center := { x := 231360, y := 102240 }, angle := .deg0, row := 4, col := 8 }
  , { ref := "SW41", diodeRef := "D41", widthQtrU := 4, center := { x := 233540, y := 121290 }, angle := .deg0, row := 4, col := 9 }
  , { ref := "SW42", diodeRef := "D42", widthQtrU := 4, center := { x := 36140, y := 120080 }, angle := .deg0, row := 5, col := 0 }
  , { ref := "SW43", diodeRef := "D43", widthQtrU := 4, center := { x := 40360, y := 101060 }, angle := .deg0, row := 5, col := 1 }
  , { ref := "SW44", diodeRef := "D44", widthQtrU := 4, center := { x := 40050, y := 82100 }, angle := .deg0, row := 5, col := 2 }
  , { ref := "SW45", diodeRef := "D45", widthQtrU := 4, center := { x := 44310, y := 63070 }, angle := .deg0, row := 5, col := 3 }
  , { ref := "SW46", diodeRef := "D46", widthQtrU := 5, center := { x := 41930, y := 44090 }, angle := .deg0, row := 5, col := 4 }
  , { ref := "SW47", diodeRef := "D47", widthQtrU := 4, center := { x := 253540, y := 44100 }, angle := .deg0, row := 5, col := 5 }
  , { ref := "SW48", diodeRef := "D48", widthQtrU := 4, center := { x := 253540, y := 63120 }, angle := .deg0, row := 5, col := 6 }
  , { ref := "SW49", diodeRef := "D49", widthQtrU := 4, center := { x := 257840, y := 82130 }, angle := .deg0, row := 5, col := 7 }
  , { ref := "SW50", diodeRef := "D50", widthQtrU := 4, center := { x := 250370, y := 101120 }, angle := .deg0, row := 5, col := 8 }
  , { ref := "SW51", diodeRef := "D51", widthQtrU := 4, center := { x := 252520, y := 120080 }, angle := .deg0, row := 5, col := 9 }
  , { ref := "SW52", diodeRef := "D52", widthQtrU := 4, center := { x := 17140, y := 120080 }, angle := .deg0, row := 6, col := 0 }
  , { ref := "SW53", diodeRef := "D53", widthQtrU := 6, center := { x := 16620, y := 101060 }, angle := .deg0, row := 6, col := 1 }
  , { ref := "SW54", diodeRef := "D54", widthQtrU := 7, center := { x := 13910, y := 82060 }, angle := .deg0, row := 6, col := 2 }
  , { ref := "SW55", diodeRef := "D55", widthQtrU := 8, center := { x := 13410, y := 63090 }, angle := .deg0, row := 6, col := 3 }
  , { ref := "SW56", diodeRef := "D56", widthQtrU := 5, center := { x := 18140, y := 44110 }, angle := .deg0, row := 6, col := 4 }
  , { ref := "SW57", diodeRef := "D57", widthQtrU := 4, center := { x := 272480, y := 44070 }, angle := .deg0, row := 6, col := 5 }
  , { ref := "SW58", diodeRef := "D58", widthQtrU := 4, center := { x := 272570, y := 63070 }, angle := .deg0, row := 6, col := 6 }
  , { ref := "SW59", diodeRef := "D59", widthQtrU := 4, center := { x := 269350, y := 101060 }, angle := .deg0, row := 6, col := 8 }
  , { ref := "SW60", diodeRef := "D60", widthQtrU := 4, center := { x := -6840, y := 121810 }, angle := .deg0, row := 7, col := 0 }
  , { ref := "SW63", diodeRef := "D63", widthQtrU := 4, center := { x := 291550, y := 44080 }, angle := .deg0, row := 7, col := 5 }
  , { ref := "SW64", diodeRef := "D64", widthQtrU := 5, center := { x := 293968, y := 63060 }, angle := .deg0, row := 7, col := 6 }
  , { ref := "SW65", diodeRef := "D65", widthQtrU := 9, center := { x := 288790, y := 82090 }, angle := .deg0, row := 7, col := 7 }
  , { ref := "SW66", diodeRef := "D66", widthQtrU := 6, center := { x := 293140, y := 101060 }, angle := .deg0, row := 7, col := 8 }
  , { ref := "SW67", diodeRef := "D67", widthQtrU := 8, center := { x := 281070, y := 120080 }, angle := .deg0, row := 7, col := 9 }
  ]

/-- U1 in the raised rear edge, with the same USB-C setback as ver.4. -/
def xiaoCenter : Pt := ⟨141900, rearY + 12000 - 11280⟩

/-- Seeed Studio XIAO nRF52840 onboard BLE chip antenna Keep-Out Zone (bottom end of XIAO at y ≈ 121.5 mm).
    No copper, no switches, no LiPo, no other components inside keep-out margin. -/
def bleAntennaKeepOut : KeepOutZone :=
  { name     := "XIAO_BLE_Antenna_KeepOut"
  , center   := { x := xiaoCenter.x - 2500, y := xiaoCenter.y - 10500 }
  , widthUm  := 10000
  , heightUm := 4000
  }

/-- Non-key electronic components for ver.5 single-side Top Economic PCBA (Seeed XIAO nRF52840 + 2x 74HC595D).
    Every soldered SMD component sits on `.top` (Extended: ONLY K1 + J2, or +U1 if JLCPCB mounts in-stock XIAO).
    Only non-soldered plug-in `BAT1` (381634 thin LiPo) sits on `.bottom`. -/
def nonKeyComponents : List ComponentSpec :=
  [ { ref := "U1",   part := "XIAO_nRF52840",      lcsc := "C17209540", center := xiaoCenter, widthUm := 17800, heightUm := 21000, angle := .deg0, side := .top }
  -- Conservative PCM12SMTR envelope including side tabs. The actuator uses a separate access cutout.
  , { ref := "K1",   part := "PCM12SMTR_PWR_SW",   lcsc := "C221841",   center := ⟨-14400, 97000⟩, widthUm := 2800,  heightUm := 8000,  angle := .deg0, side := .top }
  , { ref := "U2",   part := "74HC595D_COL0_7",    lcsc := "C5947",     center := ⟨138400, 66500⟩, widthUm := 6000,  heightUm := 10000, angle := .deg0, side := .top }
  , { ref := "U3",   part := "74HC595D_COL8_9",    lcsc := "C5947",     center := ⟨139400, 49500⟩, widthUm := 6000,  heightUm := 10000, angle := .deg0, side := .top }
  -- J2's footprint origin is offset from the housing centre. Include the mounting pads
  -- (±4.10 mm X, ±4.60 mm Y) in the envelope. 5.6 mm is the Z height.
  , { ref := "J2",   part := "XY_S2B_PH_SM4_TB",   lcsc := "C54582899", center := ⟨96600, 135000⟩, widthUm := 8200,  heightUm := 9200,  angle := .deg0, side := .top }
  , { ref := "BAT1", part := "LiPo_381634",        lcsc := "LIPO-250",  center := ⟨113000, 133000⟩, widthUm := 34000, heightUm := 16000, angle := .deg0, side := .bottom }
  ]

/-- Top-side parts below the plate. Angles are CCW in the same frame as the keys. -/
structure PcbPlacement where
  ref : String
  center : Pt
  angle : KeyAngle
  widthUm : Int
  heightUm : Int

/-- Include the lands in the envelope for the small parts and test points. -/
def PcbPlacement.bounds (p : PcbPlacement) : OBB :=
  obbFromCenter p.center p.widthUm p.heightUm p.angle

/-- Each SOD-123 sits in the gap below its switch, with its anode aligned to
    the Alps pin. Rotate the local offset with the switch, including ±15° keys. -/
def diodePlacement (k : KeySpec) : PcbPlacement :=
  let (cs, sn) := k.angle.cosSin10000
  let dx := 850
  -- D63 is next to the sloped lower edge of the PCB.
  let dy := if k.diodeRef == "D63" then -8700 else -9300
  { ref := k.diodeRef
    center := { x := k.center.x + (dx * cs - dy * sn) / 10000
                y := k.center.y + (dx * sn + dy * cs) / 10000 }
    angle := k.angle, widthUm := 4200, heightUm := 2000 }

def pcbPlacements : List PcbPlacement :=
  allKeys.map diodePlacement ++
  [ ⟨"C1",  ⟨141650, 73050⟩, .deg0,     2450, 1000⟩
  , ⟨"C2",  ⟨142650, 56050⟩, .deg0,     2450, 1000⟩
  , ⟨"C3",  ⟨153100, 133765⟩, .degNeg90, 2450, 1000⟩
  , ⟨"TP1", ⟨153100, 140000⟩, .deg0,     1000, 1000⟩
  , ⟨"TP2", ⟨125500, 140500⟩, .deg0,     1000, 1000⟩
  , ⟨"TP3", ⟨129000, 140500⟩, .deg0,     1000, 1000⟩
  , ⟨"TP4", ⟨130700, 137000⟩, .deg0,     1000, 1000⟩
  , ⟨"TP5", ⟨152700, 122500⟩, .deg0,     1000, 1000⟩
  ]

/-- KiCad sheet coordinates (µm) of CAD (0, 0). Invert Y when placing. -/
def pcbOrigin : Pt := ⟨70000, 220000⟩

/-- Verified Seeed Studio XIAO nRF52840 (14 castellated pins + 2 underside BAT pads = 16 pads) pin assignments.
    D0..D7 (pads 1..8) = 8 matrix row inputs (Embassy async Pull::Down),
    D8/D9/D10 (pads 9..11) = SPI SCK / Latch (RCLK) / MOSI driving 2x 74HC595D (10 cols). -/
def mcuPinBindings : List McuPinBinding :=
  [ { netName := "row0",      padNum := 1,  nrfName := "P0.02/D0",  zmkPort := "gpio0", zmkPin := 2  }
  , { netName := "row1",      padNum := 2,  nrfName := "P0.03/D1",  zmkPort := "gpio0", zmkPin := 3  }
  , { netName := "row2",      padNum := 3,  nrfName := "P0.28/D2",  zmkPort := "gpio0", zmkPin := 28 }
  , { netName := "row3",      padNum := 4,  nrfName := "P0.29/D3",  zmkPort := "gpio0", zmkPin := 29 }
  , { netName := "row4",      padNum := 5,  nrfName := "P0.04/D4",  zmkPort := "gpio0", zmkPin := 4  }
  , { netName := "row5",      padNum := 6,  nrfName := "P0.05/D5",  zmkPort := "gpio0", zmkPin := 5  }
  , { netName := "row6",      padNum := 7,  nrfName := "P1.11/D6",  zmkPort := "gpio1", zmkPin := 11 }
  , { netName := "row7",      padNum := 8,  nrfName := "P1.12/D7",  zmkPort := "gpio1", zmkPin := 12 }
  , { netName := "spi_sck",   padNum := 9,  nrfName := "P1.13/D8",  zmkPort := "gpio1", zmkPin := 13 }
  , { netName := "spi_latch", padNum := 10, nrfName := "P1.14/D9",  zmkPort := "gpio1", zmkPin := 14 }
  , { netName := "spi_mosi",  padNum := 11, nrfName := "P1.15/D10", zmkPort := "gpio1", zmkPin := 15 }
  , { netName := "vdd",       padNum := 12, nrfName := "3V3",       zmkPort := "",      zmkPin := 0  }
  , { netName := "gnd",       padNum := 13, nrfName := "GND",       zmkPort := "",      zmkPin := 0  }
  , { netName := "vbus",      padNum := 14, nrfName := "5V/VBUS",   zmkPort := "",      zmkPin := 0  }
  , { netName := "vbat_raw",  padNum := 15, nrfName := "BAT+",      zmkPort := "",      zmkPin := 0  }
  , { netName := "gnd",       padNum := 16, nrfName := "BAT-",      zmkPort := "",      zmkPin := 0  }
  ]

/-- Ver.5 ultra-slim MJF 3D-printed one-piece gasket-mount case specification (XIAO nRF52840 + 5 deg tilt).
    Outer width = 326.80 + 2 * 9.0 = 344.80 mm (< 370 mm JLC3DP MJF PA12-HP Nylon build bed limit!). -/
def gasketCaseSpec : GasketCaseSpec :=
  { typingTiltDeg             := 5
  , bottomFloorMinUm          := 2500   -- 2.5 mm uniform floor + 2.2 mm anti-warp ribs (ideal for MJF PA12)
  , underPcbCavityUm          := 6000   -- 3.8 mm thin LiPo + 1.5 mm gasket travel + 0.7 mm margin
  , pcbThicknessUm            := 1600
  , switchPlateGapUm          := 3500
  , topPlateUm                := 1500   -- separate 1.5 mm Aluminum 5052 / FR4 switch plate
  , topBezelAbovePlateUm      := 6000   -- ultra-slim 7.50 mm top case
  , electronicsDeckUm         := 2000   -- 2.0 mm top cover deck over XIAO nRF52840 & 74HC595 bay
  , gasketUncompressedUm      := 3000   -- 3.0 mm PORON / silicone foam strip
  , gasketCompressedUm        := 2000   -- 2.0 mm compressed (33.3% compression)
  , gasketMaxTravelUm         := 1500
  , solderPinDepthUm          := 3300
  , lipoThicknessUm           := 3800   -- 381634 / 301535 thin 1S LiPo (250 mAh)
  , onboardMaxTopHeightUm     := 5600   -- J2 JST-PH (5.6 mm) > XIAO nRF52840 (5.0 mm); 3.4 mm deck margin
  , wallMarginUm              := 9000   -- 0.8 mm clearance + 4.0 mm gasket seat + 4.2 mm outer wall
  , pcbClearanceUm            := 800
  , gasketTabProtrusionUm     := 4800
  , gasketTabWidthUm          := 18000
  , m3InsertHoleDiaUm         := 4200   -- M3 brass heat-set insert bore (Ø4.2 mm)
  , m3InsertRadiusFromBoardUm := 4900   -- centered in wall -> >= 2.0 mm solid wall each side
  , usbCutoutWidthUm          := 14000
  , usbCutoutHeightUm         := 8000
  , pwrSwCutoutWidthUm        := 22000  -- K1 finger recess, rounded towards the PCB
  , pwrSwCutoutHeightUm       := 20400
  , pwrSwFingerBelowPcbUm     := 550    -- Approach from below the actuator to preserve the deck
  }

/-- Electrical specifications for ver.5 Seeed Studio XIAO nRF52840 + 2x 74HC595D + 1S LiPo. -/
def electricalSpec : ElectricalSpec :=
  { matrixRows         := 8
  , matrixCols         := 10
  , mcuPadCount        := 16
  , vddMv              := 3300
  , vddMinMv           := 2000  -- 74HC595 min VDD (2.0V) >= nRF52840 min (1.7V)
  , vddMaxMv           := 3600
  , lipoFullMv         := 4200
  , lipoChargeMa       := 100   -- XIAO onboard BQ25101 high-current mode <= 0.5C for 250 mAh LiPo
  , lipoCapacityMah    := 250
  , vbatDivTopKohm     := 1000  -- XIAO onboard internal battery sense divider (1.0M / 510k -> 1.42V @ 4.2V)
  , vbatDivBotKohm     := 510
  , adcMaxMv           := 3300
  }

end DboardAlice15

namespace DboardAlice15.Split

/-- Keep the ver.5 CAD frame on both boards. Translation is for the desk preview
    only. Each MCU scans local columns 0..4. RMK restores the global offset. -/
inductive Hand where | left | right deriving DecidableEq, Repr

def hands := [Hand.left, Hand.right]
def colOffset (h : Hand) : Nat := if h == .left then 0 else 5
def keys (h : Hand) : List KeySpec :=
  (allKeys.filter fun k => (k.col < 5) == (h == .left)).map fun k =>
    { k with col := k.col - colOffset h }

def gap : Int := 60000
def innerX (h : Hand) : Int := if h == .left then 143000 else 141000
def translation : Int :=
  innerX .left - innerX .right + 2 * gasketCaseSpec.wallMarginUm + gap

-- Two independent USB-C bays. Move the rear edge 3 mm back to preserve
-- 10 mm RF clearance at the number keys with the XIAOs further apart.
def bayY : Int := rearY + 15000

def body (h : Hand) : List Pt :=
  match h with
  | .left => [⟨-16470, rearY⟩, ⟨-16470, 33760⟩, ⟨131530, 13040⟩,
              ⟨innerX h, 13040⟩, ⟨innerX h, rearY⟩]
  | .right => [⟨innerX h, rearY⟩, ⟨innerX h, 13080⟩, ⟨147390, 13080⟩,
               ⟨rightX, 35858⟩, ⟨rightX, rearY⟩]

def bay (h : Hand) : List Pt :=
  match h with
  | .left => [⟨79000, 117000⟩, ⟨innerX h, 117000⟩, ⟨innerX h, bayY⟩,
              ⟨89000, bayY⟩, rearLeft]
  | .right => [⟨innerX h, 117000⟩, ⟨205000, 117000⟩, ⟨205000, rearY⟩,
               ⟨195000, bayY⟩, ⟨innerX h, bayY⟩]

def outline (h : Hand) : List Pt :=
  match h with
  | .left => (body h).take 4 ++ (bay h).drop 2
  | .right => (body h).drop 1 ++ (bay h).drop 2

def mcu (h : Hand) : Pt := ⟨if h == .left then 131500 else 152500, bayY - 11280⟩

def antenna (h : Hand) : KeepOutZone :=
  { bleAntennaKeepOut with center := ⟨(mcu h).x - 2500, (mcu h).y - 10500⟩ }

def shiftReg (h : Hand) : Pt :=
  if h == .left then ⟨114000, 134000⟩ else ⟨170000, 134000⟩

def components (h : Hand) : List ComponentSpec :=
  let tier (x : Int) := if h == .left then x else 284000 - x
  (nonKeyComponents.filter (·.ref != "U3")).map fun c =>
    match c.ref with
    | "U1" => { c with center := mcu h }
    | "U2" => { c with center := shiftReg h, part := "74HC595D_COL0_4" }
    | "K1" => { c with center := if h == .left then c.center else ⟨143070, 65000⟩ }
    | "J2" => { c with center := ⟨tier 96600, 138000⟩ }
    | "BAT1" => { c with center := ⟨tier 108700, 136800⟩ }
    | _ => c

def placements (h : Hand) : List PcbPlacement :=
  let u := shiftReg h
  let x := (mcu h).x
  let d : Int := if h == .left then -1 else 1
  (keys h).map diodePlacement ++
  [ ⟨"C1",  ⟨u.x + 2500, u.y + 6550⟩, .deg0, 2450, 1000⟩
  , ⟨"C3",  ⟨x + d * 11200, 135000⟩, .degNeg90, 2450, 1000⟩
  , ⟨"TP1", ⟨x + d * 11200, 143500⟩, .deg0, 1000, 1000⟩
  , ⟨"TP2", ⟨x + d * 14500, 143500⟩, .deg0, 1000, 1000⟩
  , ⟨"TP3", ⟨x + d * 17800, 143500⟩, .deg0, 1000, 1000⟩
  , ⟨"TP4", ⟨x + d * 21100, 143500⟩, .deg0, 1000, 1000⟩
  , ⟨"TP5", ⟨x + d * 11200, 128000⟩, .deg0, 1000, 1000⟩ ]

end DboardAlice15.Split
