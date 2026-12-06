import DboardAlice15.Geometry

namespace DboardAlice15

/-- Single key entry combining physical CAD geometry and electrical matrix coordinates. -/
structure KeySpec where
  ref       : String
  diodeRef  : String
  widthQtrU : Int      -- keycap width in 0.25U increments (e.g., 4 = 1U, 11 = 2.75U)
  center    : Pt       -- µm, Y-up CAD coordinates
  angle     : KeyAngle
  row       : Nat      -- 0..7 (8 XIAO GPIO inputs)
  col       : Nat      -- 0..9 (10 74HC595 shift-register outputs)
  deriving Repr, DecidableEq

/-- Non-key electronic component with body bounding box, PCB side, and LCSC part ID. -/
structure ComponentSpec where
  ref      : String
  part     : String
  lcsc     : String
  center   : Pt        -- µm, Y-up CAD coordinates
  widthUm  : Int       -- body width in local X (µm)
  heightUm : Int       -- body height in local Y (µm)
  angle    : KeyAngle
  side     : BoardSide
  deriving Repr, DecidableEq

/-- Seeed Studio XIAO nRF52840 (14 castellated pins + 2 underside BAT pads = 16 pads) pin binding. -/
structure McuPinBinding where
  netName  : String
  padNum   : Nat       -- XIAO nRF52840 physical pad number (1..14 edge, 15=BAT+, 16=BAT-)
  nrfName  : String    -- e.g., "P0.02", "P1.13", "3V3", "BAT+"
  zmkPort  : String    -- "gpio0", "gpio1", or "" for non-GPIO power/BAT pads
  zmkPin   : Nat       -- 0..31 within gpio0/gpio1 (0 if non-GPIO)
  deriving Repr, DecidableEq

/-- Electrical parameters for ver.4 Seeed Studio XIAO nRF52840 + 2x 74HC595D + RMK. -/
structure ElectricalSpec where
  matrixRows          : Nat  -- 8 rows (XIAO D0..D7 GPIO inputs)
  matrixCols          : Nat  -- 10 cols (2x 74HC595D shift-register outputs)
  mcuPadCount         : Nat  -- 16 pads on Seeed Studio XIAO nRF52840 (14 edge + BAT+/BAT-)
  vddMv               : Int  -- 3300 mV XIAO onboard regulated 3.3V
  vddMinMv            : Int  -- 2000 mV 74HC595 minimum operating voltage (>= nRF52840 1.7V)
  vddMaxMv            : Int  -- 3600 mV nRF52840 normal mode max (<= 74HC595 6.0V)
  lipoFullMv          : Int  -- 4200 mV 1S LiPo fully charged
  lipoChargeMa        : Int  -- 100 mA XIAO onboard BQ25101 high-current mode (<= 0.5C)
  lipoCapacityMah     : Int  -- 250 mAh thin LiPo (381634 / 301535)
  vbatDivTopKohm      : Int  -- 1000 kΩ XIAO onboard battery sense upper resistor
  vbatDivBotKohm      : Int  -- 510 kΩ XIAO onboard battery sense lower resistor (P0.31/AIN7)
  adcMaxMv            : Int  -- 3300 mV nRF52840 SAADC input ceiling (<= VDD)
  ledVfMv             : Int  -- 2000 mV KT-0603R Logo LED forward voltage
  ledResistorDeciOhm  : Int  -- 3300 = 330.0 Ω (3.94 mA @ 3.3V, safe for 74HC595 Q10 <= 6 mA)
  ledMinMa            : Int  -- 2 mA
  ledMaxMa            : Int  -- 6 mA (within 74HC595 recommended per-pin current at 3.3V)
  deriving Repr, DecidableEq

/-- Whether a key requires a 2U Cherry MX PCB-mount stabilizer (width ≥ 2.0U). -/
def KeySpec.hasStabilizer (k : KeySpec) : Bool :=
  decide (k.widthQtrU ≥ 8)

/-- Switch plate cutout OBB (14×14 mm for <2U, 30.88×15 mm for 2U+ stabilized keys). -/
def KeySpec.plateCutoutOBB (k : KeySpec) : OBB :=
  if k.hasStabilizer then
    obbFromCenter k.center 30880 15000 k.angle
  else
    obbFromCenter k.center 14000 14000 k.angle

/-- Standard Cherry MX keycap footprint OBB (strictly ceiling-rounded). -/
def KeySpec.keycapOBB (k : KeySpec) : OBB :=
  let wUm := (19050 * k.widthQtrU + 3) / 4 - 1050
  obbFromCenter k.center wUm 18000 k.angle

def ComponentSpec.bodyOBB (c : ComponentSpec) : OBB :=
  obbFromCenter c.center c.widthUm c.heightUm c.angle

/-- Check all keys have valid matrix coordinates within [0, rows) × [0, cols). -/
def allKeysInMatrixBounds (keys : List KeySpec) (rows cols : Nat) : Bool :=
  keys.all (fun k => decide (k.row < rows ∧ k.col < cols))

/-- Check that no two keys share the same (row, col) matrix cell (injectivity). -/
def allMatrixCellsUnique (keys : List KeySpec) : Bool :=
  allPairs keys (fun a b => decide (a.row ≠ b.row ∨ a.col ≠ b.col))

/-- Check that all key reference designators and diode designators are distinct. -/
def allKeyRefsUnique (keys : List KeySpec) : Bool :=
  allPairs keys (fun a b => decide (a.ref ≠ b.ref ∧ a.diodeRef ≠ b.diodeRef))

/-- Check that every MCU pad number is in 1..padCount, no two bindings share a pad,
    and no two GPIO bindings share the same (zmkPort, zmkPin). -/
def mcuPinBindingsValid (padCount : Nat) (bindings : List McuPinBinding) : Bool :=
  bindings.all (fun b => decide (1 ≤ b.padNum ∧ b.padNum ≤ padCount)) &&
  allPairs bindings (fun a b => decide (a.padNum ≠ b.padNum)) &&
  allPairs (bindings.filter (fun b => b.zmkPort != "")) (fun a b =>
    decide (a.zmkPort ≠ b.zmkPort ∨ a.zmkPin ≠ b.zmkPin))

/-- Parametric electrical safety invariant for ver.4 Seeed Studio XIAO nRF52840 + 2x 74HC595D:
    1. Regulated VDD strictly inside shared nRF52840 + 74HC595 operating range [2.0V, 3.6V]
    2. LiPo charge current ≤ 0.5C (2 * chargeMa ≤ capacityMah) for safe charging of thin 250 mAh cell
    3. Onboard XIAO battery ADC voltage divider output at 4.2V full LiPo stays strictly ≤ 3.1V:
         lipoFullMv * R_bot ≤ 3100 * (R_top + R_bot)
    4. 74HC595 Q10-driven Logo LED current at 3.3V stays within [ledMinMa, ledMaxMa] ([2, 6] mA). -/
def ElectricalSpec.isSafe (e : ElectricalSpec) : Prop :=
  e.mcuPadCount = 16 ∧
  e.vddMinMv ≤ e.vddMv ∧ e.vddMv ≤ e.vddMaxMv ∧
  e.lipoChargeMa > 0 ∧
  2 * e.lipoChargeMa ≤ e.lipoCapacityMah ∧
  e.vbatDivTopKohm > 0 ∧ e.vbatDivBotKohm > 0 ∧
  e.lipoFullMv * e.vbatDivBotKohm ≤ 3100 * (e.vbatDivTopKohm + e.vbatDivBotKohm) ∧
  e.ledResistorDeciOhm > 0 ∧
  e.vddMv > e.ledVfMv ∧
  e.ledMinMa * e.ledResistorDeciOhm ≤ 10 * (e.vddMv - e.ledVfMv) ∧
  10 * (e.vddMv - e.ledVfMv) ≤ e.ledMaxMa * e.ledResistorDeciOhm

end DboardAlice15
