import DboardAlice15.Geometry
import DboardAlice15.Electrical
import DboardAlice15.Spec

namespace DboardAlice15

/-- 1. Board outline is a strictly convex CCW 6-gon. -/
theorem board_outline_is_convex_ccw :
    isStrictlyConvexCCW boardOutline = true := by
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
    allKeys.all (fun k => obbInsideConvexWithMargin boardOutline 2400 k.plateCutoutOBB) = true := by
  native_decide

/-- 6. Every non-key electronic component body lies strictly inside the board outline (≥ 0.70 mm margin). -/
theorem non_key_components_inside_board :
    nonKeyComponents.all (fun c => obbInsideConvexWithMargin boardOutline 700 c.bodyOBB) = true := by
  native_decide

/-- 7. No two non-key components on the same side of the PCB collide (≥ 5.00 mm clearance). -/
theorem same_side_components_non_overlapping :
    allPairs nonKeyComponents (fun a b =>
      if a.side == b.side || a.side == .both || b.side == .both then
        obbSeparatedBy a.bodyOBB b.bodyOBB 5000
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

/-- 9. 3D-printed gasket-mount case Z-stackup, wall thickness, and M3 insert boss clearances are valid. -/
theorem gasket_case_spec_valid : gasketCaseSpec.isValid := by
  dsimp only [GasketCaseSpec.isValid, gasketCaseSpec]
  omega

/-- 9b. Applying the parametric gasket stackup theorem to dboard_alice15 v2. -/
theorem gasket_stackup_height_proven :
    gasketCaseSpec.boardLocalHeightUm ≥
      gasketCaseSpec.bottomFloorMinUm + gasketCaseSpec.solderPinDepthUm + gasketCaseSpec.gasketMaxTravelUm +
      gasketCaseSpec.pcbThicknessUm + gasketCaseSpec.proMicroHeightUm + gasketCaseSpec.electronicsDeckUm + 3000 :=
  valid_gasket_stackup_safe gasketCaseSpec gasket_case_spec_valid

/-- 10. Key matrix bounds: all 65 keys lie in 10 × 8 matrix. -/
theorem matrix_bounds_valid :
    allKeysInMatrixBounds allKeys electricalSpec.matrixRows electricalSpec.matrixCols = true := by
  native_decide

/-- 11. Matrix injectivity: no two keys share a (row, col) cell. -/
theorem matrix_cells_unique :
    allMatrixCellsUnique allKeys = true := by
  native_decide

/-- 12. All key and diode reference designators are unique. -/
theorem key_refs_unique :
    allKeyRefsUnique allKeys = true := by
  native_decide

/-- 13. Wired 24-pin Pro Micro pinout: all 23 active bindings are in pins 1..24 with zero conflicts. -/
theorem mcu_pins_valid_and_unique :
    mcuPinBindingsValid electricalSpec.mcuPinCount mcuPinBindings = true := by
  native_decide

/-- 14. Electrical ratings: R1 = 150 Ω keeps LED current within [5, 25] mA on BOTH 3.3V and 5.0V Pro Micros. -/
theorem electrical_ratings_safe : electricalSpec.isSafe := by
  dsimp only [ElectricalSpec.isSafe, electricalSpec]
  omega

/-- Master verification certificate required to export downstream ECAD/MCAD specs. -/
structure VerifiedDesign where
  convexBoard      : isStrictlyConvexCCW boardOutline = true
  keyCount         : allKeys.length = 65
  stabCount        : (allKeys.filter KeySpec.hasStabilizer).length = 5
  plateCutoutClear : allPairs allKeys (fun a b => obbSeparatedBy a.plateCutoutOBB b.plateCutoutOBB 4300) = true
  keycapClear      : allPairs allKeys (fun a b => obbSeparatedBy a.keycapOBB b.keycapOBB 800) = true
  cutoutsInside    : allKeys.all (fun k => obbInsideConvexWithMargin boardOutline 2400 k.plateCutoutOBB) = true
  compsInside      : nonKeyComponents.all (fun c => obbInsideConvexWithMargin boardOutline 700 c.bodyOBB) = true
  compsDisjoint    : allPairs nonKeyComponents (fun a b =>
                       if a.side == b.side || a.side == .both || b.side == .both then
                         obbSeparatedBy a.bodyOBB b.bodyOBB 5000
                       else true) = true
  compsNoSwHit     : nonKeyComponents.all (fun c =>
                       allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.plateCutoutOBB 3000)) = true
  compsNoCapHit    : nonKeyComponents.all (fun c =>
                       allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.keycapOBB 1000)) = true
  gasketValid      : gasketCaseSpec.isValid
  matrixBounds     : allKeysInMatrixBounds allKeys electricalSpec.matrixRows electricalSpec.matrixCols = true
  matrixUnique     : allMatrixCellsUnique allKeys = true
  refsUnique       : allKeyRefsUnique allKeys = true
  mcuPinsValid     : mcuPinBindingsValid electricalSpec.mcuPinCount mcuPinBindings = true
  elecSafe         : electricalSpec.isSafe

theorem verifiedDboardAlice15 : VerifiedDesign where
  convexBoard      := board_outline_is_convex_ccw
  keyCount         := key_count_is_65
  stabCount        := stabilized_key_count_is_5
  plateCutoutClear := plate_cutouts_separated_by_4_3mm
  keycapClear      := keycaps_separated_by_0_8mm
  cutoutsInside    := plate_cutouts_inside_board_by_2_4mm
  compsInside      := non_key_components_inside_board
  compsDisjoint    := same_side_components_non_overlapping
  compsNoSwHit     := components_disjoint_from_switches
  compsNoCapHit    := components_disjoint_from_keycaps
  gasketValid      := gasket_case_spec_valid
  matrixBounds     := matrix_bounds_valid
  matrixUnique     := matrix_cells_unique
  refsUnique       := key_refs_unique
  mcuPinsValid     := mcu_pins_valid_and_unique
  elecSafe         := electrical_ratings_safe

end DboardAlice15
