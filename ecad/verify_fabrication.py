"""Read back ver.5 KiCad 9 Gerbers and Excellon holes in the actual upload ZIP."""

import cmath
import math
import warnings
from collections import Counter, defaultdict
from zipfile import ZipFile

from gerbonara import ExcellonFile, GerberFile
from gerbonara import graphic_primitives as gp
from gerbonara.apertures import CircleAperture
from gerbonara.graphic_objects import Arc, Flash, Line, Region
from gerbonara.utils import MM
from verify_footprints import check, child, children, field

LAYERS = {
    "gtl": "F.Cu",
    "gbl": "B.Cu",
    "gts": "F.Mask",
    "gbs": "B.Mask",
    "gto": "F.Silkscreen",
    "gtp": "F.Paste",
    "gm1": "Edge.Cuts",
}


def match_points(label, expected, actual):
    """Match each feature once. Drill output rounds to 1 µm."""
    check(len(expected) == len(actual), f"{label}: expected {len(expected)}, found {len(actual)}")
    pending = list(actual)
    for item in expected:
        for i, candidate in enumerate(pending):
            if (
                len(item) == len(candidate)
                and abs(item[0] - candidate[0]) < 0.001
                and all(abs(a - b) <= 0.000501 for a, b in zip(item, candidate, strict=True))
            ):
                pending.pop(i)
                break
        else:
            raise ValueError(f"{label}: missing or misplaced feature {item}")


def corner_profile(corners):
    """Compare the four corner circles independently of the macro's starting vertex."""
    ordered = sorted(corners, key=lambda p: math.atan2(p[1], p[0]))
    return tuple(value for corner in ordered for value in corner)


def pad_profile(pad, grow=0):
    """Bounds and corner geometry in the Gerber frame (Y up, CCW positive)."""
    _, w, h = child(pad, "size")
    w, h = w + grow, h + grow
    at = child(pad, "at")
    theta = math.radians(at[3] if len(at) > 3 else 0)
    c, s = math.cos(theta), math.sin(theta)
    kind = str(pad[3])
    if kind == "circle":
        return w, h, w / 2
    check(kind in ("rect", "roundrect"), f"Unsupported land: {kind}")
    if kind == "rect":
        return w * abs(c) + h * abs(s), h * abs(c) + w * abs(s)
    # KiCad applies the radius ratio to the expanded solder mask aperture too.
    r = min(w, h) * child(pad, "roundrect_rratio")[1]
    a, b = w / 2 - r, h / 2 - r
    corners = [(c * x - s * y, s * x + c * y, r) for x in (-a, a) for y in (-b, b)]
    return (
        2 * (a * abs(c) + b * abs(s) + r),
        2 * (b * abs(c) + a * abs(s) + r),
        *corner_profile(corners),
    )


def footprint_xy(at, dx, dy):
    """Local KiCad coordinates to the absolute Gerber frame."""
    theta = math.radians(at[3] if len(at) > 3 else 0)
    c, s = math.cos(theta), math.sin(theta)
    return at[1] + c * dx + s * dy, -at[2] + s * dx - c * dy


def board_features(board):
    holes, lands = defaultdict(list), defaultdict(list)
    for fp in children(board, "footprint"):
        at = child(fp, "at")
        for pad in children(fp, "pad"):
            x, y = footprint_xy(at, *child(pad, "at")[1:3])
            npth = str(pad[2]) == "np_thru_hole"
            if children(pad, "drill"):
                _, drill = child(pad, "drill")
                holes["NPTH" if npth else "PTH"].append((x, y, drill))
            profile = pad_profile(pad)
            layers = child(pad, "layers")[1:]
            margins = children(pad, "solder_mask_margin")
            grow = 2 * margins[0][1] if margins else 0
            for side in ("F", "B"):
                if not npth and ("*.Cu" in layers or side + ".Cu" in layers):
                    lands[side + ".Cu"].append((x, y, *profile))
                if "*.Mask" in layers or side + ".Mask" in layers:
                    lands[side + ".Mask"].append((x, y, *pad_profile(pad, grow)))
            if "F.Paste" in layers:
                lands["F.Paste"].append((x, y, *profile))
            check("B.Paste" not in layers, "Unexpected bottom-side paste")
    for via in children(board, "via"):
        _, x, y = child(via, "at")
        holes["PTH"].append((x, -y, child(via, "drill")[1]))
        d = child(via, "size")[1]
        for layer in ("F.Cu", "B.Cu"):
            lands[layer].append((x, -y, d, d, d / 2))
    return holes, lands


def flash_profile(obj):
    (x1, y1), (x2, y2) = obj.bounding_box()
    # The D03 command is the macro origin. A displaced macro can draw elsewhere.
    bounds = ((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)
    primitives = list(obj.to_primitives())
    check(all(p.polarity_dark for p in primitives), "Unexpected cutout in aperture")
    if len(primitives) == 1 and isinstance(primitives[0], gp.Circle):
        return (*bounds, primitives[0].r)
    if len(primitives) == 1 and isinstance(primitives[0], gp.Rectangle):
        return bounds
    corners = [(p.x - obj.x, p.y - obj.y, p.r) for p in primitives if isinstance(p, gp.Circle)]
    check(len(corners) == 4 and len(primitives) == 9, "Unexpected KiCad rounded rectangle")
    return (*bounds, *corner_profile(corners))


def check_lines(board, layer, objects):
    tag = "gr_line" if layer == "Edge.Cuts" else "segment"
    expected = Counter()
    for line in children(board, tag):
        if field(line, "layer") == layer:
            a, b = child(line, "start"), child(line, "end")
            width = child(child(line, "stroke") if tag == "gr_line" else line, "width")[1]
            expected[(frozenset(((a[1], -a[2]), (b[1], -b[2]))), width)] += 1
    actual = Counter(
        (frozenset(((obj.x1, obj.y1), (obj.x2, obj.y2))), obj.aperture.diameter)
        for obj in objects
        if isinstance(obj, Line)
    )
    check(actual == expected, f"{layer}: geometry or line widths differ from PCB")


def marker_arcs(board):
    """KiCad 9 plots each test-point ring and the pin-1 dot as two clockwise halves."""
    for fp in children(board, "footprint"):
        for circle in children(fp, "fp_circle"):
            if field(circle, "layer") != "F.SilkS":
                continue
            center = child(circle, "center")[1:]
            x, y = footprint_xy(child(fp, "at"), *center)
            radius = math.dist(center, child(circle, "end")[1:])
            width = child(child(circle, "stroke"), "width")[1]
            if field(circle, "fill") == "yes":
                # Stroke a circle at half the outer radius to cover the whole disc.
                width = radius + width / 2
                radius = width / 2
            for r in (radius, -radius):
                yield (x + r, y, x, y - r, x - r, y, width)


def check_arcs(board, layer, objects):
    """Compare KiCad's three points to Gerber's directed sweep, including its bulge."""
    silk = layer == "F.Silkscreen"
    graphics = silk or layer == "Edge.Cuts"
    expected = []
    for arc in children(board, "gr_arc" if graphics else "arc"):
        if field(arc, "layer") != ("F.SilkS" if silk else layer):
            continue
        a, m, b = (child(arc, tag) for tag in ("start", "mid", "end"))
        width = child(child(arc, "stroke") if graphics else arc, "width")[1]
        expected.append((a[1], -a[2], m[1], -m[2], b[1], -b[2], width))

    actual = []
    for obj in objects:
        if not isinstance(obj, Arc) or not obj.polarity_dark:
            continue
        check(
            isinstance(obj.aperture, CircleAperture) and not obj.aperture.hole_dia,
            f"{layer}: expected a solid circular aperture for arcs",
        )
        center = complex(*obj.center)
        radius = complex(*obj.p1) - center
        check(
            abs(abs(radius) - abs(complex(*obj.p2) - center)) < 0.000002,
            f"{layer}: inconsistent arc radii",
        )
        half_angle = obj.sweep_angle() * (-0.5 if obj.clockwise else 0.5)
        mid = center + radius * cmath.exp(1j * half_angle)
        actual.append((*obj.p1, mid.real, mid.imag, *obj.p2, obj.aperture.diameter))
    count = len(expected)
    if silk:
        expected.extend(marker_arcs(board))
    match_points(f"{layer}: arcs", expected, actual)
    return count


def check_legend_strokes(board, objects):
    """Check that each centred label has ink, independently of the decorative arcs."""
    strokes = defaultdict(list)
    for obj in objects:
        if isinstance(obj, Line) and obj.polarity_dark and isinstance(obj.aperture, CircleAperture):
            midpoint = complex(obj.x1 + obj.x2, obj.y1 + obj.y2) / 2
            strokes[obj.aperture.diameter].append(midpoint)

    def check_label(name, item, x, y):
        # Gerbers contain strokes, not strings. Look within one character height
        # of the anchor, using the text's own pen width to exclude part outlines.
        font = child(child(item, "effects"), "font")
        height = child(font, "size")[2]
        width = child(font, "thickness")[1]
        center = complex(x, y)
        check(
            any(abs(p - center) <= height for p in strokes[width]),
            f"F.Silkscreen: missing strokes for {name} at ({x:.3f}, {y:.3f})",
        )

    for fp in children(board, "footprint"):
        ref = next(p for p in children(fp, "property") if p[1] == "Reference")
        check_label(ref[2], ref, *footprint_xy(child(fp, "at"), *child(ref, "at")[1:3]))
    for text in children(board, "gr_text"):
        if field(text, "layer") == "F.SilkS":
            x, y = child(text, "at")[1:3]
            check_label(text[1], text, x, -y)


def check_pours(board, layer, objects):
    expected = Counter(
        tuple((pt[1], -pt[2]) for pt in children(child(poly, "pts"), "xy"))
        for zone in children(board, "zone")
        for poly in children(zone, "filled_polygon")
        if field(poly, "layer") == layer
    )
    actual = Counter()
    for region in (o for o in objects if isinstance(o, Region)):
        # KiCad's filled polygons contain straight edges. Vertices alone cannot
        # distinguish a segment from an arc between the same two coordinates.
        check(
            region.outline[0] == region.outline[-1] and not any(region.arc_centers),
            f"{layer}: expected a closed polygon with straight edges",
        )
        actual[tuple(region.outline[:-1])] += 1
    check(expected and actual == expected, f"{layer}: copper pour differs from PCB")


def check_fabrication(archive, board, tmp):
    holes, lands = board_features(board)
    counts = {}
    arcs = {}
    with ZipFile(archive) as z:
        check(len(z.namelist()) == len(LAYERS) + 2 and z.testzip() is None, "Bad ZIP contents")
        for ext, layer in LAYERS.items():
            (name,) = [p for p in z.namelist() if p.endswith("." + ext)]
            path = tmp / ("check." + ext)
            data = z.read(name)
            path.write_bytes(data)
            check(data.rstrip().endswith(b"M02*"), f"Incomplete Gerber: {name}")
            header = data.splitlines()[:16]
            if layer == "Edge.Cuts":
                function = "Profile,NP"
            else:
                face, kind = layer.split(".")
                roles = {
                    "Cu": "Copper,L1" if face == "F" else "Copper,L2",
                    "Mask": "Soldermask",
                    "Paste": "Paste",
                    "Silkscreen": "Legend",
                }
                function = roles[kind] + (",Top" if face == "F" else ",Bot")
                polarity = "Negative" if kind == "Mask" else "Positive"
                check(
                    f"G04 #@! TF.FilePolarity,{polarity}*".encode() in header,
                    f"Wrong polarity: {name}",
                )
            check(f"G04 #@! TF.FileFunction,{function}*".encode() in header, f"Wrong layer: {name}")
            objects = GerberFile.open(path).objects
            check(objects and all(o.unit == MM for o in objects), f"{layer}: empty or wrong units")
            if layer.endswith(".Cu") or layer in ("F.Silkscreen", "Edge.Cuts"):
                arcs[layer] = check_arcs(board, layer, objects)
            if layer.endswith(".Silkscreen"):
                check_legend_strokes(board, objects)
                continue
            check(all(o.polarity_dark for o in objects), f"{layer}: unexpected clear primitives")
            flashes = [flash_profile(o) for o in objects if isinstance(o, Flash)]
            match_points(layer, lands[layer], flashes)
            if flashes:
                counts[layer] = len(flashes)
            if layer.endswith(".Cu") or layer == "Edge.Cuts":
                check_lines(board, layer, objects)
            if layer.endswith(".Cu"):
                check(
                    all(isinstance(o, (Flash, Line, Arc, Region)) for o in objects),
                    f"Unexpected {layer} primitive",
                )
                check_pours(board, layer, objects)
            else:
                expected_type = (Line, Arc) if layer == "Edge.Cuts" else Flash
                check(
                    all(isinstance(o, expected_type) for o in objects),
                    f"Unexpected {layer} primitive",
                )

        for kind, expected in holes.items():
            (name,) = [p for p in z.namelist() if p.endswith(f"-{kind}.drl")]
            path = tmp / f"{kind}.drl"
            path.write_bytes(z.read(name))
            data = path.read_text()
            plating = "Plated" if kind == "PTH" else "NonPlated"
            check(
                f"TF.FileFunction,{plating},1,2,{kind}" in data
                and "METRIC" in data
                and "G90" in data
                and "G91" not in data
                and data.strip().endswith("M30"),
                f"Invalid {kind} drill file",
            )
            with warnings.catch_warnings():
                # KiCad writes absolute mode just after the Excellon header.
                warnings.filterwarnings(
                    "ignore",
                    '.*"G90": G90 header statement found after end of header',
                    SyntaxWarning,
                )
                drills = ExcellonFile.open(path).objects
            check(
                all(isinstance(o, Flash) and o.unit == MM for o in drills),
                f"Unexpected {kind} format",
            )
            match_points(kind, expected, [(o.x, o.y, o.aperture.diameter) for o in drills])
    return {
        "holes": {k: len(v) for k, v in holes.items()},
        "drills_mm": {
            k: dict(sorted(Counter(f"{d:.3f}" for _, _, d in v).items())) for k, v in holes.items()
        },
        "flashes": counts,
        "tracks": len(children(board, "segment")) + len(children(board, "arc")),
        "arcs": arcs,
        "vias": len(children(board, "via")),
        "outline_segments": sum(
            field(e, "layer") == "Edge.Cuts" for e in children(board, "gr_line")
        ),
    }
