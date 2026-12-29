"""Read back ver.4 KiCad 9 Gerbers and Excellon holes in the actual upload ZIP."""

import math
import warnings
from collections import Counter, defaultdict
from zipfile import ZipFile

from gerbonara import ExcellonFile, GerberFile
from gerbonara.graphic_objects import Flash, Line, Region
from gerbonara.utils import MM
from verify_footprints import check, child, children, field

LAYERS = {
    "gtl": "F.Cu",
    "gbl": "B.Cu",
    "gts": "F.Mask",
    "gbs": "B.Mask",
    "gto": "F.Silkscreen",
    "gbo": "B.Silkscreen",
    "gtp": "F.Paste",
    "gm1": "Edge.Cuts",
}


def match_points(label, expected, actual):
    """One-to-one match of centres and dimensions. Drill output rounds to 1 µm."""
    check(len(expected) == len(actual), f"{label}: expected {len(expected)}, found {len(actual)}")
    pending = list(actual)
    for item in expected:
        for i, candidate in enumerate(pending):
            if abs(item[0] - candidate[0]) < 0.001 and all(
                abs(a - b) < 0.001 for a, b in zip(item, candidate, strict=True)
            ):
                pending.pop(i)
                break
        else:
            raise ValueError(f"{label}: missing or misplaced feature {item}")


def pad_extent(pad):
    """Axis-aligned bounds of a rotated rectangular, rounded or circular land."""
    _, w, h = child(pad, "size")
    at = child(pad, "at")
    theta = math.radians(at[3] if len(at) > 3 else 0)
    c, s = abs(math.cos(theta)), abs(math.sin(theta))
    kind = str(pad[3])
    if kind == "circle":
        return w, h
    check(kind in ("rect", "roundrect"), f"Unsupported land: {kind}")
    diameter = 2 * min(w, h) * child(pad, "roundrect_rratio")[1] if kind == "roundrect" else 0
    return (
        (w - diameter) * c + (h - diameter) * s + diameter,
        (w - diameter) * s + (h - diameter) * c + diameter,
    )


def board_features(board):
    holes, lands = defaultdict(list), defaultdict(list)
    for fp in children(board, "footprint"):
        at = child(fp, "at")
        theta = math.radians(at[3] if len(at) > 3 else 0)
        c, s = math.cos(theta), math.sin(theta)
        for pad in children(fp, "pad"):
            dx, dy = child(pad, "at")[1:3]
            x, y = at[1] + c * dx + s * dy, -at[2] + s * dx - c * dy
            npth = str(pad[2]) == "np_thru_hole"
            if children(pad, "drill"):
                _, drill = child(pad, "drill")
                holes["NPTH" if npth else "PTH"].append((x, y, drill))
            w, h = pad_extent(pad)
            layers = child(pad, "layers")[1:]
            margins = children(pad, "solder_mask_margin")
            grow = 2 * margins[0][1] if margins else 0
            for side in ("F", "B"):
                if not npth and ("*.Cu" in layers or side + ".Cu" in layers):
                    lands[side + ".Cu"].append((x, y, w, h))
                if "*.Mask" in layers or side + ".Mask" in layers:
                    lands[side + ".Mask"].append((x, y, w + grow, h + grow))
            if "F.Paste" in layers:
                lands["F.Paste"].append((x, y, w, h))
            check("B.Paste" not in layers, "Unexpected bottom-side paste")
    for via in children(board, "via"):
        _, x, y = child(via, "at")
        holes["PTH"].append((x, -y, child(via, "drill")[1]))
        d = child(via, "size")[1]
        for layer in ("F.Cu", "B.Cu"):
            lands[layer].append((x, -y, d, d))
    return holes, lands


def flash_bounds(obj):
    (x1, y1), (x2, y2) = obj.bounding_box()
    return obj.x, obj.y, x2 - x1, y2 - y1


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


def check_pours(board, layer, objects):
    expected = Counter(
        tuple((pt[1], -pt[2]) for pt in children(child(poly, "pts"), "xy"))
        for zone in children(board, "zone")
        for poly in children(zone, "filled_polygon")
        if field(poly, "layer") == layer
    )
    actual = Counter(tuple(o.outline[:-1]) for o in objects if isinstance(o, Region))
    check(expected and actual == expected, f"{layer}: copper pour differs from PCB")


def check_fabrication(archive, board, tmp):
    holes, lands = board_features(board)
    counts = {}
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
            if layer.endswith(".Silkscreen"):
                check(any(o.polarity_dark for o in objects), f"{layer}: missing silkscreen")
                continue
            check(all(o.polarity_dark for o in objects), f"{layer}: unexpected clear primitives")
            flashes = [flash_bounds(o) for o in objects if isinstance(o, Flash)]
            match_points(layer, lands[layer], flashes)
            if flashes:
                counts[layer] = len(flashes)
            if layer.endswith(".Cu") or layer == "Edge.Cuts":
                check_lines(board, layer, objects)
            if layer.endswith(".Cu"):
                check(
                    all(isinstance(o, (Flash, Line, Region)) for o in objects),
                    f"Unexpected {layer} primitive",
                )
                check_pours(board, layer, objects)
            else:
                expected_type = Line if layer == "Edge.Cuts" else Flash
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
        "tracks": len(children(board, "segment")),
        "vias": len(children(board, "via")),
        "outline_segments": sum(
            field(e, "layer") == "Edge.Cuts" for e in children(board, "gr_line")
        ),
    }
