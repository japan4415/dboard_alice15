#!/usr/bin/env python3
"""
Parametric MCAD generator & Tier-2 3D interference verifier for dboard_alice15.
Consumes ONLY the Lean 4 formally verified specification:
    spec/dboard_alice15.verified.json

Generates manufacturing-ready STEP, DXF, and SVG files in mcad/outputs/
and asserts exact 3D B-Rep non-interference using OpenCASCADE (build123d).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from build123d import (
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    ExportDXF,
    ExportSVG,
    Location,
    Locations,
    Mode,
    Polyline,
    Rectangle,
    export_gltf,
    export_step,
    export_stl,
    extrude,
    fillet,
    insert,
    make_face,
    offset,
)

ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "spec" / "dboard_alice15.verified.json"
OUT_DIR = ROOT / "mcad" / "outputs"

WALL_MARGIN_MM = 7.0       # Acrylic case wall width around PCB
PCB_CLEARANCE_MM = 0.5     # Radial clearance between PCB edge and inner cavity wall
CORNER_FILLET_MM = 3.0     # Outer case corner radius
M3_HOLE_DIA_MM = 3.2       # M3 clearance hole diameter
MX_CUTOUT_MM = 14.0        # Standard Cherry MX switch plate cutout


def compute_mounting_holes(outline: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Place 10 M3 screw holes centered inside the outer bezel rim around the 6-gon."""
    # Offset distance from board outline = WALL_MARGIN_MM / 2 + PCB_CLEARANCE_MM / 2 = 3.75 mm outward
    # Compute outward unit normals for each edge and place holes along edges/corners.
    pts = outline
    n = len(pts)

    def edge_outward_normal(i: int) -> tuple[float, float]:
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        l = math.hypot(dx, dy)
        # For CCW polygon, outward normal is (dy/l, -dx/l)
        return (dy / l, -dx / l)

    rim_dist = WALL_MARGIN_MM * 0.55  # 3.85 mm outside PCB edge (inside 7.0 mm wall)
    holes: list[tuple[float, float]] = []

    # Place holes along the long edges (left, bottom-left, bottom-right, right, top x3)
    # Edges:
    # 0: TL(-36.47, 131.28) -> BL(-36.47, 36.57)   [left]
    # 1: BL -> BCL(131.53, 13.04)                  [bottom-left]
    # 2: BCL -> BCR(147.39, 13.08)                 [bottom-center]
    # 3: BCR -> BR(315.35, 36.56)                  [bottom-right]
    # 4: BR -> TR(315.26, 131.27)                  [right]
    # 5: TR -> TL                                  [top]
    placements = [
        (0, 0.25),
        (0, 0.75),
        (1, 0.50),
        (2, 0.50),
        (3, 0.50),
        (4, 0.25),
        (4, 0.75),
        (5, 0.20),
        (5, 0.50),
        (5, 0.80),
    ]
    for edge_idx, t in placements:
        x1, y1 = pts[edge_idx]
        x2, y2 = pts[(edge_idx + 1) % n]
        nx, ny = edge_outward_normal(edge_idx)
        hx = x1 + t * (x2 - x1) + rim_dist * nx
        hy = y1 + t * (y2 - y1) + rim_dist * ny
        holes.append((hx, hy))
    return holes


def make_board_face(outline: list[tuple[float, float]]):
    with BuildSketch() as sk:
        with BuildLine():
            Polyline(*outline, close=True)
        make_face()
    return sk.sketch


def make_outer_face(outline: list[tuple[float, float]]):
    base = make_board_face(outline)
    with BuildSketch() as sk:
        offset(base, amount=WALL_MARGIN_MM)
        fillet(sk.vertices(), radius=CORNER_FILLET_MM)
    return sk.sketch


def make_cavity_face(outline: list[tuple[float, float]]):
    base = make_board_face(outline)
    with BuildSketch() as sk:
        offset(base, amount=PCB_CLEARANCE_MM)
    return sk.sketch


def assert_zero_interference(name_a: str, solid_a, name_b: str, solid_b, tol_mm3: float = 1e-3) -> None:
    inter = solid_a & solid_b
    vol = inter.volume if hasattr(inter, "volume") else 0.0
    if vol > tol_mm3:
        raise AssertionError(
            f"3D INTERFERENCE DETECTED: {name_a} intersects {name_b} by {vol:.4f} mm^3!"
        )
    print(f"  [3D OK] {name_a:20s} ∩ {name_b:20s} = {vol:.6f} mm^3")


def export_sketch_dxf(sketch, path: Path) -> None:
    exporter = ExportDXF(version="R2010")
    exporter.add_shape(sketch)
    exporter.write(str(path))


def export_sketch_svg(sketch, path: Path) -> None:
    exporter = ExportSVG(scale=1.0)
    exporter.add_shape(sketch)
    exporter.write(str(path))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))

    outline = [(p["x_mm"], p["y_mm"]) for p in spec["board_outline"]]
    keys = spec["keys"]
    comps = spec["components"]
    st = spec["stackup_mm"]
    holes = compute_mounting_holes(outline)

    # Z coordinates derived directly from Lean-verified stackup
    z_bottom_0 = 0.0
    z_cavity_0 = z_bottom_0 + st["bottom_plate"]
    z_pcb_0 = z_cavity_0 + st["under_pcb_cavity"]
    z_pcb_top = z_pcb_0 + st["pcb_thickness"]
    z_plate_0 = z_pcb_top + st["switch_plate_gap"]
    z_bezel_0 = z_plate_0 + st["top_plate"]
    z_top = z_bezel_0 + st["top_bezel"]

    assert abs(z_top - st["total_height"]) < 1e-6, "Z stackup mismatch with verified JSON"

    board_face = make_board_face(outline)
    outer_face = make_outer_face(outline)
    cavity_face = make_cavity_face(outline)

    # ------------------------------------------------------------------
    # 1. Bottom Plate (3.0 mm)
    # ------------------------------------------------------------------
    with BuildSketch() as sk_bottom:
        insert(outer_face)
        with Locations(*holes):
            Circle(M3_HOLE_DIA_MM / 2.0, mode=Mode.SUBTRACT)

    with BuildPart() as part_bottom:
        extrude(sk_bottom.sketch, amount=st["bottom_plate"])
    bottom_solid = part_bottom.part.locate(Location((0, 0, z_bottom_0)))

    # ------------------------------------------------------------------
    # 2. Lower Wall Ring (13.0 mm cavity below PCB + 1.6 mm PCB surround + 3.5 mm switch gap = 18.1 mm)
    # ------------------------------------------------------------------
    wall_ring_h = st["under_pcb_cavity"] + st["pcb_thickness"] + st["switch_plate_gap"]
    with BuildSketch() as sk_wall:
        insert(outer_face)
        insert(cavity_face, mode=Mode.SUBTRACT)
        with Locations(*holes):
            Circle(M3_HOLE_DIA_MM / 2.0, mode=Mode.SUBTRACT)

    with BuildPart() as part_wall:
        extrude(sk_wall.sketch, amount=wall_ring_h)
    wall_solid = part_wall.part.locate(Location((0, 0, z_cavity_0)))

    # ------------------------------------------------------------------
    # 3. Top Switch Plate (1.5 mm) — 65 rotated 14x14 mm MX cutouts + MCU/controls window
    # ------------------------------------------------------------------
    with BuildSketch() as sk_plate:
        insert(outer_face)
        # 65 switch cutouts from Lean-verified coordinates & +-15 deg angles
        for k in keys:
            with Locations(Location((k["x_mm"], k["y_mm"]), k["angle_deg"])):
                Rectangle(MX_CUTOUT_MM, MX_CUTOUT_MM, mode=Mode.SUBTRACT)
        # Electronics access cutouts for top-side components (BLE Micro Pro, reset switch, slide switch, logo LED)
        for c in comps:
            if c["side"] in ("top", "both"):
                margin = 1.0
                with Locations(Location((c["x_mm"], c["y_mm"]), c["angle_deg"])):
                    Rectangle(c["width_mm"] + margin, c["height_mm"] + margin, mode=Mode.SUBTRACT)
        # Perimeter M3 mounting holes
        with Locations(*holes):
            Circle(M3_HOLE_DIA_MM / 2.0, mode=Mode.SUBTRACT)

    with BuildPart() as part_plate:
        extrude(sk_plate.sketch, amount=st["top_plate"])
    plate_solid = part_plate.part.locate(Location((0, 0, z_plate_0)))

    # ------------------------------------------------------------------
    # 4. Top Bezel (6.0 mm)
    # ------------------------------------------------------------------
    with BuildSketch() as sk_bezel:
        insert(outer_face)
        insert(cavity_face, mode=Mode.SUBTRACT)
        with Locations(*holes):
            Circle(M3_HOLE_DIA_MM / 2.0, mode=Mode.SUBTRACT)

    with BuildPart() as part_bezel:
        extrude(sk_bezel.sketch, amount=st["top_bezel"])
    bezel_solid = part_bezel.part.locate(Location((0, 0, z_bezel_0)))

    # ------------------------------------------------------------------
    # 5. PCB + Electronic Components 3D Mockup (for real 3D interference verification)
    # ------------------------------------------------------------------
    with BuildPart() as part_pcb:
        extrude(board_face, amount=st["pcb_thickness"])
    pcb_solid = part_pcb.part.locate(Location((0, 0, z_pcb_0)))

    # Bottom-side battery holders (BC1, BC2: 12.0 mm below PCB bottom)
    battery_solids = []
    top_comp_solids = []
    for c in comps:
        if c["part"] == "BatteryHolder_BK82":
            h = 12.0
            with BuildPart() as bp:
                with BuildSketch(Location((c["x_mm"], c["y_mm"], z_pcb_0 - h), (0, 0, c["angle_deg"]))):
                    Rectangle(c["width_mm"], c["height_mm"])
                extrude(amount=h)
            battery_solids.append(bp.part)
        elif c["side"] == "top":
            h = 8.5 if c["part"] == "BLEMicroPro" else 3.0
            with BuildPart() as tp:
                with BuildSketch(Location((c["x_mm"], c["y_mm"], z_pcb_top), (0, 0, c["angle_deg"]))):
                    Rectangle(c["width_mm"], c["height_mm"])
                extrude(amount=h)
            top_comp_solids.append((c["ref"], tp.part))

    batteries_compound = Compound(children=battery_solids)

    # Switch body mockup (13.8 x 13.8 mm passing through 14.0 x 14.0 mm plate cutouts: 0.1 mm clearance/side)
    switch_solids = []
    for k in keys:
        with BuildPart() as sp:
            with BuildSketch(Location((k["x_mm"], k["y_mm"], z_pcb_top), (0, 0, k["angle_deg"]))):
                Rectangle(13.8, 13.8)
            extrude(amount=st["switch_plate_gap"] + st["top_plate"] + 4.0)
        switch_solids.append(sp.part)
    switches_compound = Compound(children=switch_solids)

    # ------------------------------------------------------------------
    # 6. Tier-2 3D Boolean Interference Verification (OpenCASCADE B-Rep)
    # ------------------------------------------------------------------
    print("[build123d] Running Tier-2 3D B-Rep boolean interference checks...")
    assert_zero_interference("pcb", pcb_solid, "bottom_plate", bottom_solid)
    assert_zero_interference("pcb", pcb_solid, "lower_wall_ring", wall_solid)
    assert_zero_interference("pcb", pcb_solid, "top_plate", plate_solid)
    assert_zero_interference("pcb", pcb_solid, "top_bezel", bezel_solid)
    assert_zero_interference("batteries(BC1,BC2)", batteries_compound, "bottom_plate", bottom_solid)
    assert_zero_interference("batteries(BC1,BC2)", batteries_compound, "lower_wall_ring", wall_solid)
    assert_zero_interference("65_switches", switches_compound, "top_plate", plate_solid)
    assert_zero_interference("65_switches", switches_compound, "top_bezel", bezel_solid)
    for ref, tsolid in top_comp_solids:
        assert_zero_interference(f"comp_{ref}", tsolid, "top_plate", plate_solid)
        assert_zero_interference(f"comp_{ref}", tsolid, "top_bezel", bezel_solid)
        assert_zero_interference(f"comp_{ref}", tsolid, "65_switches", switches_compound)

    # ------------------------------------------------------------------
    # 7. Export STEP (3D), DXF (2D CNC/Laser), and SVG (2D Vector)
    # ------------------------------------------------------------------
    case_compound = Compound(children=[bottom_solid, wall_solid, plate_solid, bezel_solid])
    full_assembly = Compound(
        children=[
            bottom_solid,
            wall_solid,
            pcb_solid,
            batteries_compound,
            switches_compound,
            *[s for _, s in top_comp_solids],
            plate_solid,
            bezel_solid,
        ]
    )

    export_step(plate_solid, str(OUT_DIR / "top_plate.step"))
    export_step(case_compound, str(OUT_DIR / "acrylic_case.step"))
    export_step(full_assembly, str(OUT_DIR / "full_assembly.step"))
    export_stl(plate_solid, str(OUT_DIR / "top_plate.stl"))
    export_stl(full_assembly, str(OUT_DIR / "full_assembly.stl"))
    export_gltf(full_assembly, str(OUT_DIR / "full_assembly.glb"), binary=True)

    export_sketch_dxf(sk_plate.sketch, OUT_DIR / "top_plate.dxf")
    export_sketch_dxf(sk_bottom.sketch, OUT_DIR / "bottom_plate.dxf")
    export_sketch_dxf(sk_wall.sketch, OUT_DIR / "lower_wall_ring.dxf")
    export_sketch_dxf(sk_bezel.sketch, OUT_DIR / "top_bezel.dxf")

    export_sketch_svg(sk_plate.sketch, OUT_DIR / "top_plate.svg")

    bbox = full_assembly.bounding_box()
    print(
        f"[build123d] Exported STEP/DXF/SVG to {OUT_DIR.relative_to(ROOT)}/ "
        f"(assembly size: {bbox.size.X:.2f} x {bbox.size.Y:.2f} x {bbox.size.Z:.2f} mm)"
    )


if __name__ == "__main__":
    main()
