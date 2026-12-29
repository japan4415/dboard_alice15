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
  | degNeg90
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
  | .degNeg90 => -90

/-- Fixed-point (cos * 10000, sin * 10000).
    True values: cos(15°) ≈ 0.9659258, sin(15°) ≈ 0.2588190.
    Truncation error is < 2.6e-5 (< 1 µm over 26 mm half-extent). -/
def KeyAngle.cosSin10000 : KeyAngle → Int × Int
  | .deg0     => (10000, 0)
  | .deg15    => (9659, 2588)
  | .degNeg15 => (9659, -2588)
  | .degNeg90 => (0, -10000)

/-- Conservative padding (µm) added to rotated half-extents so the integer OBB
    strictly encloses the exact real-valued rotated rectangle. -/
def KeyAngle.trigPadUm : KeyAngle → Int
  | .deg0     => 0
  | .deg15    => 10
  | .degNeg15 => 10
  | .degNeg90 => 0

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

/-- Separating Axis Theorem (SAT) for two OBBs using their 4 unique edge normals. -/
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

/-- (Previous, vertex, next) in the same order as the input vertices. -/
def polyCorners (verts : List Pt) : List (Pt × Pt × Pt) :=
  let edges := polyEdges verts
  (edges.rotateRight 1).zipWith (fun (a, _) (b, c) => (a, b, c)) edges

/-- For a smaller angle of at least 90° between the incident rays, each
    tangency consumes at most one radius along its edge. -/
def filletsFit (verts : List Pt) (maxR : Int) : Bool :=
  (polyCorners verts).all fun (a, b, c) =>
    decide (cross2 a b c ≠ 0 ∧ distSq a b > 4 * maxR * maxR ∧
      (a.x - b.x) * (c.x - b.x) + (a.y - b.y) * (c.y - b.y) ≤ 0)

/-- Check that a polygon with ≥ 3 vertices is strictly convex and wound CCW. -/
def isStrictlyConvexCCW (verts : List Pt) : Bool :=
  -- Consecutive left turns alone also accept self-intersecting star polygons.
  decide (verts.length ≥ 3) && allPairs verts (fun a b => a != b) &&
    (polyEdges verts).all fun (a, b) =>
      verts.all fun c => c == a || c == b || decide (cross2 a b c > 0)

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

/-- Conservative containment for convex regions satisfying filletsFit.
    After applying the edge margin, the extra cut from a rounded corner
    is confined to the intersection of the two radius-wide edge strips.
    Checking the four OBB vertices suffices since the inset is convex. -/
def insideRoundedConvex (verts : List Pt) (r margin : Int) (box : OBB) : Bool :=
  obbInsideConvexWithMargin verts margin box &&
  box.corners.all fun p =>
    let outsideStrip (a b : Pt) :=
      let d := cross2 a b p
      decide (d * d ≥ r * r * distSq a b)
    (polyCorners verts).all fun (a, b, c) => outsideStrip a b || outsideStrip b c

/-- RF Antenna Keep-Out Zone (no copper, no switches, no LiPo battery, no other components). -/
structure KeepOutZone where
  name     : String
  center   : Pt
  widthUm  : Int
  heightUm : Int
  deriving Repr, DecidableEq

def KeepOutZone.toOBB (z : KeepOutZone) : OBB :=
  obbFromCenter z.center z.widthUm z.heightUm .deg0

/-- Parametric Z-axis & wall specification for ver.3 ultra-slim 3D-printed gasket-mount PCBA case (µm). -/
structure GasketCaseSpec where
  typingTiltDeg             : Int  -- 5 deg ergonomic wedge tilt
  bottomFloorMinUm          : Int  -- minimum 3D-printed bottom shell thickness at front edge (3000 µm)
  underPcbCavityUm          : Int  -- cavity below PCB for thin LiPo (3.8 mm) / solder pins + 1.5 mm flex (6000 µm)
  pcbThicknessUm            : Int  -- standard 1.6 mm PCB (1600 µm)
  switchPlateGapUm          : Int  -- MX switch housing gap PCB top -> plate bottom (3500 µm)
  topPlateUm                : Int  -- separate FR4/Alu/Acrylic switch plate thickness (1500 µm)
  topBezelAbovePlateUm      : Int  -- slim top case height above plate top (6000 µm)
  electronicsDeckUm         : Int  -- top cover deck thickness over MDBT50Q electronics bay (2000 µm)
  gasketUncompressedUm      : Int  -- PORON / silicone foam strip free height (3000 µm)
  gasketCompressedUm        : Int  -- compressed gasket height inside pocket (2000 µm)
  gasketMaxTravelUm         : Int  -- worst-case dynamic downward flex travel (1500 µm)
  solderPinDepthUm          : Int  -- through-hole switch pin protrusion below PCB (3300 µm)
  lipoThicknessUm           : Int  -- thin LiPo cell (381634 / 301535) thickness under PCB (3800 µm)
  onboardMaxTopHeightUm     : Int  -- tallest top-side PCBA component (USB-C 3.2 mm > MDBT50Q 2.05 mm) (3200 µm)
  wallMarginUm              : Int  -- case outer wall offset from boardOutline (11000 µm)
  pcbClearanceUm            : Int  -- radial clearance between PCB/plate and rigid inner wall (1000 µm)
  gasketTabProtrusionUm     : Int  -- gasket tab extension beyond boardOutline (6000 µm)
  gasketTabWidthUm          : Int  -- gasket tab width along edge (18000 µm)
  m3InsertHoleDiaUm         : Int  -- heat-set M3 brass insert hole diameter (4200 µm)
  m3InsertRadiusFromBoardUm : Int  -- radial offset of M3 insert center from boardOutline (5500 µm)
  usbCutoutWidthUm          : Int  -- rear USB-C port slot width (14000 µm)
  usbCutoutHeightUm         : Int  -- rear USB-C port slot height (8000 µm)
  pwrSwCutoutWidthUm        : Int  -- K1 recess mouth along Y
  pwrSwCutoutHeightUm       : Int  -- K1 recess mouth along Z
  pwrSwFingerBelowPcbUm     : Int  -- finger axis below the PCB top face
  deriving Repr, DecidableEq

/-- Board-local case height (perpendicular to typing plane, excluding rear tilt wedge). -/
def GasketCaseSpec.boardLocalHeightUm (z : GasketCaseSpec) : Int :=
  z.bottomFloorMinUm + z.underPcbCavityUm + z.pcbThicknessUm +
  z.switchPlateGapUm + z.topPlateUm + z.topBezelAbovePlateUm

/-- Formal validity predicate for ver.3 onboard MDBT50Q-1MV2 gasket-mount 3D-printed case. -/
def GasketCaseSpec.isValid (z : GasketCaseSpec) : Prop :=
  z.typingTiltDeg ≥ 0 ∧ z.typingTiltDeg ≤ 8 ∧
  z.bottomFloorMinUm ≥ 2500 ∧
  z.pcbThicknessUm = 1600 ∧
  z.topPlateUm = 1500 ∧
  z.switchPlateGapUm + z.topPlateUm = 5000 ∧
  z.underPcbCavityUm ≥ z.solderPinDepthUm + z.gasketMaxTravelUm + 1000 ∧
  z.underPcbCavityUm ≥ z.lipoThicknessUm + z.gasketMaxTravelUm + 500 ∧
  z.gasketCompressedUm > 0 ∧
  z.gasketCompressedUm < z.gasketUncompressedUm ∧
  2 * z.gasketCompressedUm ≥ z.gasketUncompressedUm ∧
  z.switchPlateGapUm ≥ z.gasketCompressedUm + 1000 ∧
  z.topBezelAbovePlateUm ≥ z.gasketCompressedUm + 3500 ∧
  z.switchPlateGapUm + z.topPlateUm + z.topBezelAbovePlateUm - z.electronicsDeckUm ≥ z.onboardMaxTopHeightUm + 3000 ∧
  z.pcbClearanceUm ≥ 800 ∧
  z.gasketTabProtrusionUm ≥ z.pcbClearanceUm + 4000 ∧
  z.wallMarginUm - z.gasketTabProtrusionUm ≥ 4000 ∧
  (z.m3InsertRadiusFromBoardUm - z.pcbClearanceUm) * 2 ≥ z.m3InsertHoleDiaUm + 4000 ∧
  (z.wallMarginUm - z.m3InsertRadiusFromBoardUm) * 2 ≥ z.m3InsertHoleDiaUm + 4000 ∧
  z.usbCutoutWidthUm ≥ 12000 ∧
  z.usbCutoutHeightUm ≥ 7500 ∧
  -- Ø18 mm finger, 1.5 mm throw, 0.75 mm either side to push, full downward flex.
  z.pwrSwCutoutWidthUm ≥ 18000 + 1500 + 2 * 750 ∧
  z.pwrSwCutoutHeightUm ≥ 18000 + z.gasketMaxTravelUm ∧
  z.pwrSwFingerBelowPcbUm ≥ 0 ∧
  -- The sphere must reach past the 200 µm tip bevel to the flat push face.
  -- At its nearest corner: X = radius - engagement + bevel, Y = lateral
  -- offset - half lever width, Z = finger drop + lower edge above the PCB.
  (9000 - 300 + 200 : Int)^2 + (750 - 650 : Int)^2 +
    (z.pwrSwFingerBelowPcbUm + 400)^2 < (9000 : Int)^2 ∧
  -- Centre the opening at half travel. Keep the electronics deck intact.
  z.pwrSwCutoutHeightUm - 2 * z.pwrSwFingerBelowPcbUm - z.gasketMaxTravelUm ≤
    2 * (z.switchPlateGapUm + z.topPlateUm + z.topBezelAbovePlateUm - z.electronicsDeckUm)

/-- Parametric theorem: Any valid ver.3 gasket case guarantees total height exceeds
    floor + thin LiPo + max flex + PCB + onboard electronics + deck + 3.5 mm combined clearance. -/
theorem valid_gasket_stackup_safe (z : GasketCaseSpec) (h : z.isValid) :
    z.boardLocalHeightUm ≥
      z.bottomFloorMinUm + z.lipoThicknessUm + z.gasketMaxTravelUm +
      z.pcbThicknessUm + z.onboardMaxTopHeightUm + z.electronicsDeckUm + 3500 := by
  unfold GasketCaseSpec.isValid at h
  unfold GasketCaseSpec.boardLocalHeightUm
  omega

end DboardAlice15
