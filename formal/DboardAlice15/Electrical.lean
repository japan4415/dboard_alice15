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

/-- Non-key electronic component with body bounding box and PCB side. -/
structure ComponentSpec where
  ref      : String
  part     : String
  center   : Pt        -- µm, Y-up CAD coordinates
  widthUm  : Int       -- body width in local X (µm)
  heightUm : Int       -- body height in local Y (µm)
  angle    : KeyAngle
  side     : BoardSide
  deriving Repr, DecidableEq

/-- MCU pin binding for BLE Micro Pro (26-pin footprint: 1..26). -/
structure McuPinBinding where
  netName : String
  pinNum  : Nat
  deriving Repr, DecidableEq

/-- Electrical power & LED parameters (exact integers: mV, deci-ohms, mA). -/
structure ElectricalSpec where
  matrixRows          : Nat
  matrixCols          : Nat
  batteryCellsSeries  : Nat
  cellNominalMv       : Int  -- 1500 mV (alkaline) / 1200 mV (NiMH)
  cellMaxMv           : Int  -- 1600 mV fresh alkaline
  batPinMaxMv         : Int  -- 3300 mV BLE Micro Pro BAT max
  vccMv               : Int  -- 3300 mV regulated VCC
  ledVfMv             : Int  -- 2000 mV typical LED forward voltage
  ledResistorDeciOhm  : Int  -- 665 = 66.5 Ω (R1)
  ledMinMa            : Int  -- 5 mA minimum visible current
  ledMaxMa            : Int  -- 25 mA maximum safe LED current
  deriving Repr, DecidableEq

/-- Standard Cherry MX switch cutout OBB (14.0 mm × 14.0 mm). -/
def KeySpec.switchCutoutOBB (k : KeySpec) : OBB :=
  obbFromCenter k.center 14000 14000 k.angle

/-- Standard Cherry MX keycap footprint OBB:
    width = (19.05 mm * U) - 1.05 mm, height = 18.0 mm. -/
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

/-- Check that every MCU pin number is in 1..26 and no two bindings collide on the same pin. -/
def mcuPinBindingsValid (bindings : List McuPinBinding) : Bool :=
  bindings.all (fun b => decide (1 ≤ b.pinNum ∧ b.pinNum ≤ 26)) &&
  allPairs bindings (fun a b => decide (a.pinNum ≠ b.pinNum))

/-- Parametric electrical safety invariant (no division, exact integer inequalities):
    1. Battery pack max voltage ≤ MCU BAT pin max voltage
    2. LED current I = (VCC - Vf) / R lies strictly within [ledMinMa, ledMaxMa].
       Since R is in deci-ohms (0.1 Ω) and V in mV:
       I_mA = 10 * (VCC_mV - Vf_mV) / R_dΩ. -/
def ElectricalSpec.isSafe (e : ElectricalSpec) : Prop :=
  e.ledResistorDeciOhm > 0 ∧
  e.vccMv > e.ledVfMv ∧
  (e.batteryCellsSeries : Int) * e.cellMaxMv ≤ e.batPinMaxMv ∧
  e.ledMinMa * e.ledResistorDeciOhm ≤ 10 * (e.vccMv - e.ledVfMv) ∧
  10 * (e.vccMv - e.ledVfMv) ≤ e.ledMaxMa * e.ledResistorDeciOhm

end DboardAlice15
