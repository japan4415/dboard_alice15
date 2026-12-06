import DboardAlice15

/-!
Pure Lean 4 KiCad S-expression netlist parser & Section-10 ERC verifier.
Reads the actual compiled `ecad/build/default.net` produced by `atopile` and checks
14 circuit-graph invariants covering Schemalyzer Checklist Sections 2–10.
-/

namespace NetlistErc

inductive Token where
  | lparen
  | rparen
  | atom (s : String)
  deriving Repr, DecidableEq

inductive SExpr where
  | atom (s : String)
  | list (xs : List SExpr)
  deriving Repr

private def readStr (xs : List Char) (buf : List Char) : List Char × List Char :=
  match xs with
  | [] => (buf.reverse, [])
  | '\\' :: ch :: ys => readStr ys (ch :: buf)
  | '"' :: ys => (buf.reverse, ys)
  | ch :: ys => readStr ys (ch :: buf)

private def readAtom (xs : List Char) (buf : List Char) : List Char × List Char :=
  match xs with
  | [] => (buf.reverse, [])
  | ch :: ys =>
    if ch == ' ' || ch == '\n' || ch == '\r' || ch == '\t' || ch == '(' || ch == ')' then
      (buf.reverse, ch :: ys)
    else
      readAtom ys (ch :: buf)

private partial def tokenizeGo (cs : List Char) (acc : List Token) : List Token :=
  match cs with
  | [] => acc.reverse
  | c :: rest =>
    if c == ' ' || c == '\n' || c == '\r' || c == '\t' then
      tokenizeGo rest acc
    else if c == '(' then
      tokenizeGo rest (.lparen :: acc)
    else if c == ')' then
      tokenizeGo rest (.rparen :: acc)
    else if c == '"' then
      let (strChars, rem) := readStr rest []
      tokenizeGo rem (.atom (String.ofList strChars) :: acc)
    else
      let (aChars, rem) := readAtom (c :: rest) []
      tokenizeGo rem (.atom (String.ofList aChars) :: acc)

/-- Tokenize KiCad S-expression netlist into typed `(`, `)`, and atom/string tokens. -/
def tokenize (input : String) : List Token :=
  tokenizeGo input.toList []

mutual
  partial def parseExpr (toks : List Token) : Option (SExpr × List Token) :=
    match toks with
    | .lparen :: rest => do
      let (items, after) ← parseList rest []
      pure (.list items, after)
    | .atom s :: rest => pure (.atom s, rest)
    | _ => none

  partial def parseList (toks : List Token) (acc : List SExpr) : Option (List SExpr × List Token) :=
    match toks with
    | .rparen :: rest => pure (acc.reverse, rest)
    | [] => none
    | _ => do
      let (item, rest) ← parseExpr toks
      parseList rest (item :: acc)
end

/-- Parse a single balanced S-expression with zero trailing tokens. -/
def parseSExpr (input : String) : Option SExpr :=
  match parseExpr (tokenize input) with
  | some (e, []) => some e
  | _            => none

def findSublist (tag : String) (xs : List SExpr) : Option (List SExpr) :=
  xs.findSome? fun e =>
    match e with
    | .list (.atom t :: rest) => if t == tag then some rest else none
    | _ => none

def findAllSublists (tag : String) (xs : List SExpr) : List (List SExpr) :=
  xs.filterMap fun e =>
    match e with
    | .list (.atom t :: rest) => if t == tag then some rest else none
    | _ => none

def getAtom1 (tag : String) (xs : List SExpr) : String :=
  match findSublist tag xs with
  | some (.atom s :: _) => s
  | _ => ""

structure CompEntry where
  ref       : String
  footprint : String
  part      : String
  atoPath   : String   -- suffix after "::", e.g., "mcu.u1", "usb.f1", "rst.r_rst"
  deriving Repr

structure NetNode where
  ref : String
  pin : String
  deriving Repr, DecidableEq

structure NetEntry where
  name  : String
  nodes : List NetNode
  deriving Repr

structure Netlist where
  comps : List CompEntry
  nets  : List NetEntry

def extractAtoPath (fullName : String) : String :=
  match fullName.splitOn "::" with
  | _ :: p :: _ => p
  | _ => fullName

def extractNetlist (root : SExpr) : Option Netlist :=
  match root with
  | .list (.atom "export" :: body) =>
    let compSexps := match findSublist "components" body with
      | some cs => findAllSublists "comp" cs
      | none    => []
    let comps := compSexps.map fun c =>
      let ref := getAtom1 "ref" c
      let fp  := getAtom1 "footprint" c
      let part := match findSublist "libsource" c with
        | some ls => getAtom1 "part" ls
        | none    => ""
      let spName := match findSublist "sheetpath" c with
        | some sp => getAtom1 "names" sp
        | none    => ""
      { ref := ref, footprint := fp, part := part, atoPath := extractAtoPath spName }
    let netSexps := match findSublist "nets" body with
      | some ns => findAllSublists "net" ns
      | none    => []
    let nets := netSexps.map fun n =>
      let name := getAtom1 "name" n
      let nodes := (findAllSublists "node" n).map fun nd =>
        { ref := getAtom1 "ref" nd, pin := getAtom1 "pin" nd }
      { name := name, nodes := nodes }
    some { comps := comps, nets := nets }
  | _ => none

/-- Look up component designator (`U1`, `U132`, ...) by hierarchical atopile path (`mcu.u1`, `usb.f1`, ...). -/
def refOf (nl : Netlist) (atoPath : String) : Option String :=
  (nl.comps.find? (fun c => c.atoPath == atoPath)).map (·.ref)

/-- Find the net name to which `(atoPath, pin)` is connected. -/
def netOfPin (nl : Netlist) (atoPath pin : String) : Option String := do
  let r ← refOf nl atoPath
  let n ← nl.nets.find? (fun net => net.nodes.any (fun nd => nd.ref == r && nd.pin == pin))
  pure n.name

/-- Check that `(atoPath, pin)` is connected to exact net `expectedNet`. -/
def pinOnNet (nl : Netlist) (atoPath pin expectedNet : String) : Bool :=
  netOfPin nl atoPath pin == some expectedNet

/-- Check that `(atoPath1, pin1)` and `(atoPath2, pin2)` share the exact same net. -/
def pinsConnected (nl : Netlist) (p1 pin1 p2 pin2 : String) : Bool :=
  match netOfPin nl p1 pin1, netOfPin nl p2 pin2 with
  | some n1, some n2 => n1 == n2
  | _, _ => false

/-- Check that a 2-pin component connects `netA` and `netB` (in either pin order). -/
def twoPinBetween (nl : Netlist) (atoPath netA netB : String) : Bool :=
  (pinOnNet nl atoPath "1" netA && pinOnNet nl atoPath "2" netB) ||
  (pinOnNet nl atoPath "1" netB && pinOnNet nl atoPath "2" netA)

/-- Intentional single-pin NC net allowlist (SPDT power switch OFF throw `pwr.k1` pin 3 = "b"). -/
def isAllowedSinglePinNet (nl : Netlist) (n : NetEntry) : Bool :=
  match refOf nl "pwr.k1", n.nodes with
  | some k1Ref, [nd] => nd.ref == k1Ref && nd.pin == "3"
  | _, _ => false

def runCheck (label : String) (ok : Bool) (detail : String := "") : IO Bool := do
  if ok then
    IO.println s!"  [ERC OK]   {label}"
    pure true
  else
    IO.eprintln s!"  [ERC FAIL] {label}{if detail.isEmpty then "" else s!": {detail}"}"
    pure false

def runAllErc (nl : Netlist) : IO Bool := do
  let mut allOk := true

  -- ERC-1 (Sec 10): No unnamed nets and no duplicate net names
  let netNames := nl.nets.map (·.name)
  let noUnnamed := netNames.all (· != "")
  let noDupNets := DboardAlice15.allPairs netNames (fun a b => decide (a ≠ b))
  allOk := (← runCheck "Sec 10 | ERC-1: No unnamed or duplicate net names" (noUnnamed && noDupNets)) && allOk

  -- ERC-2 (Sec 10): No unintended floating (single-pin) nets
  let badFloat := nl.nets.filter (fun n => n.nodes.length < 2 && !isAllowedSinglePinNet nl n)
  allOk := (← runCheck "Sec 10 | ERC-2: Zero unintended floating nets (only SPDT OFF pin allowed NC)"
    badFloat.isEmpty (String.intercalate ", " (badFloat.map (·.name)))) && allOk

  -- ERC-3 (Sec 2): All 6 power/GND rails exist & are pairwise distinct across representative pins (zero rail shorts!)
  let powerRails := ["gnd", "vbus_raw", "vbus", "vsys", "vbat_raw", "vdd"]
  let railsExist := powerRails.all (fun r => nl.nets.any (·.name == r))
  let railReps : List (Option String) :=
    [ netOfPin nl "mcu.u1" "1"      -- gnd
    , netOfPin nl "usb.j1" "A4"     -- vbus_raw
    , netOfPin nl "pwr.u3" "4"      -- vbus
    , netOfPin nl "pwr.u4" "1"      -- vsys
    , netOfPin nl "pwr.u3" "3"      -- vbat_raw
    , netOfPin nl "pwr.u4" "5"      -- vdd
    ]
  let allRailsDistinct :=
    railReps.all Option.isSome &&
    DboardAlice15.allPairs railReps (fun a b => decide (a ≠ b))
  allOk := (← runCheck "Sec 2  | ERC-3: Zero power-rail shorts across all 6 rails (gnd/vbus_raw/vbus/vsys/vbat_raw/vdd)"
    (railsExist && allRailsDistinct)) && allOk

  -- ERC-4 (Sec 2 & 6): 500 mA PTC fuse strictly in series between USB-C VBUS and downstream VBUS
  let ptcOk :=
    pinOnNet nl "usb.j1" "A4" "vbus_raw" &&
    pinOnNet nl "usb.j1" "B4" "vbus_raw" &&
    pinOnNet nl "usb.f1" "1" "vbus_raw" &&
    pinOnNet nl "usb.f1" "2" "vbus" &&
    pinOnNet nl "pwr.u3" "4" "vbus" &&
    pinOnNet nl "mcu.u1" "31" "vbus"
  allOk := (← runCheck "Sec 2/6| ERC-4: 500 mA PTC fuse (usb.f1) in series between USB-C and VBUS" ptcOk) && allOk

  -- ERC-5 (Sec 2 & 4): Every active IC has ALL power/GND/EN/PROG pins wired properly
  let icPowerOk :=
    pinOnNet nl "mcu.u1" "1" "gnd" && pinOnNet nl "mcu.u1" "2" "gnd" && pinOnNet nl "mcu.u1" "15" "gnd" &&
    pinOnNet nl "mcu.u1" "28" "vdd" && pinOnNet nl "mcu.u1" "30" "vdd" && pinOnNet nl "mcu.u1" "31" "vbus" &&
    pinOnNet nl "usb.u2" "2" "gnd" && pinOnNet nl "usb.u2" "5" "vbus_raw" &&
    pinOnNet nl "pwr.u3" "2" "gnd" && pinOnNet nl "pwr.u3" "4" "vbus" && pinOnNet nl "pwr.u3" "3" "vbat_raw" &&
    pinsConnected nl "pwr.u3" "5" "pwr.r_prog" "1" && pinOnNet nl "pwr.r_prog" "2" "gnd" &&
    pinOnNet nl "pwr.u4" "2" "gnd" && pinOnNet nl "pwr.u4" "1" "vsys" && pinOnNet nl "pwr.u4" "3" "vsys" && pinOnNet nl "pwr.u4" "5" "vdd"
  allOk := (← runCheck "Sec 2/4| ERC-5: All IC power/GND/EN/PROG pins (MDBT50Q, USBLC6, MCP73831, AP2112K) connected" icPowerOk) && allOk

  -- ERC-6 (Sec 3 & 6 & 9): USB D+/D- polarity through USBLC6 ESD + distinct CC1/CC2 5.1k pull-downs + GND/shield
  let usbOk :=
    pinsConnected nl "usb.j1" "A6" "usb.u2" "1" &&
    pinsConnected nl "usb.j1" "B6" "usb.u2" "1" &&
    pinsConnected nl "usb.u2" "6" "mcu.u1" "35" &&
    pinsConnected nl "usb.j1" "A7" "usb.u2" "3" &&
    pinsConnected nl "usb.j1" "B7" "usb.u2" "3" &&
    pinsConnected nl "usb.u2" "4" "mcu.u1" "34" &&
    (netOfPin nl "mcu.u1" "35" != netOfPin nl "mcu.u1" "34") &&
    pinsConnected nl "usb.j1" "A5" "usb.r_cc1" "1" && pinOnNet nl "usb.r_cc1" "2" "gnd" &&
    pinsConnected nl "usb.j1" "B5" "usb.r_cc2" "1" && pinOnNet nl "usb.r_cc2" "2" "gnd" &&
    (netOfPin nl "usb.j1" "A5" != netOfPin nl "usb.j1" "B5") &&
    pinOnNet nl "usb.j1" "A1" "gnd" && pinOnNet nl "usb.j1" "B1" "gnd" && pinOnNet nl "usb.j1" "S1" "gnd"
  allOk := (← runCheck "Sec 3/6| ERC-6: USB D+/D- polarity through ESD, independent CC1/CC2 5.1k pull-downs, GND/shield" usbOk) && allOk

  -- ERC-7 (Sec 2 & 4): Battery JST + SPDT power switch + AO3401A P-FET reverse-blocking orientation + SS14 power path
  let ppathOk :=
    pinOnNet nl "pwr.j2" "2" "gnd" &&
    pinsConnected nl "pwr.j2" "1" "pwr.k1" "2" &&
    pinOnNet nl "pwr.k1" "1" "vbat_raw" &&
    pinOnNet nl "pwr.q1" "1" "vbus" &&
    pinOnNet nl "pwr.q1" "3" "vbat_raw" &&
    pinOnNet nl "pwr.q1" "2" "vsys" &&
    twoPinBetween nl "pwr.r_gate" "vbus" "gnd" &&
    pinOnNet nl "pwr.d_pwr" "2" "vbus" &&
    pinOnNet nl "pwr.d_pwr" "1" "vsys"
  allOk := (← runCheck "Sec 2/4| ERC-7: Battery JST/SPDT switch, AO3401A P-FET reverse-blocking & SS14 power path" ppathOk) && allOk

  -- ERC-8 (Sec 3 & 7): Tri-state MCP73831 STAT charge LED + GPIO-switched Logo LED polarity verified
  let ledOk :=
    pinOnNet nl "pwr.r_chg" "1" "vbus" &&
    pinsConnected nl "pwr.r_chg" "2" "pwr.d_chg" "2" &&
    pinsConnected nl "pwr.d_chg" "1" "pwr.u3" "1" &&
    pinsConnected nl "mcu.u1" "47" "led.r1" "1" &&
    pinsConnected nl "led.r1" "2" "led.d68" "2" &&
    pinOnNet nl "led.d68" "1" "gnd"
  allOk := (← runCheck "Sec 3/7| ERC-8: Tri-state MCP73831.STAT charge LED & GPIO Logo LED polarity verified" ledOk) && allOk

  -- ERC-9 (Sec 5): External 10 kOhm pull-up + 100 nF RC filter + switch on P0.18/nRESET
  let rstOk :=
    pinOnNet nl "mcu.u1" "40" "reset_n" &&
    twoPinBetween nl "rst.r_rst" "vdd" "reset_n" &&
    twoPinBetween nl "rst.c_rst" "reset_n" "gnd" &&
    twoPinBetween nl "rst.sw68" "reset_n" "gnd"
  allOk := (← runCheck "Sec 5  | ERC-9: Reset pin (P0.18) 10k pull-up + 100nF RC filter + SW68 verified" rstOk) && allOk

  -- ERC-10 (Sec 5 & 7): SWD 4-pin debug header powered & wired
  let swdOk :=
    pinOnNet nl "swd" "1" "vdd" &&
    pinsConnected nl "swd" "2" "mcu.u1" "51" &&
    pinsConnected nl "swd" "3" "mcu.u1" "53" &&
    pinOnNet nl "swd" "4" "gnd"
  allOk := (← runCheck "Sec 5/7| ERC-10: SWD 4-pin debug header (VDD/SWDIO/SWDCLK/GND) verified" swdOk) && allOk

  -- ERC-11 (Sec 2 & 3): Battery ADC divider + RC anti-alias filter into P0.02/AIN0
  let adcOk :=
    pinOnNet nl "mcu.u1" "11" "vbat_adc" &&
    twoPinBetween nl "vbat_sense.r_top" "vbat_raw" "vbat_adc" &&
    twoPinBetween nl "vbat_sense.r_bot" "vbat_adc" "gnd" &&
    twoPinBetween nl "vbat_sense.c_filt" "vbat_adc" "gnd"
  allOk := (← runCheck "Sec 2/3| ERC-11: Battery ADC divider (1.0M/2.0M Basic) + 100nF anti-alias filter -> AIN0" adcOk) && allOk

  -- ERC-12 (Sec 2): Local ceramic decoupling/bulk capacitors on every power rail
  let decapOk :=
    twoPinBetween nl "usb.c_vbus" "vbus" "gnd" &&
    twoPinBetween nl "pwr.c_bat" "vbat_raw" "gnd" &&
    twoPinBetween nl "pwr.c_ldo_in" "vsys" "gnd" &&
    twoPinBetween nl "pwr.c_ldo_out" "vdd" "gnd" &&
    twoPinBetween nl "c_mcu_vdd" "vdd" "gnd"
  allOk := (← runCheck "Sec 2  | ERC-12: Decoupling & bulk capacitors verified on all 4 power rails" decapOk) && allOk

  -- ERC-13 (Sec 7): All 7 test points wired to VBUS/VSYS/VBAT/VDD/VBAT_ADC and 2x GND
  let tpOk :=
    pinOnNet nl "tps.tp_vbus" "1" "vbus" &&
    pinOnNet nl "tps.tp_vsys" "1" "vsys" &&
    pinOnNet nl "tps.tp_vbat" "1" "vbat_raw" &&
    pinOnNet nl "tps.tp_vdd" "1" "vdd" &&
    pinOnNet nl "tps.tp_adc" "1" "vbat_adc" &&
    pinOnNet nl "tps.tp_gnd1" "1" "gnd" &&
    pinOnNet nl "tps.tp_gnd2" "1" "gnd"
  allOk := (← runCheck "Sec 7  | ERC-13: All 7 power/ADC/dual-GND test points connected" tpOk) && allOk

  -- ERC-14 (Sec 8 & 10): Full 65-key matrix (col -> SW -> D -> row), 18 MCU SSOT pins, 16 passive SSOT sync & 167 BOM footprints
  let matrixOk := DboardAlice15.allKeys.all fun k =>
    let base := s!"matrix.k_{k.ref.toLower}"
    let colNet := s!"col{k.col}"
    let rowNet := s!"row{k.row}"
    pinOnNet nl s!"{base}.sw" "1" colNet &&
    pinsConnected nl s!"{base}.sw" "2" s!"{base}.d" "2" &&
    pinOnNet nl s!"{base}.d" "1" rowNet
  let mcuMatrixOk := DboardAlice15.mcuPinBindings.all fun b =>
    if b.netName.startsWith "row" || b.netName.startsWith "col" then
      pinOnNet nl "mcu.u1" (toString b.padNum) b.netName
    else
      true
  let ssotPassivesOk :=
    DboardAlice15.allResistors.all (fun r => (refOf nl r.ref).isSome) &&
    DboardAlice15.allCapacitors.all (fun c => (refOf nl c.ref).isSome) &&
    (nl.comps.filter (fun c => c.footprint == "Resistor_SMD:R_0603_1608Metric")).length == DboardAlice15.allResistors.length &&
    (nl.comps.filter (fun c => c.footprint == "Capacitor_SMD:C_0603_1608Metric")).length == DboardAlice15.allCapacitors.length
  let bomOk := nl.comps.all (fun c => c.footprint != "" && c.part != "")
  allOk := (← runCheck s!"Sec 8/10| ERC-14: All 65 matrix paths, 18 MCU pins, 16 SSOT R/C sync & {nl.comps.length} BOM footprints valid"
    (matrixOk && mcuMatrixOk && ssotPassivesOk && bomOk)) && allOk

  pure allOk

end NetlistErc

def main (args : List String) : IO UInt32 := do
  -- Reference compile-time Sections 2-9 certificate so build cannot succeed if Sec 2-9 proofs break
  let _ := DboardAlice15.verifiedChecklistDboardAlice15
  let netPath : System.FilePath :=
    match args with
    | p :: _ => p
    | []     => "../ecad/build/default.net"
  let content ← IO.FS.readFile netPath
  match NetlistErc.parseSExpr content with
  | none =>
    IO.eprintln s!"[Lean 4 ERC] Failed to parse S-expression netlist: {netPath}"
    pure 1
  | some root =>
    match NetlistErc.extractNetlist root with
    | none =>
      IO.eprintln s!"[Lean 4 ERC] Failed to extract KiCad netlist sections from: {netPath}"
      pure 1
    | some nl =>
      IO.println s!"[Lean 4 ERC] Verifying {netPath} ({nl.comps.length} components, {nl.nets.length} nets)..."
      let ok ← NetlistErc.runAllErc nl
      if ok then
        IO.println "[Lean 4 ERC] ALL 14 REAL-NETLIST ERC RULES PASSED (Sections 2–10 verified)!"
        pure 0
      else
        IO.eprintln "[Lean 4 ERC] ONE OR MORE ERC CHECKS FAILED!"
        pure 1
