#!/usr/bin/env python3
"""
Parametric MCAD generator & Tier-2 3D interference verifier for dboard_alice15 ver.2:
  - One-piece 3D-printed top_case & bottom_case (5 deg typing tilt, M3 heat-set inserts)
  - Gasket mount (9 perimeter tabs, 3.0 mm -> 2.0 mm compressed PORON/silicone gaskets)
  - Separate 1.5 mm switch_plate (FR4 / Alu / Acrylic) with 65 MX cutouts + 5 2U stabilizers
  - Wired 24-pin Pro Micro positioned at rear-left edge with direct rear USB-C port cutout

Consumes ONLY the Lean 4 formally verified specification:
    spec/dboard_alice15.verified.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from build123d import (
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cone,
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

CORNER_FILLET_MM = 3.5
MX_CUTOUT_MM = 14.0
STAB_OFFSET_MM = 11.938   # Standard Cherry MX 2U PCB-mount stabilizer center offset
STAB_SLOT_W_MM = 7.0
STAB_SLOT_H_MM = 15.0
M3_CLEARANCE_DIA_MM = 3.4
M3_COUNTERBORE_DIA_MM = 6.2
M3_INSERT_DEPTH_MM = 6.0
GASKET_POCKET_CLEARANCE_MM = 0.5
ELECTRONICS_BAY_SPLIT_X_MM = -16.6  # Clears SW60 keycap (-15.84) by 0.76 mm and covers U1 (-17.0)


def edge_frame(outline: list[tuple[float, float]], edge_idx: int, t: float):
    """Return (x, y, outward_nx, outward_ny, edge_angle_deg) along CCW polygon edge."""
    n = len(outline)
    x1, y1 = outline[edge_idx]
    x2, y2 = outline[(edge_idx + 1) % n]
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    # Outward unit normal for CCW polygon
    nx, ny = dy / length, -dx / length
    px = x1 + t * dx
    py = y1 + t * dy
    ang_deg = math.degrees(math.atan2(dy, dx))
    return px, py, nx, ny, ang_deg


def compute_gasket_tabs(outline: list[tuple[float, float]]) -> list[tuple[float, float, float, float, float]]:
    """9 evenly balanced perimeter gasket tab locations (disjoint from M3 screws and USB-C)."""
    # Edges:
    # 0: left (TL -> BL), 1: bottom-left, 2: bottom-center,
    # 3: bottom-right, 4: right (BR -> TR), 5: top/rear (TR -> TL)
    placements = [
        (0, 0.50),  # Left center
        (1, 0.28),  # Bottom-left outer
        (1, 0.74),  # Bottom-left inner
        (3, 0.26),  # Bottom-right inner
        (3, 0.72),  # Bottom-right outer
        (4, 0.50),  # Right center
        (5, 0.18),  # Rear right
        (5, 0.50),  # Rear center
        (5, 0.80),  # Rear left-center (well clear of USB-C at x=-26 / t=0.97)
    ]
    return [edge_frame(outline, ei, t) for ei, t in placements]


def compute_m3_screw_positions(
    outline: list[tuple[float, float]], offset_mm: float
) -> list[tuple[float, float]]:
    """10 M3 heat-set insert screw locations placed strictly between gasket tabs."""
    placements = [
        (0, 0.14),  # Left upper
        (0, 0.86),  # Left lower
        (1, 0.51),  # Bottom-left mid
        (2, 0.50),  # Bottom-center V-apex
        (3, 0.49),  # Bottom-right mid
        (4, 0.14),  # Right lower
        (4, 0.86),  # Right upper
        (5, 0.06),  # Rear far-right
        (5, 0.34),  # Rear right-mid
        (5, 0.66),  # Rear left-mid
    ]
    pts = []
    for ei, t in placements:
        px, py, nx, ny, _ = edge_frame(outline, ei, t)
        pts.append((px + offset_mm * nx, py + offset_mm * ny))
    return pts


def make_board_face(outline: list[tuple[float, float]]):
    with BuildSketch() as sk:
        with BuildLine():
            Polyline(*outline, close=True)
        make_face()
    return sk.sketch


def make_offset_face(outline: list[tuple[float, float]], amount: float, fillet_r: float = 0.0):
    base = make_board_face(outline)
    with BuildSketch() as sk:
        offset(base, amount=amount)
        if fillet_r > 0:
            fillet(sk.vertices(), radius=fillet_r)
    return sk.sketch


def assert_zero_interference(
    name_a: str, solid_a, name_b: str, solid_b, tol_mm3: float = 1e-3
) -> None:
    inter = solid_a & solid_b
    vol = inter.volume if hasattr(inter, "volume") else 0.0
    if vol > tol_mm3:
        raise AssertionError(
            f"3D INTERFERENCE DETECTED: {name_a} intersects {name_b} by {vol:.4f} mm^3!"
        )
    print(f"  [3D OK] {name_a:24s} ∩ {name_b:20s} = {vol:.6f} mm^3")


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
    comps = {c["ref"]: c for c in spec["components"]}
    cs = spec["case_spec_mm"]

    wall_margin = cs["wall_margin"]              # 11.0 mm
    pcb_clearance = cs["pcb_clearance"]          # 1.0 mm
    tab_protrusion = cs["gasket_tab_protrusion"] # 6.0 mm
    tab_width = cs["gasket_tab_width"]           # 18.0 mm
    gasket_comp = cs["gasket_compressed"]        # 2.0 mm
    m3_insert_dia = cs["m3_insert_hole_dia"]     # 4.2 mm
    m3_offset = cs["m3_insert_radius_from_board"]# 5.5 mm
    tilt_deg = cs["typing_tilt_deg"]             # 5 deg
    usb_w = cs["usb_cutout_width"]               # 14.0 mm
    usb_h = cs["usb_cutout_height"]              # 9.0 mm

    # Board-local Z coordinates (z = 0.0 is internal floor of bottom_case)
    z_floor_0 = 0.0
    z_pcb_0 = cs["under_pcb_cavity"]             # 6.0 mm
    z_pcb_top = z_pcb_0 + cs["pcb_thickness"]    # 7.6 mm
    z_plate_0 = z_pcb_top + cs["switch_plate_gap"]  # 11.1 mm (parting seam!)
    z_plate_top = z_plate_0 + cs["top_plate"]    # 12.6 mm
    z_case_top = z_plate_top + cs["top_bezel_above_plate"]  # 20.1 mm
    z_elec_ceiling = z_case_top - cs["electronics_deck"]    # 18.1 mm

    board_face = make_board_face(outline)
    outer_face = make_offset_face(outline, wall_margin, fillet_r=CORNER_FILLET_MM)
    cavity_face = make_offset_face(outline, pcb_clearance, fillet_r=1.0)

    tabs = compute_gasket_tabs(outline)
    screws = compute_m3_screw_positions(outline, m3_offset)

    # Outer bounding box in X/Y for wedge slicing & key-window mask
    obbox = outer_face.bounding_box()
    y_min = obbox.min.Y
    y_max = obbox.max.Y
    x_min = obbox.min.X
    x_max = obbox.max.X
    cx_mid = (x_min + x_max) / 2.0
    cy_mid = (y_min + y_max) / 2.0

    # ------------------------------------------------------------------
    # 1. Separate 1.5 mm Switch Plate (65 MX cutouts + 5 stabilizers + 9 gasket tabs)
    # ------------------------------------------------------------------
    with BuildSketch() as sk_plate:
        insert(board_face)
        # Add 9 perimeter gasket tabs extending outward from boardOutline
        for px, py, nx, ny, ang in tabs:
            # Tab spans from -1.0 mm inside board edge to +tab_protrusion outside
            depth = tab_protrusion + 1.0
            shift = (tab_protrusion - 1.0) / 2.0
            with Locations(Location((px + shift * nx, py + shift * ny), ang)):
                Rectangle(tab_width, depth, mode=Mode.ADD)
        # 65 MX switch cutouts + 2U stabilizer slots for stabilized keys
        for k in keys:
            loc = Location((k["x_mm"], k["y_mm"]), k["angle_deg"])
            with Locations(loc):
                Rectangle(MX_CUTOUT_MM, MX_CUTOUT_MM, mode=Mode.SUBTRACT)
                if k["stabilizer"]:
                    # Cherry MX 2U PCB-mount stabilizer cutouts at +-11.938 mm + wire bridge
                    rad = math.radians(k["angle_deg"])
                    c, s = math.cos(rad), math.sin(rad)
                    for sign in (-1.0, 1.0):
                        sx = k["x_mm"] + sign * STAB_OFFSET_MM * c
                        sy = k["y_mm"] + sign * STAB_OFFSET_MM * s
                        with Locations(Location((sx, sy), k["angle_deg"])):
                            Rectangle(STAB_SLOT_W_MM, STAB_SLOT_H_MM, mode=Mode.SUBTRACT)
                    Rectangle(STAB_OFFSET_MM * 2.0, 6.0, mode=Mode.SUBTRACT)
        # Open top-left corner notch for Pro Micro U1 (avoids fragile 0.47 mm edge sliver;
        # keeps 3.58 mm margin above left gasket tab and 2.16 mm left of SW60 cutout)
        u1 = comps["U1"]
        u1_notch_x_max = u1["x_mm"] + u1["width_mm"] / 2.0 + 1.0  # -16.0 mm
        u1_notch_y_min = u1["y_mm"] - u1["height_mm"] / 2.0 - 1.0 # 96.5 mm
        u1_notch_x_min = x_min - 2.0
        u1_notch_y_max = y_max + 2.0
        with Locations(
            Location(
                ((u1_notch_x_min + u1_notch_x_max) / 2.0, (u1_notch_y_min + u1_notch_y_max) / 2.0),
                0,
            )
        ):
            Rectangle(u1_notch_x_max - u1_notch_x_min, u1_notch_y_max - u1_notch_y_min, mode=Mode.SUBTRACT)
        d68 = comps["D68"]
        with Locations(Location((d68["x_mm"], d68["y_mm"]), 0)):
            Rectangle(d68["width_mm"] + 2.0, d68["height_mm"] + 2.0, mode=Mode.SUBTRACT)

    with BuildPart() as part_plate:
        extrude(sk_plate.sketch, amount=cs["top_plate"])
    plate_solid = part_plate.part.locate(Location((0, 0, z_plate_0)))

    # ------------------------------------------------------------------
    # 2. Compressed PORON / Silicone Gasket Strips (9 lower + 9 upper, 2.0 mm compressed)
    # ------------------------------------------------------------------
    gasket_solids_lower = []
    gasket_solids_upper = []
    gasket_len = tab_width - 2.0       # 16.0 mm strip on 18.0 mm tab
    gasket_depth = tab_protrusion - pcb_clearance - 0.5  # 4.5 mm wide strip seated outside cavity
    gasket_shift = pcb_clearance + 0.25 + gasket_depth / 2.0
    for px, py, nx, ny, ang in tabs:
        gx, gy = px + gasket_shift * nx, py + gasket_shift * ny
        with BuildPart() as gl:
            with BuildSketch(Location((gx, gy, z_plate_0 - gasket_comp), (0, 0, ang))):
                Rectangle(gasket_len, gasket_depth)
            extrude(amount=gasket_comp)
        gasket_solids_lower.append(gl.part)

        with BuildPart() as gu:
            with BuildSketch(Location((gx, gy, z_plate_top), (0, 0, ang))):
                Rectangle(gasket_len, gasket_depth)
            extrude(amount=gasket_comp)
        gasket_solids_upper.append(gu.part)

    lower_gaskets = Compound(children=gasket_solids_lower)
    upper_gaskets = Compound(children=gasket_solids_upper)
    all_gaskets = Compound(children=gasket_solids_lower + gasket_solids_upper)

    # ------------------------------------------------------------------
    # 3. One-Piece 3D-Printed Bottom Case (5 deg ergonomic wedge + 9 gasket pockets + USB-C + M3)
    # ------------------------------------------------------------------
    wedge_extra_z = (y_max - y_min) * math.tan(math.radians(tilt_deg)) + cs["bottom_floor_min"] + 10.0
    with BuildPart() as bp_raw:
        with BuildSketch(Location((0, 0, -wedge_extra_z))):
            insert(outer_face)
        extrude(amount=wedge_extra_z + z_plate_0)

    # Slice bottom at exact 5 deg desk plane passing through (y_min, z = -bottom_floor_min)
    # A point on the desk plane satisfies: z_desk(y) = -bottom_floor_min - (y - y_min) * tan(tilt_deg)
    # In a frame rotated by -tilt_deg around X at (cx_mid, y_min, -bottom_floor_min), Z >= 0 is above the desk!
    desk_frame = Location((cx_mid, y_min, -cs["bottom_floor_min"]), (-tilt_deg, 0, 0))
    above_desk_halfspace = Box(600, 400, 200).locate(
        desk_frame * Location((0, 150, 100))
    )
    bottom_solid = bp_raw.part & above_desk_halfspace

    # Subtract internal PCB cavity (z = 0.0 .. z_plate_0)
    with BuildPart() as p_cav:
        with BuildSketch(Location((0, 0, z_floor_0))):
            insert(cavity_face)
        extrude(amount=z_plate_0 - z_floor_0 + 1.0)
    bottom_solid = bottom_solid - p_cav.part

    # Subtract 9 lower gasket pockets (z = z_plate_0 - gasket_comp .. z_plate_0)
    for px, py, nx, ny, ang in tabs:
        p_depth = tab_protrusion + GASKET_POCKET_CLEARANCE_MM + 1.0
        p_shift = (tab_protrusion + GASKET_POCKET_CLEARANCE_MM - 1.0) / 2.0
        with BuildPart() as gp:
            with BuildSketch(
                Location((px + p_shift * nx, py + p_shift * ny, z_plate_0 - gasket_comp), (0, 0, ang))
            ):
                Rectangle(tab_width + 2.0 * GASKET_POCKET_CLEARANCE_MM, p_depth)
            extrude(amount=gasket_comp + 1.0)
        bottom_solid = bottom_solid - gp.part

    # Subtract rear USB-C port lower slot (x = U1.x, z = z_pcb_top + 1.5 .. z_plate_0)
    u1_x = comps["U1"]["x_mm"]
    usb_z_bot = z_pcb_top + 1.5   # 9.1 mm
    usb_z_top = usb_z_bot + usb_h # 18.1 mm (matches electronics bay ceiling!)
    with BuildPart() as p_usb_cut:
        with BuildSketch(Location((u1_x, y_max - wall_margin / 2.0, usb_z_bot))):
            Rectangle(usb_w, wall_margin + 6.0)
        extrude(amount=usb_h)
    bottom_solid = bottom_solid - p_usb_cut.part

    # Subtract Reset Switch (SW68) bottom pinhole (Ø2.5 mm)
    sw68 = comps["SW68"]
    with BuildPart() as p_rst_hole:
        with BuildSketch(Location((sw68["x_mm"], sw68["y_mm"], -wedge_extra_z))):
            Circle(1.25)
        extrude(amount=wedge_extra_z + z_floor_0 + 2.0)
    bottom_solid = bottom_solid - p_rst_hole.part

    # Subtract 10 M3 through-holes + bottom counterbores + 45 deg FDM support-free cone transitions
    cb_top_z = 4.0
    cb_cone_h = (M3_COUNTERBORE_DIA_MM - M3_CLEARANCE_DIA_MM) / 2.0  # 1.4 mm (45 deg!)
    for sx, sy in screws:
        with BuildPart() as sh:
            with BuildSketch(Location((sx, sy, -wedge_extra_z))):
                Circle(M3_CLEARANCE_DIA_MM / 2.0)
            extrude(amount=wedge_extra_z + z_plate_0 + 2.0)
        with BuildPart() as cb:
            with BuildSketch(Location((sx, sy, -wedge_extra_z))):
                Circle(M3_COUNTERBORE_DIA_MM / 2.0)
            extrude(amount=wedge_extra_z + cb_top_z)
        cb_cone = Cone(
            bottom_radius=M3_COUNTERBORE_DIA_MM / 2.0,
            top_radius=M3_CLEARANCE_DIA_MM / 2.0,
            height=cb_cone_h,
        ).locate(Location((sx, sy, cb_top_z + cb_cone_h / 2.0)))
        bottom_solid = bottom_solid - sh.part - cb.part - cb_cone

    # ------------------------------------------------------------------
    # 4. One-Piece 3D-Printed Top Case (integrated Pro Micro hood + 9 gasket pockets + 10 M3 inserts)
    # ------------------------------------------------------------------
    with BuildPart() as tp_raw:
        with BuildSketch(Location((0, 0, z_plate_0))):
            insert(outer_face)
        extrude(amount=z_case_top - z_plate_0)
    top_solid = tp_raw.part

    # Key-cluster through opening (cavity_face where x >= ELECTRONICS_BAY_SPLIT_X_MM)
    with BuildPart() as p_key_open:
        with BuildSketch(Location((0, 0, z_plate_0 - 1.0))):
            insert(cavity_face)
        extrude(amount=z_case_top - z_plate_0 + 2.0)
    key_mask = Box(x_max - ELECTRONICS_BAY_SPLIT_X_MM + 20.0, y_max - y_min + 40.0, 40.0).locate(
        Location(((ELECTRONICS_BAY_SPLIT_X_MM + x_max + 20.0) / 2.0, cy_mid, z_plate_0 + 5.0))
    )
    top_solid = top_solid - (p_key_open.part & key_mask)

    # Electronics bay underside recess (z = z_plate_0 .. z_elec_ceiling = 18.1 mm, leaving 2.0 mm top deck)
    with BuildPart() as p_elec_recess:
        with BuildSketch(Location((0, 0, z_plate_0 - 1.0))):
            insert(cavity_face)
        extrude(amount=z_elec_ceiling - z_plate_0 + 1.0)
    top_solid = top_solid - p_elec_recess.part

    # Logo LED diffuser window (Ø6.0 mm through electronics top deck over D68)
    with BuildPart() as p_led_win:
        with BuildSketch(Location((d68["x_mm"], d68["y_mm"], z_elec_ceiling - 1.0))):
            Circle(3.0)
        extrude(amount=cs["electronics_deck"] + 2.0)
    top_solid = top_solid - p_led_win.part

    # 9 Upper Gasket + Plate Tab pockets (z = z_plate_0 .. z_plate_top + gasket_comp = 14.6 mm)
    upper_pocket_h = cs["top_plate"] + gasket_comp  # 3.5 mm
    for px, py, nx, ny, ang in tabs:
        p_depth = tab_protrusion + GASKET_POCKET_CLEARANCE_MM + 1.0
        p_shift = (tab_protrusion + GASKET_POCKET_CLEARANCE_MM - 1.0) / 2.0
        with BuildPart() as ugp:
            with BuildSketch(
                Location((px + p_shift * nx, py + p_shift * ny, z_plate_0 - 0.5), (0, 0, ang))
            ):
                Rectangle(tab_width + 2.0 * GASKET_POCKET_CLEARANCE_MM, p_depth)
            extrude(amount=upper_pocket_h + 0.5)
        top_solid = top_solid - ugp.part

    # Rear USB-C port upper slot
    top_solid = top_solid - p_usb_cut.part

    # 10 M3 brass heat-set insert blind bores (Ø4.2 mm × 6.0 mm upward from z_plate_0)
    m3_insert_solids = []
    for sx, sy in screws:
        with BuildPart() as ih:
            with BuildSketch(Location((sx, sy, z_plate_0 - 0.5))):
                Circle(m3_insert_dia / 2.0)
            extrude(amount=M3_INSERT_DEPTH_MM + 0.5)
        top_solid = top_solid - ih.part
        with BuildPart() as ins_mock:
            with BuildSketch(Location((sx, sy, z_plate_0 + 0.1))):
                Circle(m3_insert_dia / 2.0 - 0.1)
            extrude(amount=M3_INSERT_DEPTH_MM - 0.2)
        m3_insert_solids.append(ins_mock.part)
    m3_inserts_compound = Compound(children=m3_insert_solids)

    # ------------------------------------------------------------------
    # 5. PCB + Wired Pro Micro + 65 Switches + USB-C Plug Clearance Mockup
    # ------------------------------------------------------------------
    with BuildPart() as part_pcb:
        extrude(board_face, amount=cs["pcb_thickness"])
    pcb_solid = part_pcb.part.locate(Location((0, 0, z_pcb_0)))

    # Switch solder pins envelope (3.3 mm below PCB) AND worst-case compressed travel (-1.5 mm!)
    solder_pin_h = 3.3
    max_flex = cs["gasket_max_travel"]
    pin_solids_flexed = []
    switch_solids = []
    keycap_solids = []
    for k in keys:
        with BuildPart() as sp:
            with BuildSketch(Location((k["x_mm"], k["y_mm"], z_pcb_top), (0, 0, k["angle_deg"]))):
                Rectangle(13.8, 13.8)
            extrude(amount=cs["switch_plate_gap"] + cs["top_plate"] + 4.0)
        switch_solids.append(sp.part)

        cap_w = 19.05 * k["u"] - 1.05
        with BuildPart() as kp:
            with BuildSketch(Location((k["x_mm"], k["y_mm"], z_plate_top + 1.0), (0, 0, k["angle_deg"]))):
                Rectangle(cap_w, 18.0)
            extrude(amount=9.5)
        keycap_solids.append(kp.part)

        with BuildPart() as pinp:
            with BuildSketch(
                Location((k["x_mm"], k["y_mm"], z_pcb_0 - solder_pin_h - max_flex), (0, 0, k["angle_deg"]))
            ):
                Rectangle(10.0, 10.0)
            extrude(amount=solder_pin_h)
        pin_solids_flexed.append(pinp.part)

    switches_compound = Compound(children=switch_solids)
    keycaps_compound = Compound(children=keycap_solids)
    flexed_pins_compound = Compound(children=pin_solids_flexed)

    # Pro Micro (U1, 8.5 mm tall above PCB) + Logo LED (D68) + Reset SW (SW68 on bottom)
    with BuildPart() as p_u1:
        with BuildSketch(Location((u1["x_mm"], u1["y_mm"], z_pcb_top))):
            Rectangle(u1["width_mm"], u1["height_mm"])
        extrude(amount=cs["pro_micro_height"])
    u1_solid = p_u1.part

    with BuildPart() as p_d68:
        with BuildSketch(Location((d68["x_mm"], d68["y_mm"], z_pcb_top))):
            Rectangle(d68["width_mm"], d68["height_mm"])
        extrude(amount=2.5)
    d68_solid = p_d68.part

    with BuildPart() as p_sw68:
        with BuildSketch(Location((sw68["x_mm"], sw68["y_mm"], z_pcb_0 - 2.5))):
            Rectangle(sw68["width_mm"], sw68["height_mm"])
        extrude(amount=2.5)
    sw68_solid = p_sw68.part

    # USB-C cable overmold clearance test volume (12.0 x 7.0 mm passing through rear cutout)
    with BuildPart() as p_usb_plug:
        with BuildSketch(Location((u1_x, y_max - wall_margin / 2.0, usb_z_bot + 1.0))):
            Rectangle(12.0, wall_margin + 8.0)
        extrude(amount=7.0)
    usb_plug_clearance = p_usb_plug.part

    # ------------------------------------------------------------------
    # 6. Tier-2 OpenCASCADE 3D B-Rep Boolean Interference Verification
    # ------------------------------------------------------------------
    print("[build123d] Running Tier-2 3D B-Rep boolean interference checks (v2 gasket + 5 deg tilt)...")
    assert_zero_interference("top_case", top_solid, "bottom_case", bottom_solid)
    assert_zero_interference("switch_plate", plate_solid, "bottom_case", bottom_solid)
    assert_zero_interference("switch_plate", plate_solid, "top_case", top_solid)
    assert_zero_interference("pcb", pcb_solid, "bottom_case", bottom_solid)
    assert_zero_interference("pcb", pcb_solid, "top_case", top_solid)
    assert_zero_interference("pcb", pcb_solid, "switch_plate", plate_solid)
    assert_zero_interference("pcb", pcb_solid, "all_gaskets", all_gaskets)
    assert_zero_interference("flexed_solder_pins", flexed_pins_compound, "bottom_case", bottom_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "bottom_case", bottom_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "top_case", top_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "switch_plate", plate_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "m3_inserts", m3_inserts_compound)
    assert_zero_interference("65_switches", switches_compound, "switch_plate", plate_solid)
    assert_zero_interference("65_switches", switches_compound, "top_case", top_solid)
    assert_zero_interference("65_keycaps", keycaps_compound, "top_case", top_solid)
    assert_zero_interference("pro_micro_U1", u1_solid, "switch_plate", plate_solid)
    assert_zero_interference("pro_micro_U1", u1_solid, "top_case", top_solid)
    assert_zero_interference("pro_micro_U1", u1_solid, "65_switches", switches_compound)
    assert_zero_interference("logo_led_D68", d68_solid, "switch_plate", plate_solid)
    assert_zero_interference("logo_led_D68", d68_solid, "top_case", top_solid)
    assert_zero_interference("reset_sw_SW68", sw68_solid, "bottom_case", bottom_solid)
    assert_zero_interference("usb_plug_clearance", usb_plug_clearance, "bottom_case", bottom_solid)
    assert_zero_interference("usb_plug_clearance", usb_plug_clearance, "top_case", top_solid)

    # ------------------------------------------------------------------
    # 7. Export Print-Ready 3D Files (STL/STEP/GLB) & Separate Plate Files (DXF/SVG/STEP)
    # ------------------------------------------------------------------
    # Orient bottom_case flat on print bed (desk plane -> Z = 0)
    bottom_print = bottom_solid.moved(desk_frame.inverse())

    # Orient top_case upside-down flat on print bed (z_case_top -> Z = 0) for support-free FDM printing
    top_print = top_solid.moved(Location((0, 0, z_case_top), (180, 0, 0)))

    # Orient full assembly sitting flat on the desk (5 deg ergonomic tilt!)
    full_assembly_local = Compound(
        children=[
            bottom_solid,
            lower_gaskets,
            pcb_solid,
            u1_solid,
            d68_solid,
            sw68_solid,
            switches_compound,
            plate_solid,
            upper_gaskets,
            top_solid,
        ]
    )
    full_assembly_desk = full_assembly_local.moved(desk_frame.inverse())

    export_step(bottom_print, str(OUT_DIR / "bottom_case.step"))
    export_stl(bottom_print, str(OUT_DIR / "bottom_case_print.stl"))

    export_step(top_print, str(OUT_DIR / "top_case.step"))
    export_stl(top_print, str(OUT_DIR / "top_case_print.stl"))

    export_step(plate_solid, str(OUT_DIR / "switch_plate.step"))
    export_stl(plate_solid, str(OUT_DIR / "switch_plate.stl"))
    export_sketch_dxf(sk_plate.sketch, OUT_DIR / "switch_plate.dxf")
    export_sketch_svg(sk_plate.sketch, OUT_DIR / "switch_plate.svg")

    export_step(full_assembly_desk, str(OUT_DIR / "full_assembly.step"))
    export_stl(full_assembly_desk, str(OUT_DIR / "full_assembly.stl"))
    export_gltf(full_assembly_desk, str(OUT_DIR / "full_assembly.glb"), binary=True)

    bb_desk = full_assembly_desk.bounding_box()
    bb_bot = bottom_print.bounding_box()
    bb_top = top_print.bounding_box()
    print(
        f"[build123d] Exported v2 print-ready CAD to {OUT_DIR.relative_to(ROOT)}/\n"
        f"            assembled (5 deg desk): {bb_desk.size.X:.2f} x {bb_desk.size.Y:.2f} x {bb_desk.size.Z:.2f} mm\n"
        f"            bottom_case_print.stl : {bb_bot.size.X:.2f} x {bb_bot.size.Y:.2f} x {bb_bot.size.Z:.2f} mm (Z_min={bb_bot.min.Z:.3f})\n"
        f"            top_case_print.stl    : {bb_top.size.X:.2f} x {bb_top.size.Y:.2f} x {bb_top.size.Z:.2f} mm (Z_min={bb_top.min.Z:.3f})"
    )


if __name__ == "__main__":
    main()
