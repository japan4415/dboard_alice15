import DboardAlice15.Proofs

namespace DboardAlice15

/-!
Formal verification of the Schemalyzer Schematic Review Checklist (Sections 2–9)
for `dboard_alice15` ver.4 (`Seeed Studio XIAO nRF52840` + `2x 74HC595D` + `RMK` Rust/Vial).
Section 10 (ERC / real-netlist connectivity) is verified directly against the compiled
`ecad/build/default.net` by `formal/NetlistErc.lean` (`lake exe verify-netlist`).
-/

inductive CapDielectric where
  | c0g
  | x5r
  | x7r
  | y5v
  deriving Repr, DecidableEq

structure ResistorBomItem where
  ref          : String
  mpn          : String
  lcsc         : String
  pkg          : String  -- "0603"
  ohm          : Int     -- resistance in ohms
  maxVoltageMv : Int     -- worst-case steady voltage across resistor (mV)
  ratedPowerMw : Int     -- datasheet power rating (mW), e.g., 100 mW for 0603
  deriving Repr, DecidableEq

structure CapacitorBomItem where
  ref            : String
  mpn            : String
  lcsc           : String
  pkg            : String  -- "0603"
  dielectric     : CapDielectric
  capacitanceNf  : Int     -- nF (1 uF = 1000 nF)
  maxAppliedMv   : Int     -- worst-case DC voltage across capacitor (mV)
  ratedVoltageMv : Int     -- datasheet voltage rating (mV)
  deriving Repr, DecidableEq

/-- Complete parent-PCB resistor BOM matching `ecad/elec/src/{components,dboard_alice15}.ato`. -/
def allResistors : List ResistorBomItem :=
  [ { ref := "led.r1", mpn := "0603WAF3300T5E", lcsc := "C23138", pkg := "0603", ohm := 330, maxVoltageMv := 1500, ratedPowerMw := 100 }
  ]

/-- Complete parent-PCB ceramic capacitor BOM matching `ecad/elec/src/{components,dboard_alice15}.ato`
    (all ratings verified against Samsung / Yageo / JLCPCB Basic datasheets). -/
def allCapacitors : List CapacitorBomItem :=
  [ { ref := "shifter.c_u2", mpn := "CC0603KRX7R9BB104", lcsc := "C14663", pkg := "0603", dielectric := .x7r, capacitanceNf := 100,  maxAppliedMv := 3400, ratedVoltageMv := 50000 }
  , { ref := "shifter.c_u3", mpn := "CC0603KRX7R9BB104", lcsc := "C14663", pkg := "0603", dielectric := .x7r, capacitanceNf := 100,  maxAppliedMv := 3400, ratedVoltageMv := 50000 }
  , { ref := "c_vdd_bulk",   mpn := "CL10A105KB8NNNC",   lcsc := "C15849", pkg := "0603", dielectric := .x5r, capacitanceNf := 1000, maxAppliedMv := 3400, ratedVoltageMv := 50000 }
  ]

/-- Power-stage, 74HC595 logic/current, protection, and TELEC RF parameters (exact integers). -/
structure PowerAndProtectionSpec where
  -- Section 2: XIAO nRF52840 onboard USB-C + BQ25101 charger + 3.3V LDO budget
  usbPortMaxMa         : Int := 500
  sysPeakLoadMa        : Int := 35    -- nRF52840 TX (15 mA) + 2x 74HC595 + LED (4 mA) + scan (16 mA)
  chargerMaxMa         : Int := 100   -- XIAO onboard BQ25101 high-current mode (<= 0.5C for 250 mAh LiPo)
  -- C&K PCM12SMTR contact rating, PCM Series datasheet (2025-03-14), p. 1
  cutoffRatedMa        : Int := 300
  cutoffRatedMv        : Int := 6000
  xiaoLdoVoutMinMv     : Int := 3200
  xiaoLdoVoutMaxMv     : Int := 3400
  xiaoLdoImaxMa        : Int := 250   -- XIAO onboard 3.3V LDO output capability
  -- Section 2 & 4: 74HC595D (C5947, SOIC-16) operating range & current limits @ 3.3V
  hc595VccMinMv        : Int := 2000
  hc595VccMaxMv        : Int := 6000
  hc595PinRecMa        : Int := 6     -- recommended per-pin current at 3.3V
  hc595PkgMaxMa        : Int := 70    -- absolute continuous VCC/GND package limit
  hc595TotalLoadMa     : Int := 12    -- 1 active scan col (<1 mA) + Q10 Logo LED (4 mA) + margin
  -- Section 3: CMOS 3.3V logic margin across 1N4148W matrix diode (col2row)
  hc595VohLightMv      : Int := 3200  -- 74HC595 VOH @ 3.3V, 250 uA CMOS load (datasheet >= Vcc - 0.1V)
  diodeVfAtScanMv      : Int := 550   -- 1N4148W Vf at ~0.25 mA (13k internal pull-down)
  nrfVihMinMv          : Int := 2310  -- 0.7 * 3300 mV (3200 - 550 = 2650 mV > 2310 mV)
  -- Section 4: Active diode rating
  matrixDiodeVrMaxMv   : Int := 75000
  -- Section 9: EMC / TELEC TX power (Seeed Studio XIAO nRF52840 TELEC 211-220207)
  telecTxPowerDbm      : Int := 0
  telecMaxAllowedDbm   : Int := 4
  deriving Repr, DecidableEq

def powerProtSpec : PowerAndProtectionSpec := {}

/-! ### Section 2: Power Supply Design -/

/-- Sec 2.1: Total USB draw (system + XIAO onboard charger = 135 mA) stays well within 500 mA USB 2.0 budget,
    and XIAO onboard 3.3V LDO has >= 20% (actual 7.1x) current margin over system peak load. -/
theorem sec2_power_budget_and_ldo_margin :
    let p := powerProtSpec
    p.sysPeakLoadMa + p.chargerMaxMa ≤ p.usbPortMaxMa ∧
    5 * p.xiaoLdoImaxMa ≥ 6 * p.sysPeakLoadMa ∧
    p.hc595VccMinMv ≤ p.xiaoLdoVoutMinMv ∧
    p.xiaoLdoVoutMaxMv ≤ p.hc595VccMaxMv ∧
    p.xiaoLdoVoutMaxMv ≤ electricalSpec.vddMaxMv := by
  dsimp only [powerProtSpec, electricalSpec]
  omega

/-- Sec 2.2: 74HC595D per-pin LED load (<= 6 mA) and total package current (<= 70 mA with > 5x margin). -/
theorem sec2_hc595_current_and_decoupling :
    let p := powerProtSpec
    p.hc595TotalLoadMa * 5 ≤ p.hc595PkgMaxMa ∧
    electricalSpec.ledMaxMa ≤ p.hc595PinRecMa ∧
    allCapacitors.any (fun c => c.ref == "shifter.c_u2" && decide (c.capacitanceNf ≥ 100)) = true ∧
    allCapacitors.any (fun c => c.ref == "shifter.c_u3" && decide (c.capacitanceNf ≥ 100)) = true ∧
    allCapacitors.any (fun c => c.ref == "c_vdd_bulk" && decide (c.capacitanceNf ≥ 1000)) = true := by
  refine ⟨by dsimp only [powerProtSpec]; omega, by dsimp only [powerProtSpec, electricalSpec]; omega,
          by decide, by decide, by decide⟩

/-! ### Section 3: Signal Integrity -/

/-- Sec 3: Single 3.3V CMOS domain — 74HC595 high output minus single 1N4148W diode drop strictly exceeds
    nRF52840 V_IH (0.7 * VDD = 2.31 V), and XIAO onboard battery divider stays <= 3.1V @ 4.2V. -/
theorem sec3_signal_integrity_valid :
    powerProtSpec.hc595VohLightMv - powerProtSpec.diodeVfAtScanMv > powerProtSpec.nrfVihMinMv ∧
    allResistors.any (fun r => r.ref == "led.r1" && decide (r.ohm = 330)) = true ∧
    electricalSpec.lipoFullMv * electricalSpec.vbatDivBotKohm
      ≤ 3100 * (electricalSpec.vbatDivTopKohm + electricalSpec.vbatDivBotKohm) := by
  refine ⟨by dsimp only [powerProtSpec]; omega, by decide, ?_⟩
  dsimp only [electricalSpec]
  omega

/-! ### Section 4: Component Verification (Passives & Actives) -/

/-- Exact worst-case resistor power <= 50% of rated power:
    2 * V_mV^2 <= ratedPowerMw * R_ohm * 1000. -/
def resistorPowerDerated50 (r : ResistorBomItem) : Bool :=
  decide (r.ohm > 0 ∧ 2 * r.maxVoltageMv * r.maxVoltageMv ≤ r.ratedPowerMw * r.ohm * 1000)

/-- Sec 4.1: Every resistor on the parent PCB dissipates <= 50% of its power rating. -/
theorem sec4_all_resistors_power_derated :
    allResistors.all resistorPowerDerated50 = true := by
  decide

/-- Capacitor voltage derating (rated >= 2 * maxApplied) & stable dielectric (C0G/X5R/X7R). -/
def capacitorDeratedAndDielectricOk (c : CapacitorBomItem) : Bool :=
  decide (c.ratedVoltageMv ≥ 2 * c.maxAppliedMv ∧ c.dielectric ≠ .y5v)

/-- Sec 4.2: Every ceramic capacitor has >= 2x voltage rating and X5R/X7R/C0G dielectric. -/
theorem sec4_all_capacitors_derated_and_dielectric :
    allCapacitors.all capacitorDeratedAndDielectricOk = true := by
  decide

/-- Sec 4.3: 1N4148W matrix diodes & 74HC595D operate far below absolute maximum ratings. -/
theorem sec4_active_semiconductors_safe :
    let p := powerProtSpec
    10 * p.xiaoLdoVoutMaxMv ≤ p.matrixDiodeVrMaxMv ∧
    p.xiaoLdoVoutMaxMv + 2000 ≤ p.hc595VccMaxMv := by
  dsimp only [powerProtSpec]
  omega

/-! ### Section 5: Microcontroller (Seeed Studio XIAO nRF52840) & Shift Registers -/

/-- Sec 5: All 16 XIAO pads (14 edge + BAT+/BAT-) and all 11 GPIO bindings are unique,
    and 8x10 matrix (80 slots) covers all 65 keys injectively. -/
theorem sec5_mcu_and_shifter_pins_valid :
    mcuPinBindings.length = 16 ∧
    mcuPinBindingsValid electricalSpec.mcuPadCount mcuPinBindings = true ∧
    allKeysInMatrixBounds allKeys electricalSpec.matrixRows electricalSpec.matrixCols = true ∧
    allMatrixCellsUnique allKeys = true := by
  exact ⟨rfl, mcu_pins_valid_and_unique, matrix_bounds_valid, matrix_cells_unique⟩

/-! ### Section 6: Protection & Safety -/

/-- Check the selected switch against full cell voltage, maximum charging
    current and peak battery load. -/
def cutoffRatingsOk : Prop :=
    nonKeyComponents.any (fun c =>
      c.ref == "K1" && c.part == "PCM12SMTR_PWR_SW" && c.lcsc == "C221841") = true ∧
    electricalSpec.lipoFullMv ≤ powerProtSpec.cutoffRatedMv ∧
    electricalSpec.lipoChargeMa = powerProtSpec.chargerMaxMa ∧
    powerProtSpec.chargerMaxMa ≤ powerProtSpec.cutoffRatedMa ∧
    powerProtSpec.sysPeakLoadMa ≤ powerProtSpec.cutoffRatedMa

/-- Sec 6: K1 contact ratings and a LiPo charge rate at or below 0.5C. -/
theorem sec6_protection_and_cutoff_valid :
    cutoffRatingsOk ∧ 2 * electricalSpec.lipoChargeMa ≤ electricalSpec.lipoCapacityMah := by
  unfold cutoffRatingsOk
  decide

/-! ### Section 7: Testability & Status Indicators -/

/-- Required test-point net names (verified against actual compiled netlist in NetlistErc.lean). -/
def requiredTestPointNets : List String :=
  ["vbus", "vdd", "vbat_raw", "gnd"]

theorem sec7_testpoints_and_led_defined :
    requiredTestPointNets.length = 4 ∧
    nonKeyComponents.any (fun c => c.ref == "D68" && c.part == "Logo_LED") = true ∧
    nonKeyComponents.any (fun c => c.ref == "U3" && c.part == "74HC595D_COL8_9_LED") = true := by
  decide

/-! ### Section 8: Manufacturing & BOM Optimization (Single-Side Economic PCBA) -/

/-- Sec 8.1: Every passive R/C uses standardized 0603 package, has non-empty MPN & LCSC,
    and identical (value, package) pairs consolidate onto a single LCSC part number. -/
theorem sec8_bom_standardization_and_consolidation :
    allResistors.all (fun r => r.pkg == "0603" && r.mpn != "" && r.lcsc != "") = true ∧
    allCapacitors.all (fun c => c.pkg == "0603" && c.mpn != "" && c.lcsc != "") = true ∧
    allPairs allResistors (fun a b =>
      if a.ohm == b.ohm && a.pkg == b.pkg then a.lcsc == b.lcsc else true) = true ∧
    allPairs allCapacitors (fun a b =>
      if a.capacitanceNf == b.capacitanceNf && a.pkg == b.pkg then a.lcsc == b.lcsc else true) = true := by
  decide

/-- Sec 8.2: Every soldered SMD component in `nonKeyComponents` is placed on `.top`
    (only non-soldered plug-in LiPo `BAT1` is on `.bottom`), enabling single-side JLCPCB Economic PCBA. -/
theorem sec8_single_side_economic_pcba :
    (nonKeyComponents.filter (fun c => c.ref != "BAT1")).all (fun c => c.side == .top) = true := by
  decide

/-! ### Section 9: EMC & Compliance (TELEC 211-220207) -/

/-- Sec 9: XIAO BLE RF antenna keep-out proven clear of all components & switches,
    and configured BLE TX power strictly within TELEC rating (0 dBm <= 4 dBm). -/
theorem sec9_emc_and_telec_valid :
    (nonKeyComponents.filter (fun c => c.ref != "U1")).all (fun c =>
      obbSeparatedBy bleAntennaKeepOut.toOBB c.bodyOBB 2000) = true ∧
    allKeys.all (fun k =>
      obbSeparatedBy bleAntennaKeepOut.toOBB k.plateCutoutOBB 10000) = true ∧
    powerProtSpec.telecTxPowerDbm ≤ powerProtSpec.telecMaxAllowedDbm := by
  refine ⟨antenna_keepout_clear_of_components, antenna_keepout_clear_of_switches, ?_⟩
  dsimp only [powerProtSpec]
  omega

/-- Master certificate bundling all 12 Schemalyzer Checklist Sections 2–9 theorems for ver.4. -/
structure VerifiedSchematicChecklist where
  sec2_budget : powerProtSpec.sysPeakLoadMa + powerProtSpec.chargerMaxMa ≤ powerProtSpec.usbPortMaxMa
  sec2_hc595  : powerProtSpec.hc595TotalLoadMa * 5 ≤ powerProtSpec.hc595PkgMaxMa
  sec3_sig    : powerProtSpec.hc595VohLightMv - powerProtSpec.diodeVfAtScanMv > powerProtSpec.nrfVihMinMv
  sec4_res    : allResistors.all resistorPowerDerated50 = true
  sec4_cap    : allCapacitors.all capacitorDeratedAndDielectricOk = true
  sec4_semi   : 10 * powerProtSpec.xiaoLdoVoutMaxMv ≤ powerProtSpec.matrixDiodeVrMaxMv
  sec5_mcu    : mcuPinBindingsValid electricalSpec.mcuPadCount mcuPinBindings = true
  sec6_prot   : cutoffRatingsOk ∧ 2 * electricalSpec.lipoChargeMa ≤ electricalSpec.lipoCapacityMah
  sec7_tp     : requiredTestPointNets.length = 4
  sec8_bom    : allResistors.all (fun r => r.pkg == "0603" && r.mpn != "" && r.lcsc != "") = true
  sec8_1side  : (nonKeyComponents.filter (fun c => c.ref != "BAT1")).all (fun c => c.side == .top) = true
  sec9_telec  : powerProtSpec.telecTxPowerDbm ≤ powerProtSpec.telecMaxAllowedDbm

theorem verifiedChecklistDboardAlice15 : VerifiedSchematicChecklist where
  sec2_budget := sec2_power_budget_and_ldo_margin.1
  sec2_hc595  := sec2_hc595_current_and_decoupling.1
  sec3_sig    := sec3_signal_integrity_valid.1
  sec4_res    := sec4_all_resistors_power_derated
  sec4_cap    := sec4_all_capacitors_derated_and_dielectric
  sec4_semi   := sec4_active_semiconductors_safe.1
  sec5_mcu    := sec5_mcu_and_shifter_pins_valid.2.1
  sec6_prot   := sec6_protection_and_cutoff_valid
  sec7_tp     := sec7_testpoints_and_led_defined.1
  sec8_bom    := sec8_bom_standardization_and_consolidation.1
  sec8_1side  := sec8_single_side_economic_pcba
  sec9_telec  := sec9_emc_and_telec_valid.2.2

end DboardAlice15
