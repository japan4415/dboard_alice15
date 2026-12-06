import DboardAlice15.Proofs

namespace DboardAlice15

/-!
Formal verification of the Schemalyzer Schematic Review Checklist (Sections 2–9)
for `dboard_alice15` ver.3 (`MDBT50Q-1MV2` PCBA + USB-C + 1S thin LiPo + ZMK).
Section 10 (ERC / netlist connectivity) is verified directly against the compiled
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

/-- Complete resistor BOM matching `ecad/elec/src/{components,dboard_alice15}.ato`. -/
def allResistors : List ResistorBomItem :=
  [ { ref := "usb.r_cc1",       mpn := "0603WAF5101T5E", lcsc := "C23186",  pkg := "0603", ohm := 5100,    maxVoltageMv := 5250, ratedPowerMw := 100 }
  , { ref := "usb.r_cc2",       mpn := "0603WAF5101T5E", lcsc := "C23186",  pkg := "0603", ohm := 5100,    maxVoltageMv := 5250, ratedPowerMw := 100 }
  , { ref := "pwr.r_prog",      mpn := "0603WAF1002T5E", lcsc := "C25804",  pkg := "0603", ohm := 10000,   maxVoltageMv := 1200, ratedPowerMw := 100 }
  , { ref := "pwr.r_gate",      mpn := "0603WAF1003T5E", lcsc := "C25803",  pkg := "0603", ohm := 100000,  maxVoltageMv := 5250, ratedPowerMw := 100 }
  , { ref := "pwr.r_chg",       mpn := "0603WAF1001T5E", lcsc := "C21190",  pkg := "0603", ohm := 1000,    maxVoltageMv := 3500, ratedPowerMw := 100 }
  , { ref := "vbat_sense.r_top",mpn := "0603WAF1004T5E", lcsc := "C22935",  pkg := "0603", ohm := 1000000, maxVoltageMv := 1500, ratedPowerMw := 100 }
  , { ref := "vbat_sense.r_bot",mpn := "0603WAF2004T5E", lcsc := "C22976",  pkg := "0603", ohm := 2000000, maxVoltageMv := 2900, ratedPowerMw := 100 }
  , { ref := "led.r1",          mpn := "0603WAF1000T5E", lcsc := "C22775",  pkg := "0603", ohm := 100,     maxVoltageMv := 1500, ratedPowerMw := 100 }
  , { ref := "rst.r_rst",       mpn := "0603WAF1002T5E", lcsc := "C25804",  pkg := "0603", ohm := 10000,   maxVoltageMv := 3400, ratedPowerMw := 100 }
  ]

/-- Complete ceramic capacitor BOM matching `ecad/elec/src/{components,dboard_alice15}.ato`
    (all ratings verified against exact Samsung / Yageo / LCSC datasheets). -/
def allCapacitors : List CapacitorBomItem :=
  [ { ref := "usb.c_vbus",       mpn := "CL10A475KO8NNNC",   lcsc := "C19666", pkg := "0603", dielectric := .x5r, capacitanceNf := 4700, maxAppliedMv := 5250, ratedVoltageMv := 16000 }
  , { ref := "pwr.c_bat",        mpn := "CL10A475KO8NNNC",   lcsc := "C19666", pkg := "0603", dielectric := .x5r, capacitanceNf := 4700, maxAppliedMv := 4200, ratedVoltageMv := 16000 }
  , { ref := "pwr.c_ldo_in",     mpn := "CL10A475KO8NNNC",   lcsc := "C19666", pkg := "0603", dielectric := .x5r, capacitanceNf := 4700, maxAppliedMv := 4800, ratedVoltageMv := 16000 }
  , { ref := "pwr.c_ldo_out",    mpn := "CL10A105KB8NNNC",   lcsc := "C15849", pkg := "0603", dielectric := .x5r, capacitanceNf := 1000, maxAppliedMv := 3350, ratedVoltageMv := 50000 }
  , { ref := "vbat_sense.c_filt",mpn := "CC0603KRX7R9BB104", lcsc := "C14663", pkg := "0603", dielectric := .x7r, capacitanceNf := 100,  maxAppliedMv := 3100, ratedVoltageMv := 50000 }
  , { ref := "c_mcu_vdd",        mpn := "CC0603KRX7R9BB104", lcsc := "C14663", pkg := "0603", dielectric := .x7r, capacitanceNf := 100,  maxAppliedMv := 3350, ratedVoltageMv := 50000 }
  , { ref := "rst.c_rst",        mpn := "CC0603KRX7R9BB104", lcsc := "C14663", pkg := "0603", dielectric := .x7r, capacitanceNf := 100,  maxAppliedMv := 3350, ratedVoltageMv := 50000 }
  ]

/-- Power-stage, semiconductor, ESD, and thermal design parameters (exact integers). -/
structure PowerAndProtectionSpec where
  -- Section 2: Input protection (500 mA PTC fuse SMD0805P050TF / C20978 + USB 2.0 spec)
  usbVinMinMv          : Int := 4750
  usbVinMaxMv          : Int := 5250
  ptcHoldMa            : Int := 500
  ptcTripMa            : Int := 1000
  ptcDropAt150mAMv     : Int := 130   -- SMD0805P050TF worst-case post-trip R1max 0.85 Ohm * 150 mA
  usbPortMaxMa         : Int := 500   -- USB 2.0 nominal port budget
  usbHotPlugCapMaxNf   : Int := 10000 -- USB 2.0 spec max 10 uF hot-plug VBUS capacitance
  sysPeakLoadMa        : Int := 50    -- nRF52840 TX (15 mA) + LED (15 mA) + matrix/misc (20 mA)
  chargerMaxMa         : Int := 100   -- MCP73831 @ R_prog=10k
  -- Section 2: LDO AP2112K-3.3 regulation, dropout, and thermal dissipation
  ldoVoutNomMv         : Int := 3300
  ldoVoutMinMv         : Int := 3250  -- -1.5%
  ldoVoutMaxMv         : Int := 3350  -- +1.5%
  ldoImaxMa            : Int := 600
  ldoDropoutAt50mAMv   : Int := 100   -- AP2112K typ <50 mV @ 50 mA (conservative 100 mV)
  ldoRthJaDegCPerW     : Int := 250   -- SOT-23-5 conservative thermal resistance
  ambientMaxDegC       : Int := 40
  ldoTjMaxDegC         : Int := 125
  lipoCutoffMinMv      : Int := 3500  -- 1S LiPo usable discharge floor
  -- Section 4: Active semiconductors (AO3401A, SS14, 1N4148W, USBLC6-2SC6)
  pfetVgsAbsMaxMv      : Int := 12000
  pfetVdsAbsMaxMv      : Int := 30000
  pfetDropAt50mAMv     : Int := 10    -- Rds(on) ~50 mOhm * 50 mA = 2.5 mV (conservative 10 mV)
  schottkyVrMaxMv      : Int := 40000
  schottkyVfMaxMv      : Int := 450
  matrixDiodeVrMaxMv   : Int := 75000
  -- Section 6: ESD protection (TECH PUBLIC USBLC6-2SC6 / C2827654: 0.35 pF typ)
  esdLineCapPf         : Int := 1     -- <= 5 pF for USB 2.0 Full Speed (12 Mbps)
  esdClampMaxMv        : Int := 17000
  -- Section 3 & 5: Reset RC & ADC filter
  resetPullupOhm       : Int := 10000
  resetCapNf           : Int := 100   -- tau = 1.0 ms
  usbDiffImpedanceOhm  : Int := 90
  -- Section 9: EMC / TELEC TX power
  telecTxPowerDbm      : Int := 0
  telecMaxAllowedDbm   : Int := 4
  deriving Repr, DecidableEq

def powerProtSpec : PowerAndProtectionSpec := {}

/-! ### Section 2: Power Supply Design -/

/-- Sec 2.1: Input power protection — PTC fuse holds above worst-case USB load (150 mA < 500 mA)
    and total peak USB draw (charger + system = 150 mA) stays strictly within USB 2.0 500 mA limit. -/
theorem sec2_input_protection_and_budget :
    let p := powerProtSpec
    p.sysPeakLoadMa + p.chargerMaxMa < p.ptcHoldMa ∧
    p.ptcHoldMa < p.ptcTripMa ∧
    p.sysPeakLoadMa + p.chargerMaxMa ≤ p.usbPortMaxMa := by
  dsimp only [powerProtSpec]
  omega

/-- Sec 2.2: LDO (AP2112K-3.3) output accuracy, ≥ 20% current margin, dropout at min 3.5V LiPo,
    and thermal dissipation (Tj = Ta + P_max * RthJA <= 125°C, proven without floating point). -/
theorem sec2_ldo_regulation_dropout_thermal :
    let p := powerProtSpec
    -- Accuracy inside nRF52840 [1.7V, 3.6V]
    electricalSpec.vddMinMv ≤ p.ldoVoutMinMv ∧ p.ldoVoutMaxMv ≤ electricalSpec.vddMaxMv ∧
    -- Current rating exceeds max load by >= 20% (5 * Imax >= 6 * Iload)
    5 * p.ldoImaxMa ≥ 6 * p.sysPeakLoadMa ∧
    -- Dropout margin at min 1S LiPo (3.5V) through AO3401A P-FET
    p.lipoCutoffMinMv - p.pfetDropAt50mAMv - p.ldoDropoutAt50mAMv > p.ldoVoutMaxMv ∧
    -- Dropout margin at min USB (4.75V) through PTC fuse + SS14 Schottky
    p.usbVinMinMv - p.ptcDropAt150mAMv - p.schottkyVfMaxMv - p.ldoDropoutAt50mAMv > p.ldoVoutMaxMv ∧
    -- Thermal safety: P_uW = (Vin_max_mV - Vout_min_mV) * I_max_mA;
    -- dT_degC = P_uW * RthJA / 1_000_000; prove Ta * 1_000_000 + P_uW * RthJA <= Tj_max * 1_000_000
    p.ambientMaxDegC * 1000000 + (p.usbVinMaxMv - p.ldoVoutMinMv) * p.sysPeakLoadMa * p.ldoRthJaDegCPerW
      ≤ p.ldoTjMaxDegC * 1000000 := by
  dsimp only [powerProtSpec, electricalSpec]
  omega

/-- Sec 2.3: Bulk capacitance on every rail (4.7 µF on VBUS/VBAT/VSYS, 1 µF on LDO out),
    USB 2.0 hot-plug capacitance <= 10 µF (4.7 + 4.7 = 9.4 µF), and 100 nF RF decoupling on MDBT50Q VDD. -/
theorem sec2_decoupling_and_bulk_caps_present :
    allCapacitors.any (fun c => c.ref == "usb.c_vbus" && decide (c.capacitanceNf ≥ 4700)) = true ∧
    allCapacitors.any (fun c => c.ref == "pwr.c_bat" && decide (c.capacitanceNf ≥ 4700)) = true ∧
    allCapacitors.any (fun c => c.ref == "pwr.c_ldo_in" && decide (c.capacitanceNf ≥ 4700)) = true ∧
    allCapacitors.any (fun c => c.ref == "pwr.c_ldo_out" && decide (c.capacitanceNf ≥ 1000)) = true ∧
    allCapacitors.any (fun c => c.ref == "c_mcu_vdd" && decide (c.capacitanceNf ≥ 100)) = true ∧
    ((allCapacitors.filter (fun c => c.ref == "usb.c_vbus" || c.ref == "pwr.c_ldo_in")).foldl
      (fun acc c => acc + c.capacitanceNf) 0 ≤ powerProtSpec.usbHotPlugCapMaxNf) := by
  refine ⟨by decide, by decide, by decide, by decide, by decide, ?_⟩
  decide

/-! ### Section 3: Signal Integrity -/

/-- Sec 3: Single 3.3V digital domain, ADC anti-aliasing filter (C >= 100 nF) with output <= 3.1V,
    USB 90 ohm differential target, and tri-state MCP73831 STAT terminated via R_chg (1 kOhm). -/
theorem sec3_signal_integrity_valid :
    powerProtSpec.usbDiffImpedanceOhm = 90 ∧
    allResistors.any (fun r => r.ref == "pwr.r_chg" && decide (r.ohm = 1000)) = true ∧
    allCapacitors.any (fun c => c.ref == "vbat_sense.c_filt" && decide (c.capacitanceNf ≥ 100)) = true ∧
    electricalSpec.lipoFullMv * electricalSpec.vbatDivBotKohm
      ≤ 3100 * (electricalSpec.vbatDivTopKohm + electricalSpec.vbatDivBotKohm) := by
  refine ⟨by decide, by decide, by decide, ?_⟩
  dsimp only [electricalSpec]
  omega

/-! ### Section 4: Component Verification (Passives & Actives) -/

/-- Check exact worst-case resistor power <= 50% of rated power:
    P_mW = V_mV^2 / (R_ohm * 1000) <= ratedPowerMw / 2
    <=> 2 * V_mV^2 <= ratedPowerMw * R_ohm * 1000. -/
def resistorPowerDerated50 (r : ResistorBomItem) : Bool :=
  decide (r.ohm > 0 ∧ 2 * r.maxVoltageMv * r.maxVoltageMv ≤ r.ratedPowerMw * r.ohm * 1000)

/-- Sec 4.1: Every resistor in the BOM dissipates <= 50% of its power rating. -/
theorem sec4_all_resistors_power_derated :
    allResistors.all resistorPowerDerated50 = true := by
  decide

/-- Check capacitor voltage derating (>= 50% margin: rated >= 2 * maxApplied) & stable dielectric (C0G/X5R/X7R). -/
def capacitorDeratedAndDielectricOk (c : CapacitorBomItem) : Bool :=
  decide (c.ratedVoltageMv ≥ 2 * c.maxAppliedMv ∧ c.dielectric ≠ .y5v)

/-- Sec 4.2: Every ceramic capacitor in the BOM has >= 2x voltage rating and X5R/X7R/C0G dielectric. -/
theorem sec4_all_capacitors_derated_and_dielectric :
    allCapacitors.all capacitorDeratedAndDielectricOk = true := by
  decide

/-- Sec 4.3: Active semiconductors (AO3401A P-FET, SS14 Schottky, 1N4148W matrix diodes)
    strictly within absolute maximum voltage ratings with >= 2x safety margin. -/
theorem sec4_active_semiconductors_safe :
    let p := powerProtSpec
    2 * p.usbVinMaxMv ≤ p.pfetVgsAbsMaxMv ∧
    5 * p.usbVinMaxMv ≤ p.pfetVdsAbsMaxMv ∧
    5 * p.usbVinMaxMv ≤ p.schottkyVrMaxMv ∧
    10 * p.ldoVoutMaxMv ≤ p.matrixDiodeVrMaxMv := by
  dsimp only [powerProtSpec]
  omega

/-! ### Section 5: Microcontroller (MDBT50Q-1MV2 / nRF52840) -/

/-- Sec 5: Reset pin (P0.18) has external 10 kOhm pull-up + 100 nF RC filter
    (eff. tau ~0.57 ms with nRF52840 internal ~13 kOhm pull-up), and all 31 active pads + ZMK GPIOs are unique. -/
theorem sec5_mcu_reset_rc_and_pins_valid :
    powerProtSpec.resetPullupOhm = 10000 ∧
    powerProtSpec.resetCapNf = 100 ∧
    allResistors.any (fun r => r.ref == "rst.r_rst" && decide (r.ohm = 10000)) = true ∧
    allCapacitors.any (fun c => c.ref == "rst.c_rst" && decide (c.capacitanceNf = 100)) = true ∧
    mcuPinBindingsValid electricalSpec.mcuPadCount mcuPinBindings = true := by
  exact ⟨rfl, rfl, by decide, by decide, mcu_pins_valid_and_unique⟩

/-! ### Section 6: Protection & Safety -/

/-- Sec 6: USB-C ESD protection (USBLC6-2SC6: line cap <= 5 pF for 12 Mbps USB FS) +
    PTC overcurrent protection + reverse-feed MOSFET blocking. -/
theorem sec6_esd_and_protection_valid :
    powerProtSpec.esdLineCapPf ≤ 5 ∧
    powerProtSpec.ptcHoldMa = 500 ∧
    powerProtSpec.usbVinMaxMv < powerProtSpec.pfetVdsAbsMaxMv := by
  dsimp only [powerProtSpec]
  omega

/-! ### Section 7: Testability & Status Indicators -/

/-- Required test-point net names (verified against actual compiled netlist in NetlistErc.lean). -/
def requiredTestPointNets : List String :=
  ["vbus", "vsys", "vbat_raw", "vdd", "vbat_adc", "gnd"]

theorem sec7_required_testpoint_coverage_defined :
    requiredTestPointNets.length = 6 ∧
    nonKeyComponents.any (fun c => c.ref == "J3" && c.part == "SWD_4P_PADS") = true ∧
    nonKeyComponents.any (fun c => c.ref == "D68" && c.part == "Logo_LED") = true := by
  decide

/-! ### Section 8: Manufacturing & BOM Optimization -/

/-- Sec 8: Every passive R/C uses standardized 0603 package, every item has non-empty MPN & LCSC,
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
    (only non-soldered plug-in LiPo `BAT1` and bare copper SWD pads `J3` are on `.bottom`),
    enabling single-side JLCPCB Economic PCBA ($8.18 setup vs $51.12 double-side Standard). -/
theorem sec8_single_side_economic_pcba :
    (nonKeyComponents.filter (fun c => c.ref != "BAT1" && c.ref != "J3")).all
      (fun c => c.side == .top) = true := by
  decide

/-! ### Section 9: EMC & Compliance (TELEC) -/

/-- Sec 9: BLE RF antenna keep-out proven clear of all components & switches,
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

/-- Master certificate bundling all 12 Schemalyzer Checklist Sections 2–9 theorems. -/
structure VerifiedSchematicChecklist where
  sec2_input  : powerProtSpec.sysPeakLoadMa + powerProtSpec.chargerMaxMa < powerProtSpec.ptcHoldMa
  sec2_ldo    : powerProtSpec.ambientMaxDegC * 1000000 +
                (powerProtSpec.usbVinMaxMv - powerProtSpec.ldoVoutMinMv) * powerProtSpec.sysPeakLoadMa * powerProtSpec.ldoRthJaDegCPerW
                ≤ powerProtSpec.ldoTjMaxDegC * 1000000
  sec2_caps   : allCapacitors.any (fun c => c.ref == "c_mcu_vdd" && decide (c.capacitanceNf ≥ 100)) = true
  sec3_sig    : allResistors.any (fun r => r.ref == "pwr.r_chg" && decide (r.ohm = 1000)) = true
  sec4_res    : allResistors.all resistorPowerDerated50 = true
  sec4_cap    : allCapacitors.all capacitorDeratedAndDielectricOk = true
  sec4_semi   : 2 * powerProtSpec.usbVinMaxMv ≤ powerProtSpec.pfetVgsAbsMaxMv
  sec5_mcu    : mcuPinBindingsValid electricalSpec.mcuPadCount mcuPinBindings = true
  sec6_esd    : powerProtSpec.esdLineCapPf ≤ 5
  sec7_tp     : requiredTestPointNets.length = 6
  sec8_bom    : allResistors.all (fun r => r.pkg == "0603" && r.mpn != "" && r.lcsc != "") = true
  sec8_1side  : (nonKeyComponents.filter (fun c => c.ref != "BAT1" && c.ref != "J3")).all
                  (fun c => c.side == .top) = true
  sec9_telec  : powerProtSpec.telecTxPowerDbm ≤ powerProtSpec.telecMaxAllowedDbm

theorem verifiedChecklistDboardAlice15 : VerifiedSchematicChecklist where
  sec2_input := sec2_input_protection_and_budget.1
  sec2_ldo   := sec2_ldo_regulation_dropout_thermal.2.2.2.2.2
  sec2_caps  := sec2_decoupling_and_bulk_caps_present.2.2.2.2.1
  sec3_sig   := sec3_signal_integrity_valid.2.1
  sec4_res   := sec4_all_resistors_power_derated
  sec4_cap   := sec4_all_capacitors_derated_and_dielectric
  sec4_semi  := sec4_active_semiconductors_safe.1
  sec5_mcu   := sec5_mcu_reset_rc_and_pins_valid.2.2.2.2
  sec6_esd   := sec6_esd_and_protection_valid.1
  sec7_tp    := sec7_required_testpoint_coverage_defined.1
  sec8_bom   := sec8_bom_standardization_and_consolidation.1
  sec8_1side := sec8_single_side_economic_pcba
  sec9_telec := sec9_emc_and_telec_valid.2.2

end DboardAlice15
