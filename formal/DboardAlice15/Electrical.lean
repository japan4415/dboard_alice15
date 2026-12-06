import DboardAlice15.Geometry

namespace DboardAlice15

/-- Single key entry combining physical CAD geometry and electrical matrix coordinates. -/
structure KeySpec where
  ref       : String
  diodeRef  : String
  widthQtrU : Int      -- keycap width in 0.25U increments (e.g., 4 = 1U, 11 = 2.75U)
  center    : Pt       -- µm, Y-up CAD coordinates
  angle     : KeyAngle
  row       : Nat      -- 0..9
  col       : Nat      -- 0..7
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

/-- MDBT50Q-1MV2 (nRF52840, 61-pad) pin binding with explicit Zephyr/ZMK GPIO port & pin. -/
structure McuPinBinding where
  netName  : String
  padNum   : Nat       -- MDBT50Q-1MV2 physical pad number (1..61)
  nrfName  : String    -- e.g., "P0.04", "P1.08", "VBUS", "SWDIO"
  zmkPort  : String    -- "gpio0", "gpio1", or "" for non-GPIO power/USB/SWD pads
  zmkPin   : Nat       -- 0..31 within gpio0/gpio1 (0 if non-GPIO)
  deriving Repr, DecidableEq

/-- Electrical parameters for ver.3 MDBT50Q-1MV2 (3.3V nRF52840 + 1S LiPo + USB-C). -/
structure ElectricalSpec where
  matrixRows          : Nat
  matrixCols          : Nat
  mcuPadCount         : Nat  -- 61 pads on Raytac MDBT50Q-1MV2
  vddMv               : Int  -- 3300 mV regulated VDD
  vddMinMv            : Int  -- 1700 mV nRF52840 normal mode minimum
  vddMaxMv            : Int  -- 3600 mV nRF52840 absolute normal mode max
  lipoFullMv          : Int  -- 4200 mV 1S LiPo fully charged
  lipoChargeMa        : Int  -- 100 mA safe charge rate for 200-300 mAh thin LiPo (<= 0.5C)
  lipoCapacityMah     : Int  -- 250 mAh thin LiPo (381634 / 301535)
  vbatDivTopKohm      : Int  -- 806 kΩ upper battery sense resistor
  vbatDivBotKohm      : Int  -- 2000 kΩ (2.0 MΩ) lower battery sense resistor
  adcMaxMv            : Int  -- 3300 mV nRF52840 SAADC input ceiling (<= VDD)
  ledVfMv             : Int  -- 2000 mV status/logo LED forward voltage
  ledResistorDeciOhm  : Int  -- 1000 = 100.0 Ω (13.0 mA @ 3.3V; GPIO-switched for BLE sleep)
  ledMinMa            : Int  -- 5 mA
  ledMaxMa            : Int  -- 20 mA (within nRF52840 high-drive GPIO capability)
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

/-- Parametric electrical safety invariant for ver.3 MDBT50Q-1MV2 + 1S LiPo + USB-C:
    1. Regulated VDD strictly inside nRF52840 normal operating range [1.7V, 3.6V]
    2. LiPo charge current ≤ 0.5C (2 * chargeMa ≤ capacityMah) for safe charging of thin 250 mAh cell
    3. Battery ADC voltage divider output at 4.2V full LiPo stays strictly ≤ 3.1V (< VDD 3.3V):
         lipoFullMv * R_bot ≤ 3100 * (R_top + R_bot)
    4. GPIO-switched LED current at 3.3V stays within [ledMinMa, ledMaxMa]. -/
def ElectricalSpec.isSafe (e : ElectricalSpec) : Prop :=
  e.mcuPadCount = 61 ∧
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
