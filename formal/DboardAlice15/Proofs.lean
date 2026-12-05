import DboardAlice15.Geometry
import DboardAlice15.Electrical
import DboardAlice15.Spec

namespace DboardAlice15

/-- 1. Board outline is a strictly convex CCW 6-gon. -/
theorem board_outline_is_convex_ccw :
    isStrictlyConvexCCW boardOutline = true := by
  native_decide

/-- 2. Exact key count is 65. -/
theorem key_count_is_65 :
    allKeys.length = 65 := by
  decide

/-- 3. All 2,080 pairs of 14×14 mm Cherry MX switch cutouts are separated by ≥ 4.80 mm. -/
theorem switch_cutouts_separated_by_4_8mm :
    allPairs allKeys (fun a b => obbSeparatedBy a.switchCutoutOBB b.switchCutoutOBB 4800) = true := by
  native_decide

/-- 4. All 2,080 pairs of rotated keycap footprints are separated by ≥ 0.80 mm. -/
theorem keycaps_separated_by_0_8mm :
    allPairs allKeys (fun a b => obbSeparatedBy a.keycapOBB b.keycapOBB 800) = true := by
  native_decide

/-- 5. Every 14×14 mm switch cutout lies strictly inside the board outline with ≥ 2.40 mm margin. -/
theorem switch_cutouts_inside_board_by_2_4mm :
    allKeys.all (fun k => obbInsideConvexWithMargin boardOutline 2400 k.switchCutoutOBB) = true := by
  native_decide

/-- 6. Every non-key electronic component body lies strictly inside the board outline (≥ 0.30 mm margin). -/
theorem non_key_components_inside_board :
    nonKeyComponents.all (fun c => obbInsideConvexWithMargin boardOutline 300 c.bodyOBB) = true := by
  native_decide

/-- 7. No two non-key components on the same side of the PCB collide (≥ 0.80 mm clearance). -/
theorem same_side_components_non_overlapping :
    allPairs nonKeyComponents (fun a b =>
      if a.side == b.side || a.side == .both || b.side == .both then
        obbSeparatedBy a.bodyOBB b.bodyOBB 800
      else true) = true := by
  native_decide

/-- 8. No non-key component collides with any of the 65 switch cutouts (≥ 1.00 mm clearance). -/
theorem components_disjoint_from_switches :
    nonKeyComponents.all (fun c =>
      allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.switchCutoutOBB 1000)) = true := by
  native_decide

/-- 9. Z-axis stackup satisfies all mechanical clearances. -/
theorem z_stackup_valid : zStackup.isValid := by
  dsimp only [ZStackup.isValid, zStackup]
  omega

/-- 9b. Applying the general parametric stackup theorem to dboard_alice15. -/
theorem z_stackup_total_height_proven :
    zStackup.totalHeightUm ≥
      zStackup.bottomPlateUm + zStackup.batteryHeightUm + zStackup.pcbThicknessUm + zStackup.bleMicroProHUm + 1000 :=
  valid_stackup_total_height_safe zStackup z_stackup_valid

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

/-- 13. MCU pinout: all 25 active bindings are in pins 1..26 with zero conflicts. -/
theorem mcu_pins_valid_and_unique :
    mcuPinBindingsValid mcuPinBindings = true := by
  native_decide

/-- 14. Electrical ratings: 2×AAA series voltage ≤ 3.3V BAT limit and LED current in [5, 25] mA. -/
theorem electrical_ratings_safe : electricalSpec.isSafe := by
  dsimp only [ElectricalSpec.isSafe, electricalSpec]
  omega

/-- Master verification certificate required to export downstream ECAD/MCAD specs. -/
structure VerifiedDesign where
  convexBoard    : isStrictlyConvexCCW boardOutline = true
  keyCount       : allKeys.length = 65
  switchClear    : allPairs allKeys (fun a b => obbSeparatedBy a.switchCutoutOBB b.switchCutoutOBB 4800) = true
  keycapClear    : allPairs allKeys (fun a b => obbSeparatedBy a.keycapOBB b.keycapOBB 800) = true
  switchesInside : allKeys.all (fun k => obbInsideConvexWithMargin boardOutline 2400 k.switchCutoutOBB) = true
  compsInside    : nonKeyComponents.all (fun c => obbInsideConvexWithMargin boardOutline 300 c.bodyOBB) = true
  compsDisjoint  : allPairs nonKeyComponents (fun a b =>
                     if a.side == b.side || a.side == .both || b.side == .both then
                       obbSeparatedBy a.bodyOBB b.bodyOBB 800
                     else true) = true
  compsNoSwHit   : nonKeyComponents.all (fun c =>
                     allKeys.all (fun k => obbSeparatedBy c.bodyOBB k.switchCutoutOBB 1000)) = true
  stackupValid   : zStackup.isValid
  matrixBounds   : allKeysInMatrixBounds allKeys electricalSpec.matrixRows electricalSpec.matrixCols = true
  matrixUnique   : allMatrixCellsUnique allKeys = true
  refsUnique     : allKeyRefsUnique allKeys = true
  mcuPinsValid   : mcuPinBindingsValid mcuPinBindings = true
  elecSafe       : electricalSpec.isSafe

theorem verifiedDboardAlice15 : VerifiedDesign where
  convexBoard    := board_outline_is_convex_ccw
  keyCount       := key_count_is_65
  switchClear    := switch_cutouts_separated_by_4_8mm
  keycapClear    := keycaps_separated_by_0_8mm
  switchesInside := switch_cutouts_inside_board_by_2_4mm
  compsInside    := non_key_components_inside_board
  compsDisjoint  := same_side_components_non_overlapping
  compsNoSwHit   := components_disjoint_from_switches
  stackupValid   := z_stackup_valid
  matrixBounds   := matrix_bounds_valid
  matrixUnique   := matrix_cells_unique
  refsUnique     := key_refs_unique
  mcuPinsValid   := mcu_pins_valid_and_unique
  elecSafe       := electrical_ratings_safe

end DboardAlice15
