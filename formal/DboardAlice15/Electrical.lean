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

/-- MCU pin binding for wired 24-pin Pro Micro (pins 1..24). -/
structure McuPinBinding where
  netName : String
  pinNum  : Nat
  deriving Repr, DecidableEq

/-- Electrical parameters for wired Pro Micro (supports both 3.3V RP2040 and 5.0V ATmega32U4). -/
structure ElectricalSpec where
  matrixRows          : Nat
  matrixCols          : Nat
  mcuPinCount         : Nat  -- 24 pins for standard wired Pro Micro
  vcc3v3Mv            : Int  -- 3300 mV (RP2040 / 3.3V Pro Micro)
  vcc5v0Mv            : Int  -- 5000 mV (ATmega32U4 / 5V Pro Micro)
  ledVfMv             : Int  -- 2000 mV typical LED forward voltage
  ledResistorDeciOhm  : Int  -- 1500 = 150.0 Ω (safe on both 3.3V and 5.0V rails!)
  ledMinMa            : Int  -- 5 mA minimum visible current
  ledMaxMa            : Int  -- 25 mA maximum safe LED current
  deriving Repr, DecidableEq

/-- Whether a key requires a 2U Cherry MX PCB-mount stabilizer (width ≥ 2.0U). -/
def KeySpec.hasStabilizer (k : KeySpec) : Bool :=
  decide (k.widthQtrU ≥ 8)

/-- Switch plate cutout OBB:
    - Regular keys (< 2U): 14.0 mm × 14.0 mm MX cutout
    - Stabilized keys (≥ 2U): 30.88 mm × 15.0 mm enclosing both ±11.938 mm stabilizer slots (7.0 × 15.0 mm). -/
def KeySpec.plateCutoutOBB (k : KeySpec) : OBB :=
  if k.hasStabilizer then
    obbFromCenter k.center 30880 15000 k.angle
  else
    obbFromCenter k.center 14000 14000 k.angle

/-- Standard Cherry MX keycap footprint OBB (strictly ceiling-rounded):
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

/-- Check that every MCU pin number is in 1..pinCount and no two bindings collide. -/
def mcuPinBindingsValid (pinCount : Nat) (bindings : List McuPinBinding) : Bool :=
  bindings.all (fun b => decide (1 ≤ b.pinNum ∧ b.pinNum ≤ pinCount)) &&
  allPairs bindings (fun a b => decide (a.pinNum ≠ b.pinNum))

/-- Parametric electrical safety invariant for wired Pro Micro (dual 3.3V & 5.0V support):
    LED current I = (VCC - Vf) / R lies strictly within [ledMinMa, ledMaxMa] for BOTH 3.3V and 5.0V rails. -/
def ElectricalSpec.isSafe (e : ElectricalSpec) : Prop :=
  e.mcuPinCount = 24 ∧
  e.ledResistorDeciOhm > 0 ∧
  e.vcc3v3Mv > e.ledVfMv ∧
  e.vcc5v0Mv > e.ledVfMv ∧
  e.ledMinMa * e.ledResistorDeciOhm ≤ 10 * (e.vcc3v3Mv - e.ledVfMv) ∧
  10 * (e.vcc3v3Mv - e.ledVfMv) ≤ e.ledMaxMa * e.ledResistorDeciOhm ∧
  e.ledMinMa * e.ledResistorDeciOhm ≤ 10 * (e.vcc5v0Mv - e.ledVfMv) ∧
  10 * (e.vcc5v0Mv - e.ledVfMv) ≤ e.ledMaxMa * e.ledResistorDeciOhm

end DboardAlice15
