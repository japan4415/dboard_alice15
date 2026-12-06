import DboardAlice15.Proofs

namespace DboardAlice15

private def umToMmJson (um : Int) : String :=
  let neg := um < 0
  let absUm := um.natAbs
  let whole := absUm / 1000
  let frac := absUm % 1000
  let fracStr :=
    if frac < 10 then s!"00{frac}"
    else if frac < 100 then s!"0{frac}"
    else s!"{frac}"
  let sign := if neg then "-" else ""
  s!"{sign}{whole}.{fracStr}"

private def qtrUToJson (q : Int) : String :=
  let whole := q / 4
  let rem := q % 4
  let frac := match rem with
    | 0 => "0"
    | 1 => "25"
    | 2 => "5"
    | _ => "75"
  s!"{whole}.{frac}"

private def sideToJson : BoardSide → String
  | .top    => "\"top\""
  | .bottom => "\"bottom\""
  | .both   => "\"both\""

private def ptToJson (p : Pt) : String :=
  s!"\{\"x_mm\": {umToMmJson p.x}, \"y_mm\": {umToMmJson p.y}}"

private def keyToJson (k : KeySpec) : String :=
  let stab := if k.hasStabilizer then "true" else "false"
  s!"\{\"ref\": \"{k.ref}\", \"diode\": \"{k.diodeRef}\", \"u\": {qtrUToJson k.widthQtrU}, \"stabilizer\": {stab}, \"x_mm\": {umToMmJson k.center.x}, \"y_mm\": {umToMmJson k.center.y}, \"angle_deg\": {k.angle.toDegInt}, \"row\": {k.row}, \"col\": {k.col}}"

private def compToJson (c : ComponentSpec) : String :=
  s!"\{\"ref\": \"{c.ref}\", \"part\": \"{c.part}\", \"x_mm\": {umToMmJson c.center.x}, \"y_mm\": {umToMmJson c.center.y}, \"width_mm\": {umToMmJson c.widthUm}, \"height_mm\": {umToMmJson c.heightUm}, \"angle_deg\": {c.angle.toDegInt}, \"side\": {sideToJson c.side}}"

private def pinToJson (b : McuPinBinding) : String :=
  s!"\{\"net\": \"{b.netName}\", \"pin\": {b.pinNum}}"

private def joinLines (indent : String) (items : List String) : String :=
  String.intercalate (",\n" ++ indent) items

/-- Export verified v2 wired gasket-mount hardware specification JSON.
    Requires a `VerifiedDesign` proof certificate so unverified specs cannot be exported. -/
def renderVerifiedJson (_cert : VerifiedDesign) : String :=
  let outlineJson := joinLines "    " (boardOutline.map ptToJson)
  let keysJson    := joinLines "    " (allKeys.map keyToJson)
  let compsJson   := joinLines "    " (nonKeyComponents.map compToJson)
  let pinsJson    := joinLines "    " (mcuPinBindings.map pinToJson)
  let gc := gasketCaseSpec
  s!"\{
  \"project\": \"dboard_alice15\",
  \"version\": \"2.0-wired-gasket-3dprint\",
  \"coordinate_system\": \"Y-up, CCW positive angle, mm\",
  \"verified_by\": \"Lean 4 formal proofs (DboardAlice15.Proofs.verifiedDboardAlice15)\",
  \"proven_invariants\": \{
    \"board_convex_ccw\": true,
    \"key_count\": {allKeys.length},
    \"stabilized_key_count\": {(allKeys.filter KeySpec.hasStabilizer).length},
    \"min_plate_cutout_gap_mm\": 4.3,
    \"min_keycap_gap_mm\": 0.8,
    \"min_cutout_board_edge_margin_mm\": 2.4,
    \"min_component_board_edge_margin_mm\": 0.7,
    \"min_same_side_component_gap_mm\": 5.0,
    \"min_component_switch_gap_mm\": 3.0,
    \"min_component_keycap_gap_mm\": 1.0,
    \"gasket_case_spec_valid\": true,
    \"matrix_10x8_injective\": true,
    \"mcu_24pin_unique\": true,
    \"dual_rail_3v3_5v0_led_safe\": true
  },
  \"case_spec_mm\": \{
    \"typing_tilt_deg\": {gc.typingTiltDeg},
    \"bottom_floor_min\": {umToMmJson gc.bottomFloorMinUm},
    \"under_pcb_cavity\": {umToMmJson gc.underPcbCavityUm},
    \"pcb_thickness\": {umToMmJson gc.pcbThicknessUm},
    \"switch_plate_gap\": {umToMmJson gc.switchPlateGapUm},
    \"top_plate\": {umToMmJson gc.topPlateUm},
    \"top_bezel_above_plate\": {umToMmJson gc.topBezelAbovePlateUm},
    \"electronics_deck\": {umToMmJson gc.electronicsDeckUm},
    \"board_local_height\": {umToMmJson gc.boardLocalHeightUm},
    \"gasket_uncompressed\": {umToMmJson gc.gasketUncompressedUm},
    \"gasket_compressed\": {umToMmJson gc.gasketCompressedUm},
    \"gasket_max_travel\": {umToMmJson gc.gasketMaxTravelUm},
    \"pro_micro_height\": {umToMmJson gc.proMicroHeightUm},
    \"wall_margin\": {umToMmJson gc.wallMarginUm},
    \"pcb_clearance\": {umToMmJson gc.pcbClearanceUm},
    \"gasket_tab_protrusion\": {umToMmJson gc.gasketTabProtrusionUm},
    \"gasket_tab_width\": {umToMmJson gc.gasketTabWidthUm},
    \"m3_insert_hole_dia\": {umToMmJson gc.m3InsertHoleDiaUm},
    \"m3_insert_radius_from_board\": {umToMmJson gc.m3InsertRadiusFromBoardUm},
    \"usb_cutout_width\": {umToMmJson gc.usbCutoutWidthUm},
    \"usb_cutout_height\": {umToMmJson gc.usbCutoutHeightUm}
  },
  \"board_outline\": [
    {outlineJson}
  ],
  \"keys\": [
    {keysJson}
  ],
  \"components\": [
    {compsJson}
  ],
  \"mcu_pins\": [
    {pinsJson}
  ]
}
"

end DboardAlice15
