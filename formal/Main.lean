import DboardAlice15

def main (args : List String) : IO Unit := do
  let outPath : System.FilePath :=
    match args with
    | p :: _ => p
    | []     => "../spec/dboard_alice15.verified.json"
  if let some parent := outPath.parent then
    IO.FS.createDirAll parent
  let json := DboardAlice15.renderVerifiedJson DboardAlice15.verifiedDboardAlice15
  IO.FS.writeFile outPath json
  IO.println s!"[Lean 4] All formal proofs passed. Exported verified spec -> {outPath}"
  for h in DboardAlice15.Split.hands do
    let hand := if h == .left then "left" else "right"
    let path := outPath.withFileName s!"v6-{hand}.verified.json"
    IO.FS.writeFile path (DboardAlice15.renderSplitJson DboardAlice15.verifiedDboardAlice15
      DboardAlice15.Split.verifiedSplit h)
    IO.println s!"[Lean 4] Verified split -> {path}"
