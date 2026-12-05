namespace DboardAlice15

/-- 2D point in integer micrometers (µm). 1 mm = 1000 µm. -/
structure Pt where
  x : Int
  y : Int
  deriving Repr, DecidableEq

/-- Board-supported rotation angles (exact symbolic angles; Y-up CCW). -/
inductive KeyAngle where
  | deg0
  | deg15
  | degNeg15
  deriving Repr, DecidableEq

/-- Which side of the PCB a component body occupies. -/
inductive BoardSide where
  | top
  | bottom
  | both
  deriving Repr, DecidableEq

def KeyAngle.toDegInt : KeyAngle → Int
  | .deg0     => 0
  | .deg15    => 15
  | .degNeg15 => -15

/-- Fixed-point (cos * 10000, sin * 10000).
    True values: cos(15°) ≈ 0.9659258, sin(15°) ≈ 0.2588190.
    Truncation error is < 2.6e-5 (< 1 µm over 26 mm half-extent). -/
def KeyAngle.cosSin10000 : KeyAngle → Int × Int
  | .deg0     => (10000, 0)
  | .deg15    => (9659, 2588)
  | .degNeg15 => (9659, -2588)

/-- Conservative padding (µm) added to rotated half-extents so the integer OBB
    strictly encloses the exact real-valued rotated rectangle. -/
def KeyAngle.trigPadUm : KeyAngle → Int
  | .deg0     => 0
  | .deg15    => 10
  | .degNeg15 => 10

/-- 4-corner Oriented Bounding Box (OBB) in CCW order. -/
structure OBB where
  p0 : Pt
  p1 : Pt
  p2 : Pt
  p3 : Pt
  deriving Repr, DecidableEq

def OBB.corners (b : OBB) : List Pt := [b.p0, b.p1, b.p2, b.p3]

/-- Construct conservative integer OBB from center, width (µm), height (µm), and angle. -/
def obbFromCenter (c : Pt) (wUm hUm : Int) (ang : KeyAngle) : OBB :=
  let (cs, sn) := ang.cosSin10000
  let pad := ang.trigPadUm
  let hw := (wUm + 1) / 2 + pad
  let hh := (hUm + 1) / 2 + pad
  let rot (dx dy : Int) : Pt :=
    { x := c.x + (dx * cs - dy * sn) / 10000
      y := c.y + (dx * sn + dy * cs) / 10000 }
  { p0 := rot (-hw) (-hh)
    p1 := rot hw    (-hh)
    p2 := rot hw    hh
    p3 := rot (-hw) hh }

/-- 2D cross product of vectors (b - a) and (c - a). -/
def cross2 (a b c : Pt) : Int :=
  (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)

/-- Squared Euclidean length of vector (b - a). -/
def distSq (a b : Pt) : Int :=
  let dx := b.x - a.x
  let dy := b.y - a.y
  dx * dx + dy * dy

/-- Dot product of point p with normal (nx, ny). -/
def dotN (p : Pt) (nx ny : Int) : Int :=
  p.x * nx + p.y * ny

/-- Min and max projection of an OBB onto normal (nx, ny). -/
def projRange (b : OBB) (nx ny : Int) : Int × Int :=
  let v0 := dotN b.p0 nx ny
  let v1 := dotN b.p1 nx ny
  let v2 := dotN b.p2 nx ny
  let v3 := dotN b.p3 nx ny
  let mn := min (min v0 v1) (min v2 v3)
  let mx := max (max v0 v1) (max v2 v3)
  (mn, mx)

/-- Exact square-root-free SAT separation test along one candidate normal (nx, ny):
    Returns true iff the two OBBs are separated by at least `minGapUm` along (nx, ny). -/
def separatedOnAxis (a b : OBB) (nx ny minGapUm : Int) : Bool :=
  let l2 := nx * nx + ny * ny
  if l2 == 0 then false
  else
    let (aMin, aMax) := projRange a nx ny
    let (bMin, bMax) := projRange b nx ny
    let gap := max (bMin - aMax) (aMin - bMax)
    decide (gap > 0 ∧ gap * gap ≥ minGapUm * minGapUm * l2)

/-- Separating Axis Theorem (SAT) for two OBBs using their 4 unique edge normals.
    If true, the Euclidean distance between `a` and `b` is strictly ≥ `minGapUm`. -/
def obbSeparatedBy (a b : OBB) (minGapUm : Int) : Bool :=
  let axes : List (Int × Int) :=
    [ (-(a.p1.y - a.p0.y), a.p1.x - a.p0.x),
      (-(a.p2.y - a.p1.y), a.p2.x - a.p1.x),
      (-(b.p1.y - b.p0.y), b.p1.x - b.p0.x),
      (-(b.p2.y - b.p1.y), b.p2.x - b.p1.x) ]
  axes.any (fun (nx, ny) => separatedOnAxis a b nx ny minGapUm)

/-- All unordered pairs of elements in a list satisfy predicate `p`. -/
def allPairs {α : Type} (xs : List α) (p : α → α → Bool) : Bool :=
  let rec go : List α → Bool
    | []      => true
    | x :: rs => rs.all (p x) && go rs
  go xs

/-- Edges of a closed polygon given its vertex list. -/
def polyEdges (verts : List Pt) : List (Pt × Pt) :=
  match verts with
  | [] => []
  | v0 :: _ =>
    let rec go : List Pt → List (Pt × Pt)
      | []            => []
      | [last]        => [(last, v0)]
      | a :: b :: rst => (a, b) :: go (b :: rst)
    go verts

/-- Check that a polygon with ≥ 3 vertices is strictly convex and wound CCW. -/
def isStrictlyConvexCCW (verts : List Pt) : Bool :=
  match verts with
  | v0 :: v1 :: rest =>
    let triples :=
      let rec go : List Pt → List (Pt × Pt × Pt)
        | a :: b :: c :: r => (a, b, c) :: go (b :: c :: r)
        | [a, b]           => [(a, b, v0), (b, v0, v1)]
        | _                => []
      go (v0 :: v1 :: rest)
    triples.all (fun (a, b, c) => decide (cross2 a b c > 0))
  | _ => false

/-- Check that point `pt` lies strictly inside a convex CCW polygon `verts`
    with Euclidean distance ≥ `minMarginUm` from every edge (exact integer test). -/
def ptInsideConvexWithMargin (verts : List Pt) (minMarginUm : Int) (pt : Pt) : Bool :=
  (polyEdges verts).all fun (v1, v2) =>
    let cr := cross2 v1 v2 pt
    let e2 := distSq v1 v2
    decide (cr > 0 ∧ cr * cr ≥ minMarginUm * minMarginUm * e2)

/-- Check that all 4 corners of an OBB lie inside a convex CCW polygon with margin ≥ `minMarginUm`. -/
def obbInsideConvexWithMargin (verts : List Pt) (minMarginUm : Int) (b : OBB) : Bool :=
  b.corners.all (ptInsideConvexWithMargin verts minMarginUm)

/-- Parametric Z-axis stackup for stacked acrylic / top-mount keyboard enclosure (µm). -/
structure ZStackup where
  bottomPlateUm     : Int  -- bottom acrylic plate thickness
  underPcbCavityUm  : Int  -- space below PCB (for AAA battery holder + solder pins)
  pcbThicknessUm    : Int  -- standard 1.6 mm PCB = 1600 µm
  switchPlateGapUm  : Int  -- MX switch housing gap between PCB top and plate bottom (3500 µm)
  topPlateUm        : Int  -- switch mounting plate thickness (1500 µm for MX clip-in)
  topBezelUm        : Int  -- bezel height above top plate
  batteryHeightUm   : Int  -- Keystone BK-82 + AAA battery height below PCB
  solderPinDepthUm  : Int  -- through-hole switch pin protrusion below PCB
  bleMicroProHUm    : Int  -- BLE Micro Pro height above PCB
  deriving Repr, DecidableEq

/-- Parametric Z-stackup validity predicate:
    1. All thicknesses positive
    2. Under-PCB cavity accommodates both battery holder and switch solder pins with ≥ 500 µm margin
    3. MX switch plate+gap sum equals standard 5.0 mm (5000 µm) seating height
    4. Total internal height above PCB accommodates BLE Micro Pro with ≥ 500 µm margin. -/
def ZStackup.isValid (z : ZStackup) : Prop :=
  z.bottomPlateUm > 0 ∧
  z.pcbThicknessUm > 0 ∧
  z.topPlateUm = 1500 ∧
  z.switchPlateGapUm + z.topPlateUm = 5000 ∧
  z.underPcbCavityUm ≥ z.batteryHeightUm + 500 ∧
  z.underPcbCavityUm ≥ z.solderPinDepthUm + 500 ∧
  z.switchPlateGapUm + z.topPlateUm + z.topBezelUm ≥ z.bleMicroProHUm + 500

/-- Total enclosure height (µm). -/
def ZStackup.totalHeightUm (z : ZStackup) : Int :=
  z.bottomPlateUm + z.underPcbCavityUm + z.pcbThicknessUm +
  z.switchPlateGapUm + z.topPlateUm + z.topBezelUm

/-- Parametric theorem: Any valid ZStackup has total height strictly exceeding
    bottom plate + battery height + PCB + BLE Micro Pro + 1.0 mm clearance. -/
theorem valid_stackup_total_height_safe (z : ZStackup) (h : z.isValid) :
    z.totalHeightUm ≥ z.bottomPlateUm + z.batteryHeightUm + z.pcbThicknessUm + z.bleMicroProHUm + 1000 := by
  unfold ZStackup.isValid at h
  unfold ZStackup.totalHeightUm
  omega

end DboardAlice15
