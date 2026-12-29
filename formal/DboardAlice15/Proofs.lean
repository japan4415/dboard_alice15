import DboardAlice15.Geometry
import DboardAlice15.Electrical
import DboardAlice15.Spec

namespace DboardAlice15

/-- The body and rear bay are strictly convex, meet on the body's
    horizontal rear edge, and overlap only inside that edge. Checking an
    entire OBB in *one* of them is conservative at the two concave corners. -/
def boardRegionsValid : Bool :=
  match bodyOutline, raisedEdge with
  | first :: rest, [r, a, b, l] =>
    let last := rest.getLastD first
    isStrictlyConvexCCW bodyOutline && isStrictlyConvexCCW electronicsOutline &&
    decide (0 < pcbInnerRadius ∧ pcbInnerRadius ≤ pcbOuterRadius) &&
    [bodyOutline, electronicsOutline, boardOutline].all (fun v => filletsFit v pcbOuterRadius) &&
    first.y == rearY && last.y == rearY && r.y == rearY && l.y == rearY &&
    decide (first.x < l.x ∧ l.x < r.x ∧ r.x < last.x ∧ rearY < a.y ∧ rearY < b.y) &&
    overlapCorners.all (ptInsideConvexWithMargin bodyOutline 1)
  | _, _ => false

theorem board_regions_valid : boardRegionsValid = true := by
  native_decide

/-- 2. Exact key count is 65 (with 5 stabilized 2U+ keys). -/
theorem key_count_is_65 :
    allKeys.length = 65 := by
  decide

theorem stabilized_key_count_is_5 :
    (allKeys.filter KeySpec.hasStabilizer).length = 5 := by
  decide

/-- 3. All 2,080 pairs of switch + 2U stabilizer plate cutouts are separated by ≥ 4.30 mm. -/
theorem plate_cutouts_separated_by_4_3mm :
    allPairs allKeys (fun a b => obbSeparatedBy a.plateCutoutOBB b.plateCutoutOBB 4300) = true := by
  native_decide

/-- 4. All 2,080 pairs of rotated keycap footprints are separated by ≥ 0.80 mm. -/
theorem keycaps_separated_by_0_8mm :
    allPairs allKeys (fun a b => obbSeparatedBy a.keycapOBB b.keycapOBB 800) = true := by
  native_decide

/-- 5. Every switch + stabilizer cutout lies strictly inside the board outline with ≥ 2.40 mm margin. -/
theorem plate_cutouts_inside_board_by_2_4mm :
    allKeys.all (fun k => insideBoard 2400 k.plateCutoutOBB) = true := by
  native_decide

/-- 6. Every non-key PCBA component body lies strictly inside the board outline (≥ 0.30 mm margin). -/
theorem non_key_components_inside_board :
    nonKeyComponents.all (fun c => insideBoard 300 c.bodyOBB) = true := by
  native_decide

/-- 7. No two non-key components on the same side of the PCB collide (≥ 1.00 mm clearance). -/
theorem same_side_components_non_overlapping :
    allPairs nonKeyComponents (fun a b =>
      if a.side == b.side || a.side == .both || b.side == .both then
        obbSeparatedBy a.bodyOBB b.bodyOBB 1000
      else true) = true := by
  native_decide

/-- 8. No non-key component collides with any switch/stabilizer cutout (≥ 3.00 mm) or keycap (≥ 1.00 mm). -/
theorem components_disjoint_from_switches :
    nonKeyComponents.all (fun c =>
      allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.plateCutoutOBB 3000)) = true := by
  native_decide

theorem components_disjoint_from_keycaps :
    nonKeyComponents.all (fun c =>
      allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.keycapOBB 1000)) = true := by
  native_decide

/-- 9. BLE RF Antenna Keep-Out Zone (XIAO nRF52840):
    - Strictly clear of ALL other components (top AND bottom sides, including LiPo BAT1 & SWD pads!) by ≥ 2.00 mm
    - Strictly clear of ALL 65 switch cutouts by ≥ 10.00 mm. -/
theorem antenna_keepout_clear_of_components :
    (nonKeyComponents.filter (fun c => c.ref != "U1")).all (fun c =>
      obbSeparatedBy bleAntennaKeepOut.toOBB c.bodyOBB 2000) = true := by
  native_decide

theorem antenna_keepout_clear_of_switches :
    allKeys.all (fun k =>
      obbSeparatedBy bleAntennaKeepOut.toOBB k.plateCutoutOBB 10000) = true := by
  native_decide

/-- 10. Ultra-slim 3D-printed gasket-mount case Z-stackup, LiPo flex clearance & M3 insert walls. -/
theorem gasket_case_spec_valid : gasketCaseSpec.isValid := by
  dsimp only [GasketCaseSpec.isValid, gasketCaseSpec]
  omega

theorem gasket_stackup_height_proven :
    gasketCaseSpec.boardLocalHeightUm ≥
      gasketCaseSpec.bottomFloorMinUm + gasketCaseSpec.lipoThicknessUm + gasketCaseSpec.gasketMaxTravelUm +
      gasketCaseSpec.pcbThicknessUm + gasketCaseSpec.onboardMaxTopHeightUm + gasketCaseSpec.electronicsDeckUm + 3500 :=
  valid_gasket_stackup_safe gasketCaseSpec gasket_case_spec_valid

/-- 11. Key matrix bounds: all 65 keys lie in 10 × 8 matrix. -/
theorem matrix_bounds_valid :
    allKeysInMatrixBounds allKeys electricalSpec.matrixRows electricalSpec.matrixCols = true := by
  native_decide

/-- 12. Matrix injectivity: no two keys share a (row, col) cell. -/
theorem matrix_cells_unique :
    allMatrixCellsUnique allKeys = true := by
  native_decide

/-- 13. All key and diode reference designators are unique. -/
theorem key_refs_unique :
    allKeyRefsUnique allKeys = true := by
  native_decide

/-- 14. XIAO pin assignments use valid, unique pads and GPIOs. -/
theorem mcu_pins_valid_and_unique :
    mcuPinBindingsValid electricalSpec.mcuPadCount mcuPinBindings = true := by
  native_decide

/-- 15. Electrical ratings: VDD in [2.0, 3.6] V, LiPo charge ≤ 0.5C, ADC divider ≤ 3.1 V @ 4.2 V. -/
theorem electrical_ratings_safe : electricalSpec.isSafe := by
  dsimp only [ElectricalSpec.isSafe, electricalSpec]
  omega

/-- The low-profile parts under the plate must clear the switch and stabilizer
    openings, other top-side components, the board edge and the antenna. -/
def pcbPlacementsValid : Bool :=
  let top := nonKeyComponents.filter (fun c => c.side != .bottom)
  let refs := allKeys.map (·.ref) ++ top.map (·.ref) ++ pcbPlacements.map (·.ref)
  refs.length == 143 && refs.eraseDups.length == 143 &&
  allPairs pcbPlacements (fun a b => obbSeparatedBy a.bounds b.bounds 500) &&
  pcbPlacements.all (fun p =>
    insideBoard 500 p.bounds &&
    obbSeparatedBy bleAntennaKeepOut.toOBB p.bounds 2000 &&
    top.all (fun c => obbSeparatedBy c.bodyOBB p.bounds 500) &&
    allKeys.all (fun k => obbSeparatedBy k.plateCutoutOBB p.bounds 500))

theorem pcb_placements_valid : pcbPlacementsValid = true := by
  native_decide

/-- Master verification certificate required to export downstream ECAD/MCAD/RMK specs. -/
structure VerifiedDesign where
  boardRegions     : boardRegionsValid = true
  keyCount         : allKeys.length = 65
  stabCount        : (allKeys.filter KeySpec.hasStabilizer).length = 5
  plateCutoutClear : allPairs allKeys (fun a b => obbSeparatedBy a.plateCutoutOBB b.plateCutoutOBB 4300) = true
  keycapClear      : allPairs allKeys (fun a b => obbSeparatedBy a.keycapOBB b.keycapOBB 800) = true
  cutoutsInside    : allKeys.all (fun k => insideBoard 2400 k.plateCutoutOBB) = true
  compsInside      : nonKeyComponents.all (fun c => insideBoard 300 c.bodyOBB) = true
  compsDisjoint    : allPairs nonKeyComponents (fun a b =>
                       if a.side == b.side || a.side == .both || b.side == .both then
                         obbSeparatedBy a.bodyOBB b.bodyOBB 1000
                       else true) = true
  compsNoSwHit     : nonKeyComponents.all (fun c =>
                       allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.plateCutoutOBB 3000)) = true
  compsNoCapHit    : nonKeyComponents.all (fun c =>
                       allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.keycapOBB 1000)) = true
  rfClearComps     : (nonKeyComponents.filter (fun c => c.ref != "U1")).all (fun c =>
                       obbSeparatedBy bleAntennaKeepOut.toOBB c.bodyOBB 2000) = true
  rfClearSwitches  : allKeys.all (fun k =>
                       obbSeparatedBy bleAntennaKeepOut.toOBB k.plateCutoutOBB 10000) = true
  gasketValid      : gasketCaseSpec.isValid
  matrixBounds     : allKeysInMatrixBounds allKeys electricalSpec.matrixRows electricalSpec.matrixCols = true
  matrixUnique     : allMatrixCellsUnique allKeys = true
  refsUnique       : allKeyRefsUnique allKeys = true
  pcbPartsValid    : pcbPlacementsValid = true
  mcuPinsValid     : mcuPinBindingsValid electricalSpec.mcuPadCount mcuPinBindings = true
  elecSafe         : electricalSpec.isSafe

theorem verifiedDboardAlice15 : VerifiedDesign where
  boardRegions     := board_regions_valid
  keyCount         := key_count_is_65
  stabCount        := stabilized_key_count_is_5
  plateCutoutClear := plate_cutouts_separated_by_4_3mm
  keycapClear      := keycaps_separated_by_0_8mm
  cutoutsInside    := plate_cutouts_inside_board_by_2_4mm
  compsInside      := non_key_components_inside_board
  compsDisjoint    := same_side_components_non_overlapping
  compsNoSwHit     := components_disjoint_from_switches
  compsNoCapHit    := components_disjoint_from_keycaps
  rfClearComps     := antenna_keepout_clear_of_components
  rfClearSwitches  := antenna_keepout_clear_of_switches
  gasketValid      := gasket_case_spec_valid
  matrixBounds     := matrix_bounds_valid
  matrixUnique     := matrix_cells_unique
  refsUnique       := key_refs_unique
  pcbPartsValid    := pcb_placements_valid
  mcuPinsValid     := mcu_pins_valid_and_unique
  elecSafe         := electrical_ratings_safe

end DboardAlice15

namespace DboardAlice15.Split

def fits (h : Hand) (margin : Int) (b : OBB) : Bool :=
  insideRoundedConvex (body h) pcbOuterRadius margin b ||
  insideRoundedConvex (bay h) pcbOuterRadius margin b

def geometryOK (h : Hand) : Bool :=
  let cc := components h
  let ks := keys h
  let rf := (antenna h).toOBB
  let pp := placements h
  let top := cc.filter (·.side == .top)
  let refs := ks.map (·.ref) ++ top.map (·.ref) ++ pp.map (·.ref)
  isStrictlyConvexCCW (body h) && isStrictlyConvexCCW (bay h) &&
  [body h, bay h, outline h].all (fun v => filletsFit v pcbOuterRadius) &&
  refs.length == 2 * ks.length + 11 && refs.eraseDups.length == refs.length &&
  ks.all (fun k => fits h 2400 k.plateCutoutOBB &&
                    obbSeparatedBy rf k.plateCutoutOBB 10000) &&
  allPairs cc (fun a b => a.side != b.side || obbSeparatedBy a.bodyOBB b.bodyOBB 1000) &&
  cc.all (fun c => fits h 300 c.bodyOBB &&
    (c.ref == "U1" || obbSeparatedBy rf c.bodyOBB 2000) &&
    ks.all (fun k => obbSeparatedBy c.bodyOBB k.plateCutoutOBB 3000 &&
                      obbSeparatedBy c.bodyOBB k.keycapOBB 1000)) &&
  allPairs pp (fun a b => obbSeparatedBy a.bounds b.bounds 500) &&
  pp.all (fun p => fits h 500 p.bounds && obbSeparatedBy rf p.bounds 2000 &&
    top.all (fun c => obbSeparatedBy c.bodyOBB p.bounds 500) &&
    ks.all (fun k => obbSeparatedBy k.plateCutoutOBB p.bounds 500))

def splitValid : Bool :=
  (keys .left).length == 30 && (keys .right).length == 35 &&
  hands.all (fun h => allKeysInMatrixBounds (keys h) 8 5 &&
                       allMatrixCellsUnique (keys h) && geometryOK h) &&
  allKeys.all (fun k => hands.any (fun h =>
    (keys h).any (fun localKey => { localKey with col := localKey.col + colOffset h } == k)))

theorem verifiedSplit : splitValid = true := by native_decide

end DboardAlice15.Split
