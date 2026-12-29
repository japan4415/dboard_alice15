"""One-time extraction with KiCad 9's pcbnew bindings (not needed to build)."""

import argparse
from pathlib import Path

import pcbnew

ECAD = Path(__file__).resolve().parent
BOARD = ECAD.parent / "dboard_alice15_ver.1.kicad_pcb"
LIBRARIES = {"discord_original", "dboard_logo"}


def place_switch_reference(fp):
    """Put the readable designator between the upper switch pads, inside the ring."""
    ref = fp.Reference()
    ref.SetLayer(pcbnew.F_SilkS)
    ref.SetMirrored(False)
    ref.SetFPRelativePosition(pcbnew.VECTOR2I_MM(-0.65, -4.05))
    ref.SetTextAngleDegrees(fp.GetOrientationDegrees())
    ref.SetTextSize(pcbnew.VECTOR2I_MM(0.95, 0.95))
    ref.SetTextThickness(pcbnew.FromMM(0.15))


def extract(output: Path) -> None:
    # Legacy modules have no UUIDs. Keep KiCad's assigned IDs stable across runs.
    pcbnew.KIID.SeedGenerator(15)
    board = pcbnew.LoadBoard(str(BOARD))
    io = pcbnew.PCB_IO_KICAD_SEXPR()
    seen = set()
    # Prefer an unrotated instance. In particular, both 2.75U keys are tilted.
    for fp in sorted(board.GetFootprints(), key=lambda f: (abs(f.GetOrientationDegrees()), f.GetReference())):
        lib = str(fp.GetFPID().GetLibNickname())
        name = str(fp.GetFPID().GetLibItemName())
        if lib not in LIBRARIES or (lib, name) in seen:
            continue
        seen.add((lib, name))
        fp.ClearAllNets()
        fp.SetOrientationDegrees(0)
        fp.SetPosition(pcbnew.VECTOR2I(0, 0))
        fp.SetReference("REF**")
        fp.SetValue(name)
        # Keep the switch outline for assembly drawings, clear of the top artwork.
        if name.startswith("Switch_MX_Alps_"):
            place_switch_reference(fp)
            for item in fp.GraphicalItems():
                if item.GetLayer() == pcbnew.F_SilkS:
                    item.SetLayer(pcbnew.F_Fab)
        # The KiCad 5 switch holes also carried F.SilkS, causing one
        # silk-over-mask warning per hole in KiCad 9.
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                layers = pad.GetLayerSet()
                layers.RemoveLayer(pcbnew.F_SilkS)
                pad.SetLayerSet(layers)
        if not fp.GetPadCount():
            fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        elif not fp.HasThroughHolePads():
            fp.SetAttributes(pcbnew.FP_SMD)
        library = output / f"{lib}.pretty"
        library.mkdir(parents=True, exist_ok=True)
        io.FootprintSave(str(library), fp)
    print(f"Extracted {len(seen)} footprints from {BOARD.name} into {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the two .pretty libraries")
    extract(parser.parse_args().output.resolve())
