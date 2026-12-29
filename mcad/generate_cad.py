"""
Parametric MCAD generator & Tier-2 3D interference verifier for dboard_alice15 ver.5 and ver.6:
  - XIAO nRF52840 PCBA + USB-C + 1S thin LiPo (381634)
  - Ultra-slim one-piece 3D-printed top_case & bottom_case (5 deg tilt, M3 heat-set inserts)
  - Gasket mount (9 tabs for ver.5, 6 per half for ver.6, 3.0 mm -> 2.0 mm compressed)
  - Separate 1.5 mm switch_plate (65 MX cutouts + 5 2U stabilizers + open RF antenna keepout notch)
  - Rear USB-C port cutout + left-edge power slide switch (K1) finger recess

Consumes ONLY the Lean 4 formally verified specification:
    spec/dboard_alice15.verified.json or spec/v6-{left,right}.verified.json
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

from build123d import (
    Axis,
    Box,
    BuildLine,
    BuildPart,
    BuildSketch,
    Circle,
    Color,
    Compound,
    Cone,
    ExportDXF,
    ExportSVG,
    Face,
    Location,
    Locations,
    Mode,
    Plane,
    Polyline,
    Rectangle,
    RectangleRounded,
    Sphere,
    export_gltf,
    export_step,
    export_stl,
    extrude,
    fillet,
    import_step,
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
STAB_LINK_H_MM = 6.0
M3_CLEARANCE_DIA_MM = 3.4
M3_COUNTERBORE_DIA_MM = 6.2
M3_INSERT_DEPTH_MM = 5.5
GASKET_POCKET_CLEARANCE_MM = 0.5
KEYCAP_BEZEL_MARGIN_MM = 0.80  # Crisp 0.80 mm radial clearance around every keycap


@dataclass(frozen=True)
class K1Access:
    """Board-local PCM12SMTR geometry, Littelfuse PCM Series p.2 (2025-03-14)."""

    body_x: float
    y: float
    pcb_z: float
    flex: float
    finger_drop: float

    BODY_DEPTH = 2.6
    BODY_WIDTH = 6.7
    BODY_HEIGHT = 1.4
    LEVER_LENGTH = 1.5
    LEVER_WIDTH = 1.3
    LEVER_HEIGHT = 0.8
    LEVER_TOP = 1.2
    THROW = 1.5
    # Design probe, not anthropometric limits. Allow the pad to engage the tip
    # and slide with its centre offset to either side of the actuator.
    RADIUS = 9.0
    ENGAGEMENT = 0.30
    PUSH_OFFSET = 0.75
    THROAT_WIDTH = 16.0
    THROAT_HEIGHT = 14.0
    THROAT_RADIUS = 3.0
    STRAIGHT_DEPTH = 1.5

    @property
    def tip_x(self):
        return self.body_x - self.BODY_DEPTH / 2 - self.LEVER_LENGTH

    @property
    def lever_z(self):
        return self.pcb_z + self.LEVER_TOP - self.LEVER_HEIGHT / 2

    def lever(self, position, drop):
        # Small bevels on the tip follow the footprint's F.Fab outline.
        x, w = self.tip_x, self.LEVER_WIDTH / 2
        with BuildPart() as actuator:
            with BuildSketch():
                with BuildLine():
                    Polyline((x, -w + 0.2), (x + 0.2, -w), (x + self.LEVER_LENGTH, -w),
                             (x + self.LEVER_LENGTH, w), (x + 0.2, w), (x, w - 0.2), close=True)
                make_face()
            extrude(amount=self.LEVER_HEIGHT)
        return actuator.part.moved(Location((0, self.y + position, self.lever_z - self.LEVER_HEIGHT / 2 - drop)))

    def lever_sweep(self):
        return Box(self.LEVER_LENGTH, self.LEVER_WIDTH + self.THROW, self.LEVER_HEIGHT + self.flex).moved(
            Location((self.tip_x + self.LEVER_LENGTH / 2, self.y, self.lever_z - self.flex / 2))
        )

    def assembly_model(self):
        # Draw the nominal housing and lever in POS.2. Keep the larger
        # component envelope from the spec for collision checks.
        body = Box(self.BODY_DEPTH, self.BODY_WIDTH, self.BODY_HEIGHT).moved(
            Location((self.body_x, self.y, self.pcb_z + self.BODY_HEIGHT / 2))
        )
        return body + self.lever(-self.THROW / 2, 0)

    def rounded_access(self, end_x, width, height, radius):
        # A filleted box is the exact sweep of a sphere over a smaller box.
        # Start far outside the left wall so the outer end never clips the approach.
        length = 4 * radius
        blank = Box(length, width, height)
        return fillet(blank.edges(), radius).moved(
            Location((end_x - length / 2, self.y, self.pcb_z - self.finger_drop - self.flex / 2))
        )

    def recess(self, pcb_left, width, height):
        # The spherical mouth alone meets the cavity at a knife edge. Open
        # a straight throat from the inner floor (Z=0) through both halves.
        radius = 9.5
        mouth = self.rounded_access(pcb_left, width, height, radius)
        with (
            BuildSketch(Plane.YZ.offset(pcb_left)) as throat,
            Locations((self.y, self.THROAT_HEIGHT / 2)),
        ):
            RectangleRounded(self.THROAT_WIDTH, self.THROAT_HEIGHT, self.THROAT_RADIUS)
        return mouth + extrude(throat.sketch, amount=-radius)

    def verify_inner_rim(self, bottom, top, inner_x, split_z, ceiling_z):
        """Compare each finished wall to a straight, independently filleted opening."""
        depth = self.STRAIGHT_DEPTH
        x = inner_x - depth / 2
        blank = Box(depth, self.THROAT_WIDTH, self.THROAT_HEIGHT)
        gauge = fillet(blank.edges().filter_by(Axis.X), self.THROAT_RADIUS).moved(
            Location((x, self.y, self.THROAT_HEIGHT / 2))
        )
        # Include 1 mm of material on either side without reaching the gasket pockets.
        for name, shell, low, high in (("bottom", bottom, 0, split_z), ("top", top, split_z, ceiling_z)):
            band = Box(depth, self.THROAT_WIDTH + 2, high - low).moved(
                Location((x, self.y, (low + high) / 2))
            )
            expected = band - gauge
            actual = band & shell
            if (expected - actual).volume > 1e-4 or (actual - expected).volume > 1e-4:
                raise AssertionError(f"K1 {name} case: incorrect inner rim profile")

    def finger_sweep(self):
        return self.rounded_access(
            self.tip_x + self.ENGAGEMENT,
            2 * self.RADIUS + self.THROW + 2 * self.PUSH_OFFSET,
            2 * self.RADIUS + self.flex,
            self.RADIUS,
        )

    def verify_contact(self):
        # Keep the finger on the driving side throughout each stroke. Checking
        # both stops also covers the intermediate rigid translations along Y.
        for drop in (0, self.flex):
            for stop in (-self.THROW / 2, self.THROW / 2):
                lever = self.lever(stop, drop)
                # Require the flat face rather than relying on grip at the bevel.
                negative, positive = lever.faces().filter_by(Axis.Y).sort_by(Axis.Y)
                for sign, face in ((-1, negative), (1, positive)):
                    center_y = self.y + stop + sign * self.PUSH_OFFSET
                    center_x = self.tip_x + self.ENGAGEMENT - self.RADIUS
                    center_z = self.pcb_z - self.finger_drop - drop
                    finger = Sphere(self.RADIUS).moved(Location((center_x, center_y, center_z)))
                    if (
                        sign * (center_y - face.center().Y) <= 0
                        or (finger & lever).volume <= 1e-3
                        or (face & finger).area <= 1e-6
                    ):
                        raise AssertionError(
                            f"K1 cannot engage the {sign:+d}Y push face at stop={stop}, drop={drop} mm"
                        )


def edge_frame(outline: list[tuple[float, float]], edge_idx: int, t: float):
    """Return (x, y, outward_nx, outward_ny, edge_angle_deg) along CCW polygon edge."""
    n = len(outline)
    x1, y1 = outline[edge_idx]
    x2, y2 = outline[(edge_idx + 1) % n]
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    nx, ny = dy / length, -dx / length
    px = x1 + t * dx
    py = y1 + t * dy
    ang_deg = math.degrees(math.atan2(dy, dx))
    return px, py, nx, ny, ang_deg


def battery_lead_gauge(edge, battery, connector, pcb_bottom, pcb_top):
    """Continuous clearance envelope for two leads and the mated end of J2.

    This checks space for a 3.5 × 2 mm bundle, not its minimum bend radius.
    The 7.2 × 5 × 5 mm plug projection is a fit assumption for cable selection.
    """
    wx, wy, nx, ny, angle = edge
    if nx > 0:
        # J2 still faces the front. Reflect only the cable path, entering
        # from BAT1's right side around the right-hand sloping edge.
        return battery_lead_gauge(
            (-wx, wy, -nx, ny, 180 - angle),
            dict(battery, x_mm=-battery["x_mm"]),
            dict(connector, x_mm=-connector["x_mm"]),
            pcb_bottom, pcb_top,
        ).mirror(Plane.YZ)
    x, y = wx + 2 * nx, wy + 2 * ny
    start = battery["x_mm"] - battery["width_mm"] / 2
    end = connector["x_mm"]
    mouth = connector["y_mm"] - connector["height_mm"] / 2
    turn_x, turn_y = end - 9, mouth - 6.75
    low, high = pcb_bottom - 1.9, pcb_top + 1.75
    if abs(y - battery["y_mm"]) + 1.75 > battery["height_mm"] / 2:
        raise AssertionError("Battery lead misses BAT1's left edge")
    with BuildPart() as route:
        # Exit BAT1 to the left. Wrap around the sloping edge, then turn
        # under the plate and approach the plug from the front of the board.
        with Locations(((start + x) / 2, y, low)):
            Box(start - x, 3.5, 2)
        with Locations(Location((x, y, (low + high) / 2), (0, 0, angle))):
            Box(3.5, 2, high - low + 2)
        with Locations(((turn_x + x) / 2, y, high)):
            Box(turn_x - x, 3.5, 2)
        with Locations((turn_x, (turn_y + y) / 2, high)):
            Box(3.5, y - turn_y + 3.5, 2)
        with Locations(((turn_x + end) / 2, turn_y, high)):
            Box(end - turn_x + 3.5, 3.5, 2)
        with Locations((end, mouth - 2.5, pcb_top + 2.8)):
            Box(7.2, 5, 5)
    if len(route.part.solids()) != 1:
        raise AssertionError("Discontinuous wire path from BAT1 to J2")
    return route.part


def compute_gasket_tabs(outline: list[tuple[float, float]]) -> list[tuple[float, float, float, float, float]]:
    """9 tabs, with the three rear supports flanking the raised electronics bay."""
    placements = [
        (0, 0.58),  # Left side, below the K1 recess
        (1, 0.28),  # Bottom-left outer
        (1, 0.74),  # Bottom-left inner
        (3, 0.26),  # Bottom-right inner
        (3, 0.72),  # Bottom-right outer
        (4, 0.50),  # Right center
        (5, 0.40),  # Rear right
        (5, 0.82),  # Rear, right of USB-C
        (9, 0.51),  # Rear left-center (clear of the USB-C opening)
    ]
    return [edge_frame(outline, ei, t) for ei, t in placements]


def compute_m3_screw_positions(
    outline: list[tuple[float, float]], offset_mm: float
) -> list[tuple[float, float]]:
    """10 M3 heat-set insert screw locations (clear of gasket tabs, USB-C, and left-edge K1 switch)."""
    placements = [
        (0, 0.04),  # Left top corner (y=127.5, well above K1)
        (0, 0.88),  # Left bottom corner
        (1, 0.51),  # Bottom-left mid
        (2, 0.50),  # Bottom-center V-apex
        (3, 0.49),  # Bottom-right mid
        (4, 0.14),  # Right lower
        (4, 0.86),  # Right upper
        (5, 0.12),  # Rear far-right
        (5, 0.61),  # Rear right-mid
        (9, 0.18),  # Rear left-mid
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


def make_pcb_face(corners: list[dict]) -> Face:
    """Fillet only the PCB. Keep the original intersections for the plate and case."""
    points = [(p["x_mm"], p["y_mm"]) for p in corners]
    face = make_board_face(points).faces()[0]
    for radius in sorted({p["pcb_radius_mm"] for p in corners}):
        # Each operation replaces vertices. Locate the remaining ones by position.
        vertices = {(round(v.X, 6), round(v.Y, 6)): v for v in face.vertices()}
        selected = [
            vertices[p["x_mm"], p["y_mm"]] for p in corners if p["pcb_radius_mm"] == radius
        ]
        face = face.fillet_2d(radius, selected)
    return face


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
    print(f"  [3D OK] {name_a:26s} ∩ {name_b:20s} = {vol:.6f} mm^3")


def verify_plate_slots(plate, keys, z_mid, thickness):
    """Check both clearance and retention on the finished plate."""
    # Build one solid gauge, including the links, independently of nested sketch locations.
    gauge = Box(MX_CUTOUT_MM, MX_CUTOUT_MM, thickness)
    gauge += Box(2 * STAB_OFFSET_MM, STAB_LINK_H_MM, thickness)
    for dx in (-STAB_OFFSET_MM, STAB_OFFSET_MM):
        gauge += Box(STAB_SLOT_W_MM, STAB_SLOT_H_MM, thickness).moved(Location((dx, 0, 0)))

    gauges = []
    for key in keys:
        if key["stabilizer"]:
            loc = Location((key["x_mm"], key["y_mm"], z_mid), (0, 0, key["angle_deg"]))
            gauges.append(gauge.moved(loc))
    assert_zero_interference("stabilizer_slots", Compound(children=gauges), "switch_plate", plate)

    # Each pair of slots joins its MX hole, with no other enclosed openings.
    top = plate.faces().sort_by(Axis.Z)[-1]
    faces = (Face(wire) for wire in top.inner_wires())
    holes = [(face.center(), face.area) for face in faces]
    if len(holes) != len(keys):
        raise AssertionError("Expected exactly one enclosed cutout per switch")
    # An oversized opening clears the gauge but can remove the MX retaining edges.
    gauge_area = gauge.volume / thickness
    for key in keys:
        center = (key["x_mm"], key["y_mm"], z_mid + thickness / 2)
        area = gauge_area if key["stabilizer"] else MX_CUTOUT_MM ** 2
        if not any(math.dist(pos, center) < 1e-4 and abs(size - area) < 1e-4 for pos, size in holes):
            raise AssertionError(f"{key['ref']}: incorrect plate opening center or area")


def export_sketch_dxf(sketch, path: Path) -> None:
    exporter = ExportDXF(version="R2010")
    exporter.add_shape(sketch)
    exporter.write(str(path))


def export_sketch_svg(sketch, path: Path) -> None:
    exporter = ExportSVG(scale=1.0)
    exporter.add_shape(sketch)
    exporter.write(str(path))


# Edge indices follow Split.outline in Spec.lean, counter-clockwise.
# Each half has six supports and seven screws. Keep both K1 recesses on
# left-facing edges, clear of the rear battery cable and USB-C connector.
SPLIT_MOUNTS = {
    "left": {
        "tabs": [(0, .63), (1, .25), (1, .76), (3, .30), (3, .72), (6, .59)],
        "screws": [(0, .04), (0, .88), (1, .51), (3, .06), (3, .52), (3, .91), (6, .20)],
        "wire": 5,
    },
    "right": {
        "tabs": [(1, .26), (1, .74), (2, .51), (3, .48), (6, .27), (6, .81)],
        "screws": [(1, .50), (2, .12), (2, .88), (3, .81), (6, .08), (6, .43), (6, .95)],
        "wire": 4,
    },
}


def preview_caps(keys, plate_top):
    """Schematic keycaps for the paired view only. Fit checks use full travel envelopes."""
    blanks, caps = {}, []
    for key in keys:
        units, ref = key["u"], key["ref"]
        if units not in blanks:
            with BuildPart() as blank:
                with BuildSketch():
                    RectangleRounded(19.05 * units - 1.05, 18, 1.45)
                extrude(amount=9.5, taper=8)
                fillet(blank.faces().sort_by(Axis.Z)[-1].edges(), radius=0.8)
                with BuildSketch():
                    Rectangle(14.5, 14.5)
                extrude(amount=4, mode=Mode.SUBTRACT)
            blanks[units] = blank.part
        cap = blanks[units].moved(Location(
            (key["x_mm"], key["y_mm"], plate_top + 1), (0, 0, key["angle_deg"])
        ))
        cap.label = ref
        if ref in ("SW5", "SW6"):
            cap.color = Color(0.15, 0.62, 0.6)
        elif ref in ("SW23", "SW64"):
            cap.color = Color(1, 0.69, 0.28)
        elif ref == "SW60":
            cap.color = Color(0.50, 0.59, 0.58)
        elif units > 1 or ref in ("SW47", "SW57", "SW63"):
            cap.color = Color(0.77, 0.81, 0.82)
        else:
            cap.color = Color(0.96, 0.95, 0.90)
        caps.append(cap)
    return Compound(children=caps, label="Keycaps")


def generate(spec, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    hand = spec.get("hand")
    outline = [(p["x_mm"], p["y_mm"]) for p in spec["board_outline"]]
    keys = spec["keys"]
    comps = {c["ref"]: c for c in spec["components"]}
    u1, j2, k1 = (comps[r] for r in ("U1", "J2", "K1"))
    rf = spec["rf_keepout_mm"]
    cs = spec["case_spec_mm"]

    wall_margin = cs["wall_margin"]              # 9.0 mm
    pcb_clearance = cs["pcb_clearance"]          # 0.8 mm
    tab_protrusion = cs["gasket_tab_protrusion"] # 4.8 mm
    tab_width = cs["gasket_tab_width"]           # 18.0 mm
    gasket_comp = cs["gasket_compressed"]        # 2.0 mm
    m3_insert_dia = cs["m3_insert_hole_dia"]     # 4.2 mm
    m3_offset = cs["m3_insert_radius_from_board"]
    tilt_deg = cs["typing_tilt_deg"]             # 5 deg
    usb_w = cs["usb_cutout_width"]               # 14.0 mm
    usb_h = cs["usb_cutout_height"]              # 8.0 mm
    pwr_w = cs["pwr_sw_cutout_width"]
    pwr_h = cs["pwr_sw_cutout_height"]
    max_flex = cs["gasket_max_travel"]

    # Board-local Z coordinates (z = 0.0 is internal floor of bottom_case)
    z_floor_0 = 0.0
    z_pcb_0 = cs["under_pcb_cavity"]                # 6.0 mm
    z_pcb_top = z_pcb_0 + cs["pcb_thickness"]       # 7.6 mm
    z_plate_0 = z_pcb_top + cs["switch_plate_gap"]  # 11.1 mm (parting seam!)
    z_plate_top = z_plate_0 + cs["top_plate"]       # 12.6 mm
    z_case_top = z_plate_top + cs["top_bezel_above_plate"]  # 18.6 mm (ultra-slim!)
    z_elec_ceiling = z_case_top - cs["electronics_deck"]    # 16.6 mm

    plate_face = make_board_face(outline)
    pcb_face = make_pcb_face(spec["board_outline"])
    outer_face = make_offset_face(outline, wall_margin, fillet_r=CORNER_FILLET_MM)
    cavity_face = make_offset_face(outline, pcb_clearance, fillet_r=1.0)
    cavity = cavity_face.faces()[0]
    gap = pcb_face.outer_wire().distance_to(cavity.outer_wire())
    if not cavity.is_inside(pcb_face.vertices()[0]) or gap < pcb_clearance - 1e-6:
        raise AssertionError(f"Rounded PCB outside cavity or below {pcb_clearance} mm clearance")
    print(f"[PCB] Minimum clearance to case cavity: {gap:.3f} mm")
    # MJF 2.5 mm structural shell inner boundary (keeps >= 2.5 mm outer wall, > 3x MJF 0.8 mm min)
    shell_inner_face = make_offset_face(outline, wall_margin - 2.5, fillet_r=max(1.5, CORNER_FILLET_MM - 2.5))

    if hand:
        mounts = SPLIT_MOUNTS[hand]
        tabs = [edge_frame(outline, i, t) for i, t in mounts["tabs"]]
        screws = []
        for i, t in mounts["screws"]:
            x, y, nx, ny, _ = edge_frame(outline, i, t)
            screws.append((x + nx * m3_offset, y + ny * m3_offset))
    else:
        tabs = compute_gasket_tabs(outline)
        screws = compute_m3_screw_positions(outline, m3_offset)

    obbox = outer_face.bounding_box()
    y_min, y_max = obbox.min.Y, obbox.max.Y
    x_min, x_max = obbox.min.X, obbox.max.X
    cx_mid, cy_mid = (x_min + x_max) / 2.0, (y_min + y_max) / 2.0

    # ------------------------------------------------------------------
    # 1. Separate 1.5 mm switch plate, stabilizers, gasket tabs and open antenna notch
    # ------------------------------------------------------------------
    with BuildSketch() as sk_plate:
        insert(plate_face)
        for px, py, nx, ny, ang in tabs:
            depth = tab_protrusion + 1.0
            shift = (tab_protrusion - 1.0) / 2.0
            with Locations(Location((px + shift * nx, py + shift * ny), ang)):
                Rectangle(tab_width, depth, mode=Mode.ADD)
        for k in keys:
            loc = Location((k["x_mm"], k["y_mm"]), k["angle_deg"])
            with Locations(loc):
                Rectangle(MX_CUTOUT_MM, MX_CUTOUT_MM, mode=Mode.SUBTRACT)
                if k["stabilizer"]:
                    # The enclosing Locations already applies the key position and angle.
                    with Locations((-STAB_OFFSET_MM, 0), (STAB_OFFSET_MM, 0)):
                        Rectangle(STAB_SLOT_W_MM, STAB_SLOT_H_MM, mode=Mode.SUBTRACT)
                    Rectangle(STAB_OFFSET_MM * 2.0, STAB_LINK_H_MM, mode=Mode.SUBTRACT)

        # Open edge notches for K1, the XIAO with its antenna, and the
        # JST housing and lead. Keep the 1.75 mm HC595s below solid plate.
        # Extend the antenna notch to the inner edge instead of leaving
        # a narrow, unsupported aluminium finger next to the USB module.
        usb_left = x_min if hand == "right" else u1["x_mm"] - 10.6
        usb_right = x_max if hand == "left" else u1["x_mm"] + 10.6
        plug_left, plug_right = (5.6, 12.6) if hand == "right" else (12.6, 5.6)
        # The inner-edge switch is close to Y (SW9). Stop the notch
        # above the PCM12 body and its tabs to preserve the retaining web.
        reach, rear = (3.0, 7.0) if hand == "right" else (4.4, 11.5)
        for x0, x1, low, high in [
            (x_min, k1["x_mm"] + reach, k1["y_mm"] - 7.5, k1["y_mm"] + rear),
            (usb_left, usb_right, rf["y_mm"] - 3.7, y_max),
            (j2["x_mm"] - plug_left, j2["x_mm"] + plug_right, j2["y_mm"] - 11, y_max),
        ]:
            with Locations(Location(((x0 + x1) / 2, (low + high) / 2), 0)):
                Rectangle(x1 - x0, high - low, mode=Mode.SUBTRACT)

    with BuildPart() as part_plate:
        extrude(sk_plate.sketch, amount=cs["top_plate"])
    plate_solid = part_plate.part.locate(Location((0, 0, z_plate_0)))

    # ------------------------------------------------------------------
    # 2. Compressed PORON / Silicone Gasket Strips (2.0 mm compressed)
    # ------------------------------------------------------------------
    gasket_solids_lower = []
    gasket_solids_upper = []
    gasket_len = tab_width - 2.0
    gasket_depth = tab_protrusion - pcb_clearance - 0.5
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

    # A build123d solid can only have one parent. Export the very same
    # compound used for collision checks, without reparenting the strips.
    all_gaskets = Compound(children=gasket_solids_lower + gasket_solids_upper, label="Gaskets")

    # ------------------------------------------------------------------
    # 3. One-Piece 3D-Printed Bottom Case (5 deg wedge + gasket pockets + USB-C + K1 + M3)
    # ------------------------------------------------------------------
    wedge_extra_z = (y_max - y_min) * math.tan(math.radians(tilt_deg)) + cs["bottom_floor_min"] + 10.0
    with BuildPart() as bp_raw:
        with BuildSketch(Location((0, 0, -wedge_extra_z))):
            insert(outer_face)
        extrude(amount=wedge_extra_z + z_plate_0)

    desk_frame = Location((cx_mid, y_min, -cs["bottom_floor_min"]), (-tilt_deg, 0, 0))
    above_desk_halfspace = Box(600, 400, 200).locate(desk_frame * Location((0, 150, 100)))
    bottom_solid = bp_raw.part & above_desk_halfspace

    # Subtract internal PCB + LiPo cavity (z = 0.0 .. z_plate_0)
    with BuildPart() as p_cav:
        with BuildSketch(Location((0, 0, z_floor_0))):
            insert(cavity_face)
        extrude(amount=z_plate_0 - z_floor_0 + 1.0)
    bottom_solid = bottom_solid - p_cav.part

    # Hollow out both the thick 5-deg solid wedge (below z = 0.0) AND the unused 8.2 mm solid wall interior
    # (z = z_desk + floor .. z = 7.1 mm, leaving full 2.5 mm outer shell, 2.5 mm uniform bottom floor,
    # 2.0 mm solid top mating flange + gasket shelves, solid M3 bosses, port reinforcement,
    # and 2.2 mm anti-warp floor ribs). Fully open upward into internal cavity -> 0 trapped MJF powder!
    rib_w = 2.2
    with BuildSketch() as sk_wedge_relief:
        insert(shell_inner_face)
        # Keep all M3 screw bosses solid (R=4.5 mm around Ø6.2 mm counterbore)
        for sx, sy in screws:
            with Locations(Location((sx, sy), 0)):
                Circle(4.5, mode=Mode.SUBTRACT)
        # Keep USB-C (onboard XIAO U1 rear edge) & left power switch cutout surrounds solid
        with Locations(Location((comps["U1"]["x_mm"], y_max - wall_margin / 2.0), 0)):
            Rectangle(usb_w + 5.0, wall_margin + 2.0, mode=Mode.SUBTRACT)
        with Locations(Location((x_min + wall_margin / 2.0, comps["K1"]["y_mm"]), 0)):
            Rectangle(wall_margin + 2.0, pwr_w + 5.0, mode=Mode.SUBTRACT)
        # Longitudinal spine rib + 4 transverse anti-warp ribs across the floor
        with Locations(Location((cx_mid, cy_mid), 0)):
            Rectangle(x_max - x_min + 10.0, rib_w, mode=Mode.SUBTRACT)
        for rx in ((cx_mid - 40, cx_mid + 40) if hand else (15.0, 95.0, 175.0, 255.0)):
            with Locations(Location((rx, cy_mid), 0)):
                Rectangle(rib_w, y_max - y_min + 10.0, mode=Mode.SUBTRACT)
    with BuildPart() as p_wedge_raw:
        with BuildSketch(Location((0, 0, -wedge_extra_z))):
            insert(sk_wedge_relief.sketch)
        extrude(amount=wedge_extra_z + z_floor_0 + 0.2)
    inner_floor_halfspace = Box(600, 400, 200).locate(
        desk_frame * Location((0, 150, 100 + cs["bottom_floor_min"]))
    )
    wedge_relief_solid = p_wedge_raw.part & inner_floor_halfspace
    bottom_solid = bottom_solid - wedge_relief_solid

    # Hollow out the thick perimeter wall band between z = 0.0 and z = 7.1 mm (2.0 mm below gasket shelf z = 9.1)
    # preserving 2.5 mm outer shell, all M3 bosses, and port cutout walls (no cavity_face sliver).
    with BuildSketch() as sk_wall_relief:
        insert(shell_inner_face)
        for sx, sy in screws:
            with Locations(Location((sx, sy), 0)):
                Circle(4.5, mode=Mode.SUBTRACT)
        with Locations(Location((comps["U1"]["x_mm"], y_max - wall_margin / 2.0), 0)):
            Rectangle(usb_w + 5.0, wall_margin + 2.0, mode=Mode.SUBTRACT)
        with Locations(Location((x_min + wall_margin / 2.0, comps["K1"]["y_mm"]), 0)):
            Rectangle(wall_margin + 2.0, pwr_w + 5.0, mode=Mode.SUBTRACT)
    with BuildPart() as p_wall_relief:
        with BuildSketch(Location((0, 0, z_floor_0))):
            insert(sk_wall_relief.sketch)
        extrude(amount=(z_plate_0 - gasket_comp - 2.0) - z_floor_0)
    bottom_solid = bottom_solid - p_wall_relief.part

    # Subtract lower gasket pockets
    gasket_pockets = []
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
        gasket_pockets.append(gp.part)

    # Align the rear USB-C opening and both plug checks with the XIAO centre from the spec.
    usb_z_bot = z_pcb_top - 2.0   # 5.6 mm .. 14.6 mm (clears rest 7.4..13.8 and flexed 5.9..12.3 mm!)
    with BuildPart() as p_usb_cut:
        with BuildSketch(Location((u1["x_mm"], y_max - wall_margin / 2.0, usb_z_bot))):
            Rectangle(usb_w, wall_margin + 6.0)
        extrude(amount=usb_h + 1.0)   # 9.0 mm tall (5.6 .. 14.6 mm) -> clears both rest and -1.5 mm flexed plug!
    bottom_solid = bottom_solid - p_usb_cut.part

    # K1: round mouth narrowing towards the PCB. Keep the complete deck above it.
    if (k1["lcsc"], k1["angle_deg"], k1["side"]) != ("C221841", 0, "top"):
        raise ValueError("Update the K1 actuator model for this switch or orientation")
    access = K1Access(k1["x_mm"], k1["y_mm"], z_pcb_top, max_flex, cs["pwr_sw_finger_below_pcb"])
    pcb_left = min(x for x, _ in outline)
    pwr_cut = access.recess(pcb_left, pwr_w, pwr_h)
    if pwr_cut.bounding_box().max.Z > z_elec_ceiling or pcb_left - access.tip_x < access.ENGAGEMENT + 0.4:
        raise AssertionError("K1 needs more deck or PCB edge clearance")
    print(f"[K1] tip X={access.tip_x:.2f}, beyond PCB={pcb_left - access.tip_x:.2f}, "
          f"below outer face={access.tip_x - x_min:.2f} mm")
    bottom_solid = bottom_solid - pwr_cut

    # Feed the two battery wires around the sloping PCB edge to J2.
    # The normal 0.8 mm board-to-wall gap would pinch the leads.
    wire_edge = edge_frame(outline, SPLIT_MOUNTS[hand]["wire"] if hand else 8, 0.5)
    wx, wy, nx, ny, angle = wire_edge
    wire_channel = Box(8, 6, 15).moved(
        Location((wx + 1.5 * nx, wy + 1.5 * ny, 8.5), (0, 0, angle))
    )
    bottom_solid = bottom_solid - wire_channel

    # M3 through-holes + bottom counterbores + 45 deg FDM support-free transition cones
    cb_top_z = 4.0
    cb_cone_h = (M3_COUNTERBORE_DIA_MM - M3_CLEARANCE_DIA_MM) / 2.0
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
    # 4. One-Piece 3D-Printed Top Case (keycap-hugging fitted bezel + ultra-slim 7.5 mm, support-free!)
    # ------------------------------------------------------------------
    # Build fitted top deck face: outer_face minus all keycaps expanded by KEYCAP_BEZEL_MARGIN_MM.
    # Taking the single largest connected face fills the central Alice V-valley, Esc framing,
    # spacebar/arrow corner blockers, and rear electronics deck while discarding tiny floating islands.
    with BuildSketch() as sk_top_deck_raw:
        insert(outer_face)
        for k in keys:
            cap_w = 19.05 * k["u"] - 1.05 + 2.0 * KEYCAP_BEZEL_MARGIN_MM
            cap_h = 18.0 + 2.0 * KEYCAP_BEZEL_MARGIN_MM
            with Locations(Location((k["x_mm"], k["y_mm"]), k["angle_deg"])):
                Rectangle(cap_w, cap_h, mode=Mode.SUBTRACT)
    fitted_top_deck_face = max(sk_top_deck_raw.faces(), key=lambda f: f.area)

    # Top deck (z = z_elec_ceiling .. z_case_top, 2.0 mm thick, prints flat on bed at Z = 0!)
    with BuildPart() as p_top_deck:
        extrude(fitted_top_deck_face, amount=cs["electronics_deck"])
    top_deck_solid = p_top_deck.part.locate(Location((0, 0, z_elec_ceiling)))

    # Lower perimeter rim walls (z = z_plate_0 .. z_elec_ceiling):
    # Optimized 2.5 mm outer shell + solid Ø9.0 mm M3 insert bosses + solid gasket pocket frames + port surrounds!
    with BuildSketch() as sk_top_rim:
        insert(outer_face)
        insert(shell_inner_face, mode=Mode.SUBTRACT)
        for sx, sy in screws:
            with Locations(Location((sx, sy), 0)):
                Circle(4.0, mode=Mode.ADD)
        for px, py, nx, ny, ang in tabs:
            p_depth = tab_protrusion + GASKET_POCKET_CLEARANCE_MM + 1.0
            p_shift = (tab_protrusion + GASKET_POCKET_CLEARANCE_MM - 1.0) / 2.0
            with Locations(Location((px + p_shift * nx, py + p_shift * ny), ang)):
                Rectangle(tab_width + 2.0 * GASKET_POCKET_CLEARANCE_MM + 4.0, p_depth + 2.0, mode=Mode.ADD)
        with Locations(Location((u1["x_mm"], y_max - wall_margin / 2.0), 0)):
            Rectangle(usb_w + 5.0, wall_margin + 2.0, mode=Mode.ADD)
        with Locations(Location((x_min + wall_margin / 2.0, comps["K1"]["y_mm"]), 0)):
            Rectangle(wall_margin + 2.0, pwr_w + 5.0, mode=Mode.ADD)
        # Clip strictly inside [outer_face \ cavity_face] in 2D before extruding
        insert(outer_face, mode=Mode.INTERSECT)
        insert(cavity_face, mode=Mode.SUBTRACT)
    with BuildPart() as p_top_rim:
        extrude(sk_top_rim.sketch, amount=z_elec_ceiling - z_plate_0)
    top_rim_solid = p_top_rim.part.locate(Location((0, 0, z_plate_0)))

    top_solid = top_deck_solid + top_rim_solid

    # Upper Gasket + Plate Tab pockets
    upper_pocket_h = cs["top_plate"] + gasket_comp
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
        gasket_pockets.append(ugp.part)

    # Upper portions of rear USB-C & left power switch cutouts
    top_solid = top_solid - p_usb_cut.part - pwr_cut

    # M3 brass heat-set insert blind bores (Ø4.2 mm × 5.5 mm upward from z_plate_0 -> 2.0 mm top wall!)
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

    top_solid = top_solid - wire_channel

    # ------------------------------------------------------------------
    # 5. PCB + Onboard PCBA Components + Thin LiPo + RF Keepout + Switches + Keycaps
    # ------------------------------------------------------------------
    with BuildPart() as part_pcb:
        extrude(pcb_face, amount=cs["pcb_thickness"])
    pcb_solid = part_pcb.part.locate(Location((0, 0, z_pcb_0)))

    solder_pin_h = 3.3
    pin_solids_flexed, switch_solids, keycap_solids, keycap_margin_solids = [], [], [], []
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

        # Sweep the cap through 4 mm of switch travel and full gasket flex.
        # This conservative envelope only tests the bezel, not the interior of a hollow cap.
        drop = 4.0 + max_flex
        with BuildPart() as kpm:
            with BuildSketch(Location((k["x_mm"], k["y_mm"], z_plate_top + 1.0 - drop), (0, 0, k["angle_deg"]))):
                Rectangle(cap_w + 1.0, 19.0)
            extrude(amount=9.5 + drop)
        keycap_margin_solids.append(kpm.part)

        with BuildPart() as pinp:
            with BuildSketch(
                Location((k["x_mm"], k["y_mm"], z_pcb_0 - solder_pin_h - max_flex), (0, 0, k["angle_deg"]))
            ):
                Rectangle(10.0, 10.0)
            extrude(amount=solder_pin_h)
        pin_solids_flexed.append(pinp.part)

    switches_compound = Compound(children=switch_solids)
    keycaps_compound = Compound(children=keycap_solids)
    keycaps_shifted_compound = Compound(children=keycap_margin_solids)
    flexed_pins_compound = Compound(children=pin_solids_flexed)

    # Seeed Studio XIAO nRF52840 (5.0 mm tall), 74HC595D (1.75 mm), Power SW K1 (2.0 mm), JST-PH J2 (5.6 mm)
    with BuildPart() as p_u1:
        with BuildSketch(Location((u1["x_mm"], u1["y_mm"], z_pcb_top))):
            Rectangle(u1["width_mm"], u1["height_mm"])
        extrude(amount=5.0)
    u1_solid = p_u1.part

    shift_chips = {}
    for ref in (("U2",) if hand else ("U2", "U3")):
        chip = comps[ref]
        shift_chips[ref] = Box(chip["width_mm"], chip["height_mm"], 1.75).moved(
            Location((chip["x_mm"], chip["y_mm"], z_pcb_top + 0.875))
        )

    with BuildPart() as p_k1:
        with BuildSketch(Location((k1["x_mm"], k1["y_mm"], z_pcb_top))):
            Rectangle(k1["width_mm"], k1["height_mm"])
        extrude(amount=2.0)
    k1_solid = p_k1.part

    # Top-side JST-PH 2P battery connector J2 (5.6 mm tall)
    with BuildPart() as p_j2:
        with BuildSketch(Location((j2["x_mm"], j2["y_mm"], z_pcb_top))):
            Rectangle(j2["width_mm"], j2["height_mm"])
        extrude(amount=5.6)
    j2_solid = p_j2.part

    bat1 = comps["BAT1"]
    lipo_h = cs["lipo_thickness"]
    with BuildPart() as p_bat:
        with BuildSketch(Location((bat1["x_mm"], bat1["y_mm"], z_pcb_0 - lipo_h))):
            Rectangle(bat1["width_mm"], bat1["height_mm"])
        extrude(amount=lipo_h)
    bat1_solid = p_bat.part

    with BuildPart() as p_bat_flex:
        with BuildSketch(Location((bat1["x_mm"], bat1["y_mm"], z_pcb_0 - lipo_h - max_flex))):
            Rectangle(bat1["width_mm"], bat1["height_mm"])
        extrude(amount=lipo_h)
    bat1_flexed_solid = p_bat_flex.part

    # RF Antenna Keep-Out 3D column (verifies NO metallic switch plate, NO LiPo, NO switches enter!)
    with BuildPart() as p_rf_col:
        with BuildSketch(Location((rf["x_mm"], rf["y_mm"], z_floor_0 + 0.5))):
            Rectangle(rf["width_mm"], rf["height_mm"])
        extrude(amount=z_elec_ceiling - z_floor_0 - 1.0)
    rf_keepout_column = p_rf_col.part

    # USB-C plug clearance envelopes anchored to true XIAO USB-C centerline (z_pcb_top + 3.0 = 10.6 mm)
    # Checked at BOTH rest (7.4..13.8 mm) AND max downward gasket flex (-1.5 mm -> 5.9..12.3 mm)!
    usb_center_z = z_pcb_top + 3.0
    with BuildPart() as p_usb_plug:
        with BuildSketch(Location((u1["x_mm"], y_max - wall_margin / 2.0, usb_center_z - 3.2))):
            Rectangle(12.0, wall_margin + 8.0)
        extrude(amount=6.4)
    usb_plug_clearance = p_usb_plug.part

    with BuildPart() as p_usb_plug_flex:
        with BuildSketch(Location((u1["x_mm"], y_max - wall_margin / 2.0, usb_center_z - 3.2 - max_flex))):
            Rectangle(12.0, wall_margin + 8.0)
        extrude(amount=6.4)
    usb_plug_flexed = p_usb_plug_flex.part

    pwr_sw_access = access.finger_sweep()
    lever_sweep = access.lever_sweep()
    access.verify_contact()

    # ------------------------------------------------------------------
    # 6. Tier-2 OpenCASCADE 3D B-Rep Boolean Interference Verification
    # ------------------------------------------------------------------
    # The finished case must retain the full deck thickness over the electronics.
    if (top_deck_solid - top_solid).volume > 1e-3:
        raise AssertionError("Unexpected opening or recess in the top deck")

    # Verify single-connected solid integrity.
    for sname, ssolid in (("top_case", top_solid), ("bottom_case", bottom_solid), ("switch_plate", plate_solid)):
        n_solids = len(ssolid.solids())
        assert n_solids == 1, f"{sname} split into {n_solids} disconnected solids (floating island detected)!"

    print(f"[build123d] Checking {spec['version']} {hand or ''} ({len(keys)} keys)...")
    assert_zero_interference("top_case", top_solid, "bottom_case", bottom_solid)
    assert_zero_interference("switch_plate", plate_solid, "bottom_case", bottom_solid)
    assert_zero_interference("switch_plate", plate_solid, "top_case", top_solid)
    assert_zero_interference("pcb", pcb_solid, "bottom_case", bottom_solid)
    assert_zero_interference("pcb", pcb_solid, "top_case", top_solid)
    assert_zero_interference("pcb", pcb_solid, "switch_plate", plate_solid)
    assert_zero_interference("pcb", pcb_solid, "all_gaskets", all_gaskets)
    assert_zero_interference("flexed_solder_pins", flexed_pins_compound, "bottom_case", bottom_solid)
    assert_zero_interference("flexed_lipo_BAT1", bat1_flexed_solid, "bottom_case", bottom_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "bottom_case", bottom_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "top_case", top_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "switch_plate", plate_solid)
    assert_zero_interference("all_gaskets", all_gaskets, "m3_inserts", m3_inserts_compound)
    # Probe both faces of every strip. Merely avoiding a collision does
    # not ensure the plate tabs and the two case shelves support the strips.
    if len(all_gaskets.solids()) != 2 * len(tabs):
        raise AssertionError("Missing gasket in assembly")
    depth = 0.1
    contact = depth * gasket_len * gasket_depth * len(tabs)
    for dz, case in ((depth, top_solid), (-depth, bottom_solid)):
        probe = all_gaskets.moved(Location((0, 0, dz)))
        for support in (plate_solid, case):
            overlap = probe & support
            if not overlap or abs(overlap.volume - contact) > 1e-3:
                raise AssertionError("Incomplete support under a gasket")
    assert_zero_interference("switches", switches_compound, "switch_plate", plate_solid)
    verify_plate_slots(plate_solid, keys, (z_plate_0 + z_plate_top) / 2, cs["top_plate"])
    if hand:
        plate_top = plate_solid.faces().sort_by(Axis.Z)[-1]
        web = min(w.distance_to(plate_top.outer_wire()) for w in plate_top.inner_wires())
        if web < 2.4 - 1e-6:
            raise AssertionError(f"Split plate opening is only {web:.3f} mm from a notch")
        print(f"[plate] {hand} minimum switch opening to outer edge: {web:.3f} mm")
        assert_zero_interference("K1", k1_solid, "plate", plate_solid)
        assert_zero_interference("flexed pins", flexed_pins_compound, "flexed LiPo", bat1_flexed_solid)
    assert_zero_interference("switches", switches_compound, "top_case", top_solid)
    assert_zero_interference("keycaps", keycaps_compound, "top_case", top_solid)
    assert_zero_interference("caps_travel_plus_0.5mm", keycaps_shifted_compound, "top_case", top_solid)
    leads = battery_lead_gauge(wire_edge, bat1, j2, z_pcb_0, z_pcb_top)
    for name, solid in (("pcb", pcb_solid), ("switch_plate", plate_solid),
                        ("switches", switches_compound), ("bottom_case", bottom_solid),
                        ("top_case", top_solid)):
        assert_zero_interference("battery_leads", leads, name, solid)
    flexed_leads = leads.moved(Location((0, 0, -max_flex)))
    assert_zero_interference("flexed_battery_leads", flexed_leads, "bottom_case", bottom_solid)
    assert_zero_interference("flexed_battery_leads", flexed_leads, "top_case", top_solid)
    assert_zero_interference("xiao_U1", u1_solid, "switch_plate", plate_solid)
    assert_zero_interference("xiao_U1", u1_solid, "top_case", top_solid)
    for ref, chip_solid in shift_chips.items():
        assert_zero_interference(ref, chip_solid, "switch_plate", plate_solid)
        assert_zero_interference(ref, chip_solid, "top_case", top_solid)
        assert_zero_interference(ref, chip_solid, "battery_leads", leads)
    assert_zero_interference("pwr_sw_K1", k1_solid, "top_case", top_solid)
    assert_zero_interference("jst_ph_J2", j2_solid, "switch_plate", plate_solid)
    assert_zero_interference("jst_ph_J2", j2_solid, "top_case", top_solid)
    assert_zero_interference("rf_antenna_keepout_3d", rf_keepout_column, "switch_plate", plate_solid)
    assert_zero_interference("rf_antenna_keepout_3d", rf_keepout_column, "lipo_BAT1", bat1_solid)
    assert_zero_interference("rf_antenna_keepout_3d", rf_keepout_column, "switches", switches_compound)
    assert_zero_interference("usb_plug_clearance", usb_plug_clearance, "bottom_case", bottom_solid)
    assert_zero_interference("usb_plug_clearance", usb_plug_clearance, "top_case", top_solid)
    assert_zero_interference("usb_plug_flexed", usb_plug_flexed, "bottom_case", bottom_solid)
    assert_zero_interference("usb_plug_flexed", usb_plug_flexed, "top_case", top_solid)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "bottom_case", bottom_solid)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "top_case", top_solid)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "m3_inserts", m3_inserts_compound)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "pcb", pcb_solid)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "switch_plate", plate_solid)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "all_gaskets", all_gaskets)
    assert_zero_interference("pwr_sw_access", pwr_sw_access, "K1_body", k1_solid)
    assert_zero_interference("K1_lever_sweep", lever_sweep, "bottom_case", bottom_solid)
    assert_zero_interference("K1_lever_sweep", lever_sweep, "top_case", top_solid)
    access.verify_inner_rim(bottom_solid, top_solid, pcb_left - pcb_clearance, z_plate_0, z_elec_ceiling)
    web = min(pwr_cut.distance_to(pocket) for pocket in gasket_pockets)
    bottom_gap = pwr_sw_access.distance_to(bottom_solid)
    top_gap = pwr_sw_access.distance_to(top_solid)
    print(f"[K1] Ø{2 * access.RADIUS:g} mm finger clearance: bottom={bottom_gap:.3f}, "
          f"top={top_gap:.3f} mm, gasket pocket web={web:.3f} mm")
    if min(bottom_gap, top_gap) < 0.35 or web < 1.2:
        raise AssertionError("Insufficient K1 finger clearance or gasket pocket wall thickness")

    # ------------------------------------------------------------------
    # 7. Export Print-Ready 3D Files (STL/STEP/GLB) & Separate Plate Files (DXF/SVG/STEP)
    # ------------------------------------------------------------------
    bottom_print = bottom_solid.moved(desk_frame.inverse())
    # Exact half-turn keeps shared STL vertices on the bed at the same Z.
    top_print = top_solid.moved(Plane(origin=(0, 0, z_case_top), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location)

    if hand:
        top_solid.color = bottom_solid.color = Color(0.16, 0.21, 0.23)
        pcb_solid.color = Color(0.09, 0.33, 0.26)
    full_assembly_local = Compound(
        children=[
            bottom_solid,
            all_gaskets,
            bat1_solid,
            pcb_solid,
            u1_solid,
            *shift_chips.values(),
            j2_solid,
            access.assembly_model(),
            switches_compound,
            plate_solid,
            top_solid,
        ]
    )
    full_assembly_desk = full_assembly_local.moved(desk_frame.inverse())

    export_step(bottom_print, str(out_dir / "bottom_case.step"))
    export_stl(bottom_print, str(out_dir / "bottom_case_print.stl"))
    export_step(top_print, str(out_dir / "top_case.step"))
    export_stl(top_print, str(out_dir / "top_case_print.stl"))
    # Keep the installed deck in place and bring only its SVG copy onto the XY plane.
    top_outer_deck_faces = [
        f.moved(Location((0, 0, -z_case_top)))
        for f in top_solid.faces() if abs(f.center().Z - z_case_top) < 0.05
    ]
    export_sketch_svg(Compound(children=top_outer_deck_faces), out_dir / "top_case_deck.svg")

    export_step(plate_solid, str(out_dir / "switch_plate.step"))
    export_stl(plate_solid, str(out_dir / "switch_plate.stl"))
    export_sketch_dxf(sk_plate.sketch, out_dir / "switch_plate.dxf")
    export_sketch_svg(sk_plate.sketch, out_dir / "switch_plate.svg")

    export_step(full_assembly_desk, str(out_dir / "full_assembly.step"))
    export_stl(full_assembly_desk, str(out_dir / "full_assembly.stl"))
    export_gltf(full_assembly_desk, str(out_dir / "full_assembly.glb"), binary=True)

    print(f"[build123d] Case volumes: top={top_solid.volume / 1000:.2f}, bottom={bottom_solid.volume / 1000:.2f} cm³")
    bb_desk = full_assembly_desk.bounding_box()
    bb_bot = bottom_print.bounding_box()
    bb_top = top_print.bounding_box()
    print(
        f"[build123d] Exported MJF slim print-ready CAD to {out_dir.relative_to(ROOT)}/\n"
        f"            assembled (5 deg desk): {bb_desk.size.X:.2f} x {bb_desk.size.Y:.2f} x {bb_desk.size.Z:.2f} mm\n"
        f"            bottom_case_print.stl : {bb_bot.size.X:.2f} x {bb_bot.size.Y:.2f} x {bb_bot.size.Z:.2f} mm (Z_min={bb_bot.min.Z:.3f})\n"
        f"            top_case_print.stl    : {bb_top.size.X:.2f} x {bb_top.size.Y:.2f} x {bb_top.size.Z:.2f} mm (Z_min={bb_top.min.Z:.3f})"
    )

    if not hand:
        return
    # Keep the common CAD reference in the paired assembly, undoing only
    # the individual STEP's centring. Both front edges touch the same desk.
    caps = preview_caps(keys, z_plate_top).moved(desk_frame.inverse())
    half = Compound(children=[full_assembly_desk, caps], label=hand)
    return half.moved(Location((cx_mid + spec["preview_x_mm"], 0, 0)))


def verify_pair_gaskets(saved):
    # STEP gives the assembly and its individual strips the same name
    # with different numeric suffixes. Count the solids of each group once.
    groups = {}
    for half in saved.children:
        hand = half.label.partition("-")[0]
        if hand in groups:
            raise AssertionError(f"Duplicate half in paired STEP: {hand}")
        groups[hand] = [len(c.solids()) for c in half.descendants
                        if c.children and c.label.partition("-")[0] == "Gaskets"]
    expected = {hand: [2 * len(mounts["tabs"])] for hand, mounts in SPLIT_MOUNTS.items()}
    if groups != expected:
        raise AssertionError(f"Incomplete gasket groups in paired STEP: {groups}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", action="store_true", help="Build both ver.6 halves")
    if not parser.parse_args().split:
        generate(json.loads(SPEC_PATH.read_text()), OUT_DIR)
        return
    parts = []
    for hand in ("left", "right"):
        spec = json.loads(SPEC_PATH.with_name(f"v6-{hand}.verified.json").read_text())
        parts.append(generate(spec, OUT_DIR / "v6" / hand))
    gap = parts[1].bounding_box().min.X - parts[0].bounding_box().max.X
    if abs(gap - spec["preview_gap_mm"]) > 0.01:
        raise AssertionError(f"Wrong split spacing: {gap} mm")
    pair = Compound(children=parts)
    pair_path = OUT_DIR / "v6" / "pair.step"
    export_step(pair, str(pair_path))
    # Check the actual assembly tree after serialization. Building a second
    # compound from the strips used to detach them from the exported assembly.
    verify_pair_gaskets(import_step(pair_path))
    export_gltf(pair, str(OUT_DIR / "v6" / "pair.glb"), binary=True)


if __name__ == "__main__":
    main()
