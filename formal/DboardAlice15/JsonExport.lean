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
  s!"\{\"ref\": \"{c.ref}\", \"part\": \"{c.part}\", \"lcsc\": \"{c.lcsc}\", \"x_mm\": {umToMmJson c.center.x}, \"y_mm\": {umToMmJson c.center.y}, \"width_mm\": {umToMmJson c.widthUm}, \"height_mm\": {umToMmJson c.heightUm}, \"angle_deg\": {c.angle.toDegInt}, \"side\": {sideToJson c.side}}"

private def placementToJson (p : PcbPlacement) : String :=
  s!"\{\"ref\": \"{p.ref}\", \"x_mm\": {umToMmJson p.center.x}, \"y_mm\": {umToMmJson p.center.y}, \"width_mm\": {umToMmJson p.widthUm}, \"height_mm\": {umToMmJson p.heightUm}, \"angle_deg\": {p.angle.toDegInt}, \"side\": \"top\"}"

private def pinToJson (b : McuPinBinding) : String :=
  s!"\{\"net\": \"{b.netName}\", \"pad\": {b.padNum}, \"nrf\": \"{b.nrfName}\", \"zmk_port\": \"{b.zmkPort}\", \"zmk_pin\": {b.zmkPin}}"

private def joinLines (indent : String) (items : List String) : String :=
  String.intercalate (",\n" ++ indent) items

private def caseJson : String :=
  let gc := gasketCaseSpec
  s!"\"case_spec_mm\": \{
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
    \"lipo_thickness\": {umToMmJson gc.lipoThicknessUm},
    \"onboard_max_top_height\": {umToMmJson gc.onboardMaxTopHeightUm},
    \"wall_margin\": {umToMmJson gc.wallMarginUm},
    \"pcb_clearance\": {umToMmJson gc.pcbClearanceUm},
    \"gasket_tab_protrusion\": {umToMmJson gc.gasketTabProtrusionUm},
    \"gasket_tab_width\": {umToMmJson gc.gasketTabWidthUm},
    \"m3_insert_hole_dia\": {umToMmJson gc.m3InsertHoleDiaUm},
    \"m3_insert_radius_from_board\": {umToMmJson gc.m3InsertRadiusFromBoardUm},
    \"usb_cutout_width\": {umToMmJson gc.usbCutoutWidthUm},
    \"usb_cutout_height\": {umToMmJson gc.usbCutoutHeightUm},
    \"pwr_sw_cutout_width\": {umToMmJson gc.pwrSwCutoutWidthUm},
    \"pwr_sw_cutout_height\": {umToMmJson gc.pwrSwCutoutHeightUm},
    \"pwr_sw_finger_below_pcb\": {umToMmJson gc.pwrSwFingerBelowPcbUm}
  }"

private def outlineString (corners : List Pt) : String :=
  joinLines "    " ((polyCorners corners).map fun (a, p, b) =>
    let r := pcbCornerRadius a p b
    s!"\{\"x_mm\": {umToMmJson p.x}, \"y_mm\": {umToMmJson p.y}, \"pcb_radius_mm\": {umToMmJson r}}")

/-- Export the ver.5 XIAO, PCB, RMK and gasket case specification.
    Requires a `VerifiedDesign` proof certificate so unverified specs cannot be exported. -/
def renderVerifiedJson (_cert : VerifiedDesign) : String :=
  let outlineJson := outlineString boardOutline
  let keysJson    := joinLines "    " (allKeys.map keyToJson)
  let compsJson   := joinLines "    " (nonKeyComponents.map compToJson)
  let placementsJson := joinLines "    " (pcbPlacements.map placementToJson)
  let pinsJson    := joinLines "    " (mcuPinBindings.map pinToJson)
  let rf := bleAntennaKeepOut
  s!"\{
  \"project\": \"dboard_alice15\",
  \"version\": \"5.0-ansi104-xiao-nrf52840-hc595-rmk-mjf\",
  \"mcu\": \"Seeed Studio XIAO nRF52840 (TELEC 211-220207) + 2x 74HC595D\",
  \"firmware_target\": \"RMK (Rust / Embassy / Vial) + Hc595Matrix\",
  \"coordinate_system\": \"Y-up, CCW positive angle, mm\",
  \"verified_by\": \"Lean 4 formal proofs (DboardAlice15.Proofs.verifiedDboardAlice15)\",
  \"proven_invariants\": \{
    \"board_regions_valid\": true,
    \"key_count\": {allKeys.length},
    \"stabilized_key_count\": {(allKeys.filter KeySpec.hasStabilizer).length},
    \"min_plate_cutout_gap_mm\": 4.3,
    \"min_keycap_gap_mm\": 0.8,
    \"min_cutout_board_edge_margin_mm\": 2.4,
    \"min_component_board_edge_margin_mm\": 0.3,
    \"min_same_side_component_gap_mm\": 1.0,
    \"min_component_switch_gap_mm\": 3.0,
    \"min_component_keycap_gap_mm\": 1.0,
    \"rf_antenna_keepout_clear_of_components_mm\": 2.0,
    \"rf_antenna_keepout_clear_of_switches_mm\": 10.0,
    \"gasket_case_spec_valid\": true,
    \"matrix_8x10_hc595_injective\": true,
    \"xiao_16pad_unique\": true,
    \"lipo_74hc595_electrical_safe\": true
  },
  \"rf_keepout_mm\": \{
    \"name\": \"{rf.name}\",
    \"x_mm\": {umToMmJson rf.center.x},
    \"y_mm\": {umToMmJson rf.center.y},
    \"width_mm\": {umToMmJson rf.widthUm},
    \"height_mm\": {umToMmJson rf.heightUm}
  },
  {caseJson},
  \"board_outline\": [
    {outlineJson}
  ],
  \"keys\": [
    {keysJson}
  ],
  \"components\": [
    {compsJson}
  ],
  \"pcb_origin_mm\": {ptToJson pcbOrigin},
  \"pcb_placements\": [
    {placementsJson}
  ],
  \"mcu_pins\": [
    {pinsJson}
  ]
}
"


def renderSplitJson (_base : VerifiedDesign) (_split : Split.splitValid = true)
    (h : Split.Hand) : String :=
  let rf := Split.antenna h
  let hand := if h == .left then "left" else "right"
  let role := if h == .left then "central" else "peripheral"
  let dx := if h == .left then 0 else Split.translation
  s!"\{
  \"version\": \"6.0-wireless-split\",
  \"hand\": \"{hand}\", \"role\": \"{role}\",
  \"matrix\": \{\"rows\": 8, \"cols\": 5, \"col_offset\": {Split.colOffset h}},
  \"preview_x_mm\": {umToMmJson dx},
  \"preview_gap_mm\": {umToMmJson Split.gap},
  \"rf_keepout_mm\": \{
    \"name\": \"{rf.name}\",
    \"x_mm\": {umToMmJson rf.center.x}, \"y_mm\": {umToMmJson rf.center.y},
    \"width_mm\": {umToMmJson rf.widthUm}, \"height_mm\": {umToMmJson rf.heightUm}
  },
  {caseJson},
  \"board_outline\": [
    {outlineString (Split.outline h)}
  ],
  \"keys\": [
    {joinLines "    " ((Split.keys h).map keyToJson)}
  ],
  \"components\": [
    {joinLines "    " ((Split.components h).map compToJson)}
  ],
  \"pcb_origin_mm\": {ptToJson pcbOrigin},
  \"pcb_placements\": [
    {joinLines "    " ((Split.placements h).map placementToJson)}
  ],
  \"mcu_pins\": [
    {joinLines "    " (mcuPinBindings.map pinToJson)}
  ]
}
"

end DboardAlice15
