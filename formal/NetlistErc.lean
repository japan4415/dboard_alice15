import DboardAlice15

/-!
Pure Lean 4 KiCad S-expression netlist parser & Section-10 ERC verifier for ver.5
(`Seeed Studio XIAO nRF52840` + `2x 74HC595D` + `RMK` 8x10 matrix).
Reads the actual compiled `ecad/build/default.net` produced by `atopile` and checks
12 circuit-graph invariants covering Schemalyzer Checklist Sections 2–10.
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
  atoPath   : String   -- suffix after "::", e.g., "mcu.u1", "shifter.u2", "pwr.k1"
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

def refOf (nl : Netlist) (atoPath : String) : Option String :=
  (nl.comps.find? (fun c => c.atoPath == atoPath)).map (·.ref)

def netOfPin (nl : Netlist) (atoPath pin : String) : Option String := do
  let r ← refOf nl atoPath
  let n ← nl.nets.find? (fun net => net.nodes.any (fun nd => nd.ref == r && nd.pin == pin))
  pure n.name

def pinOnNet (nl : Netlist) (atoPath pin expectedNet : String) : Bool :=
  netOfPin nl atoPath pin == some expectedNet

def pinsConnected (nl : Netlist) (p1 pin1 p2 pin2 : String) : Bool :=
  match netOfPin nl p1 pin1, netOfPin nl p2 pin2 with
  | some n1, some n2 => n1 == n2
  | _, _ => false

def twoPinBetween (nl : Netlist) (atoPath netA netB : String) : Bool :=
  (pinOnNet nl atoPath "1" netA && pinOnNet nl atoPath "2" netB) ||
  (pinOnNet nl atoPath "1" netB && pinOnNet nl atoPath "2" netA)

/-- A matching path alone cannot prove that K1 disconnects the battery. Check the
    actual switch and require isolated nets for its common and unused throw. -/
def batteryCutoffOk (nl : Netlist) : Bool :=
  let common : NetNode := { ref := "K1", pin := "2" }
  let positive : NetNode := { ref := "J2", pin := "2" }
  let off : NetNode := { ref := "K1", pin := "3" }
  nl.comps.any (fun c => c.atoPath == "pwr.k1" && c.ref == "K1" &&
    c.part == "PCM12SMTR" && c.footprint == "dboard_v4:SW_SPDT_PCM12_Left") &&
  refOf nl "pwr.j2" == some "J2" &&
  pinOnNet nl "pwr.j2" "1" "gnd" &&
  pinOnNet nl "pwr.k1" "1" "vbat_raw" &&
  nl.nets.any (fun n => n.nodes == [common, positive] || n.nodes == [positive, common]) &&
  nl.nets.any (fun n => n.nodes == [off])

/-- ver.5 uses a second 595 for two columns. Each ver.6 half uses Q0..4 of one. -/
def sparePins (split : Bool) : List String :=
  if split then ["5", "6", "7", "9"] else ["2", "3", "4", "5", "6", "7", "9"]

def lastChip (split : Bool) := if split then "shifter.u2" else "shifter.u3"

/-- Intentional single-pin NC net allowlist:
    1) SPDT power switch OFF throw (`pwr.k1` pin 3)
    2) Unused outputs of the last 74HC595. -/
def isAllowedSinglePinNet (split : Bool) (nl : Netlist) (n : NetEntry) : Bool :=
  match n.nodes with
  | [nd] =>
    let isK1Off := match refOf nl "pwr.k1" with
      | some r => nd.ref == r && nd.pin == "3"
      | none   => false
    let unusedOut := match refOf nl (lastChip split) with
      | some r => nd.ref == r && (sparePins split).contains nd.pin
      | none   => false
    isK1Off || unusedOut
  | _ => false

def runCheck (label : String) (ok : Bool) (detail : String := "") : IO Bool := do
  if ok then
    IO.println s!"  [ERC OK]   {label}"
    pure true
  else
    IO.eprintln s!"  [ERC FAIL] {label}{if detail.isEmpty then "" else s!": {detail}"}"
    pure false

def runAllErc (nl : Netlist) (hand : Option DboardAlice15.Split.Hand) : IO Bool := do
  let split := hand.isSome
  let keys := match hand with
    | some h => DboardAlice15.Split.keys h
    | none => DboardAlice15.allKeys
  let chips := if split then ["shifter.u2"] else ["shifter.u2", "shifter.u3"]
  let mut allOk := true

  -- ERC-1 (Sec 10): No unnamed nets and no duplicate net names
  let netNames := nl.nets.map (·.name)
  let noUnnamed := netNames.all (· != "")
  let noDupNets := DboardAlice15.allPairs netNames (fun a b => decide (a ≠ b))
  allOk := (← runCheck "Sec 10 | ERC-1: No unnamed or duplicate net names" (noUnnamed && noDupNets)) && allOk

  -- ERC-2 (Sec 10): No unintended floating nets (only SPDT OFF throw & unused 74HC595 #2 outputs allowed NC)
  let badFloat := nl.nets.filter (fun n => n.nodes.length < 2 && !isAllowedSinglePinNet split nl n)
  allOk := (← runCheck "Sec 10 | ERC-2: Zero unintended floating nets (only SPDT OFF & unused 74HC595 outputs NC)"
    badFloat.isEmpty (String.intercalate ", " (badFloat.map (·.name)))) && allOk

  -- ERC-3 (Sec 2): All 4 power/GND rails exist & are pairwise distinct (zero rail shorts!)
  let powerRails := ["gnd", "vdd", "vbus", "vbat_raw"]
  let railsExist := powerRails.all (fun r => nl.nets.any (·.name == r))
  let railReps : List (Option String) :=
    [ netOfPin nl "mcu.u1" "13"     -- gnd
    , netOfPin nl "mcu.u1" "12"     -- vdd (3V3)
    , netOfPin nl "mcu.u1" "14"     -- vbus (5V)
    , netOfPin nl "mcu.u1" "15"     -- vbat_raw (BAT+)
    ]
  let allRailsDistinct :=
    railReps.all Option.isSome &&
    DboardAlice15.allPairs railReps (fun a b => decide (a ≠ b))
  allOk := (← runCheck "Sec 2  | ERC-3: Zero power-rail shorts across gnd/vdd/vbus/vbat_raw"
    (railsExist && allRailsDistinct)) && allOk

  -- ERC-4 (Sec 2/5): XIAO nRF52840 power/GND/VBUS/BAT+/BAT- pins connected
  let xiaoPowerOk :=
    pinOnNet nl "mcu.u1" "12" "vdd" &&
    pinOnNet nl "mcu.u1" "13" "gnd" &&
    pinOnNet nl "mcu.u1" "14" "vbus" &&
    pinOnNet nl "mcu.u1" "15" "vbat_raw" &&
    pinOnNet nl "mcu.u1" "16" "gnd"
  allOk := (← runCheck "Sec 2/5| ERC-4: XIAO nRF52840 3V3/GND/5V/BAT+/BAT- pins connected" xiaoPowerOk) && allOk

  -- ERC-5 (Sec 2/6): Battery JST-PH (Seeed/Adafruit/Akizuki polarity: Pin 1=GND, Pin 2=VBAT+) -> SPDT switch -> XIAO BAT+
  allOk := (← runCheck "Sec 2/6| ERC-5: Battery JST-PH (Pin1=GND, Pin2=VBAT+) -> PCM12SMTR cut-off -> XIAO BAT+" (batteryCutoffOk nl)) && allOk

  let hcPowerOk := chips.all fun chip =>
    pinOnNet nl chip "16" "vdd" && pinOnNet nl chip "8" "gnd" &&
    pinOnNet nl chip "10" "vdd" && pinOnNet nl chip "13" "gnd"
  allOk := (← runCheck "Sec 2/5| ERC-6: All 74HC595D VCC/GND/MR(HIGH)/OE(LOW) pins verified" hcPowerOk) && allOk

  let spiOk :=
    pinOnNet nl "mcu.u1" "9" "spi_sck" &&
    pinOnNet nl "mcu.u1" "10" "spi_latch" &&
    pinOnNet nl "mcu.u1" "11" "spi_mosi" &&
    pinOnNet nl "shifter.u2" "14" "spi_mosi" &&
    chips.all (fun chip => pinOnNet nl chip "11" "spi_sck" && pinOnNet nl chip "12" "spi_latch") &&
    (if split then (refOf nl "shifter.u3").isNone else pinsConnected nl "shifter.u2" "9" "shifter.u3" "14")
  allOk := (← runCheck "Sec 3/5| ERC-7: Hardware SPI data, clock and latch" spiOk) && allOk

  let colsOk := (List.range (if split then 5 else 10)).all fun col =>
    let pin := if col % 8 == 0 then 15 else col % 8
    let chip := if col < 8 then "shifter.u2" else "shifter.u3"
    pinOnNet nl chip (toString pin) s!"col{col}"
  allOk := (← runCheck "Sec 5/10| ERC-8: All matrix columns wired in shift order" colsOk) && allOk

  -- ERC-9: Each spare output must appear once, alone on its own net.
  let unusedOk := match refOf nl (lastChip split) with
    | none => false
    | some r => (sparePins split).all fun pin =>
        let output : NetNode := { ref := r, pin }
        match nl.nets.filter (fun n => n.nodes.contains output) with
        | [net] => net.nodes == [output]
        | _ => false
  allOk := (← runCheck "Sec 5/10| ERC-9: Unused shift outputs are isolated" unusedOk) && allOk

  -- ERC-10 (Sec 2): Local 100nF ceramic decoupling on both 74HC595D + 1uF bulk cap on 3V3
  let decapOk :=
    twoPinBetween nl "shifter.c_u2" "vdd" "gnd" &&
    (split || twoPinBetween nl "shifter.c_u3" "vdd" "gnd") &&
    twoPinBetween nl "c_vdd_bulk" "vdd" "gnd"
  allOk := (← runCheck "Sec 2  | ERC-10: 100nF decoupling on each 595 & 1uF bulk cap on 3V3 verified" decapOk) && allOk

  -- ERC-11 (Sec 7): All 5 SMD test points (VBUS, VDD, VBAT, GND x2) connected
  let tpOk :=
    pinOnNet nl "tps.tp_vbus" "1" "vbus" &&
    pinOnNet nl "tps.tp_vdd" "1" "vdd" &&
    pinOnNet nl "tps.tp_vbat" "1" "vbat_raw" &&
    pinOnNet nl "tps.tp_gnd1" "1" "gnd" &&
    pinOnNet nl "tps.tp_gnd2" "1" "gnd"
  allOk := (← runCheck "Sec 7  | ERC-11: All 5 SMD power/dual-GND test points connected" tpOk) && allOk

  -- ERC-12 (Sec 8/10): All 65 switch-diode matrix paths (8x10 col2row), 8 XIAO row SSOT pins, 3 capacitors SSOT sync & BOM
  let matrixOk := keys.all fun k =>
    let base := s!"matrix.k_{k.ref.toLower}"
    let colNet := s!"col{k.col}"
    let rowNet := s!"row{k.row}"
    pinOnNet nl s!"{base}.sw" "1" colNet &&
    pinsConnected nl s!"{base}.sw" "2" s!"{base}.d" "2" &&
    pinOnNet nl s!"{base}.d" "1" rowNet
  let mcuRowOk := DboardAlice15.mcuPinBindings.all fun b =>
    if b.netName.startsWith "row" then
      pinOnNet nl "mcu.u1" (toString b.padNum) b.netName
    else
      true
  let capFp := "dboard_v4:C_0603_1608Metric"
  let bulkFp := capFp ++ "_Bulk"
  let hasPart := fun path mpn fp => nl.comps.any (fun c =>
    c.atoPath == path && c.part == mpn && c.footprint == fp)
  let caps := DboardAlice15.allCapacitors.filter fun c => !split || c.ref != "shifter.c_u3"
  let ssotPassivesOk :=
    caps.all (fun c =>
      hasPart c.ref c.mpn (if c.ref == "c_vdd_bulk" then bulkFp else capFp)) &&
    (nl.comps.filter (fun c => c.footprint == capFp || c.footprint == bulkFp)).length == caps.length
  let bomOk := nl.comps.length == 2 * keys.length + (if split then 11 else 13) && nl.comps.all (fun c => c.footprint != "" && c.part != "")
  allOk := (← runCheck s!"Sec 8/10| ERC-12: All {keys.length} matrix paths, 8 XIAO row pins, {caps.length} SSOT capacitors sync & {nl.comps.length} BOM footprints valid"
    (matrixOk && mcuRowOk && ssotPassivesOk && bomOk)) && allOk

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
      let hand ← match args.drop 1 with
        | [] => pure none
        | ["left"] => pure (some DboardAlice15.Split.Hand.left)
        | ["right"] => pure (some DboardAlice15.Split.Hand.right)
        | _ => throw (IO.userError "Expected verify-netlist file.net [left|right]")
      let ok ← NetlistErc.runAllErc nl hand
      if ok then
        IO.println "[Lean 4 ERC] ALL 12 REAL-NETLIST ERC RULES PASSED (Sections 2–10 verified)!"
        pure 0
      else
        IO.eprintln "[Lean 4 ERC] ONE OR MORE ERC CHECKS FAILED!"
        pure 1
