"""Measure the solids against the brief, and test every pair of parts for collisions.

Sizes are read back from the geometry by shooting lines through it, not copied from params.py.
"""

import math
from itertools import combinations

from build123d import Box, Edge, Part, Plane, Pos, import_step, section

from .params import ENCODER, EVA, FAN, FILTER, M3_SCREW, PERF
from .parts import LAYOUT, cylinder, ring, split_screw_centres

FACE_SEAL_COMPRESSED_MM = 2.0
FACE_SEAL_R_IN_MM = 71.0
TOUCH_MM3 = 0.5
# Modelled from typical datasheet sizes, so a hit is a warning to measure, not a build failure.
ASSUMED = {"encoder_shaft"}


def solid_along(part: Part, start: tuple, direction: tuple, length: float = 400.0) -> list[tuple[float, float]]:
    """Intervals, as distances from start, in which the line is inside the part."""
    end = tuple(s + d * length for s, d in zip(start, direction))
    hit = Edge.make_line(start, end) & part
    if not hit:
        return []
    edges = hit.edges() if hasattr(hit, "edges") else hit
    dist = lambda v: math.dist(start, (v.X, v.Y, v.Z))
    return sorted(tuple(sorted((dist(e @ 0), dist(e @ 1)))) for e in edges)


def gap_at(part: Part, point: tuple, direction: tuple) -> float:
    """Width of the empty space around a point, measured both ways to the first wall."""
    fwd = solid_along(part, point, direction)
    back = solid_along(part, point, tuple(-d for d in direction))
    return fwd[0][0] + back[0][0]


def wall_at(part: Part, start: tuple, direction: tuple, index: int = 0) -> float:
    a, b = solid_along(part, start, direction)[index]
    return b - a


def size_checks(p: dict[str, Part]) -> list[dict]:
    """p holds head, lid, base (cup floor at z=0) and knob (bottom at z=0)."""
    L, rows = LAYOUT, []
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

    def row(part: str, what: str, expected: float, measured: float, tol: float = 0.05) -> None:
        rows.append({"part": part, "what": what, "brief": expected, "measured": round(measured, 2),
                     "ok": abs(expected - measured) <= tol})

    h, l, b, k = p["head"], p["lid"], p["base"], p["knob"]
    bb = h.bounding_box().size
    row("Head", "outside diameter", 224, bb.X)
    row("Head", "height", 50, bb.Z)
    row("Head", "outer wall", 2.4, solid_along(h, (0, 0, 8), Y)[-1][1] - solid_along(h, (0, 0, 8), Y)[-1][0])
    floor = solid_along(h, (0, 90, -5), Z)[0]
    row("Head", "floor underside, z", 15, floor[0] - 5)
    row("Head", "floor top, z", 19, floor[1] - 5)
    row("Head", "fan opening diameter", 134, gap_at(h, (0, 0, 17), X))
    row("Head", "skirt inside diameter", 204, gap_at(h, (0, 0, 8), X))
    row("Head", "skirt wall", 2.4, wall_at(h, (0, 0, 8), X))
    row("Head", "fan pocket, inside", 140.6, gap_at(h, (0, 0, 40), X))
    row("Head", "pocket wall", 2.0, wall_at(h, (0, 0, 40), Y))
    row("Head", "space above the fan", 4, h.bounding_box().max.Z - (floor[1] - 5) - FAN.thickness_mm)
    corner = [o for o in floor_openings(h) if o["d"] < 10]
    c = max(o["x"] for o in corner)
    row("Head", "fan screw square", 124.5, c - min(o["x"] for o in corner))
    row("Head", "fan screw hole diameter", 5.4, gap_at(h, (c, c, 18.2), X))
    row("Head", "fan screw head recess", 2.5, solid_along(h, (c + 4, c, 10), Z)[0][0] - 5)
    row("Head", "perfboard standoff height", 6, solid_along(h, (-87.8, 26 + 3.5, 10), Z)[0][1] - 9)
    row("Head", "perfboard insert hole diameter", 4.2, gap_at(h, (-87.8, 26, 22), Y))
    row("Head", "perfboard insert hole depth", 5.5, 25 - (solid_along(h, (-87.8, -26, 10), Z)[0][1] + 10))
    row("Head", "lid boss insert hole at (75.8, 62)", 4.2, gap_at(h, (75.8, 62, 47), Y))
    row("Head", "DC jack hole diameter", 8.2, gap_at(h, (0, 110.8, 34.5), Z))
    row("Head", "vent slot width", 2.5, gap_at(h, (110.8, 0, 34.5), Y))
    row("Head", "vent slot height", 14, gap_at(h, (110.8, 0, 34.5), Z))

    bb = l.bounding_box().size
    row("Lid", "outside diameter", 224, bb.X)
    row("Lid", "plate thickness", 3, wall_at(l, (0, 0, 40), Z))
    row("Lid", "lip depth", 2, wall_at(l, (0, 108.7, 40), Z) - 3)
    lip = solid_along(l, (0, 0, 49), Y)[-1][1]
    wall_in = solid_along(h, (0, 0, 48.5), Y)[-1][0]
    row("Lid", "lip clearance to the head wall", 0.3, wall_in - lip)
    # Along y, clear of the spokes: hub, then slot, bar, slot, bar...
    grille = solid_along(l, (0, 0, 51.5), Y)
    row("Lid", "grille bar", 1.8, grille[1][1] - grille[1][0])
    row("Lid", "grille slot", 4.5, grille[1][0] - grille[0][1])
    row("Lid", "OLED window, width", 23, gap_at(l, (-15, -87.9, 51.5), X))
    row("Lid", "OLED window, height", 12, gap_at(l, (-15, -87.9, 51.5), Y))
    row("Lid", "encoder hole diameter", 7.4, gap_at(l, (24, -88.3, 51.5), X))
    row("Lid", "thickness under each screw head", 2, wall_at(l, (75.8 + 2.4, 62, 40), Z))

    row("Base", "height", 15, b.bounding_box().size.Z)
    row("Base", "inside diameter", 204, gap_at(b, (0, 0, 10), X))
    row("Base", "wall", 2.4, wall_at(b, (0, 0, 10), X))
    row("Base", "floor", 3, wall_at(b, (0, 0, -5), Z))
    f = 0.8 * 102 / math.sqrt(2)
    row("Base", "foot recess depth", 0.6, solid_along(b, (f, f, -5), Z)[0][0] - 5)
    row("Base", "foot recess diameter", 10.5, gap_at(b, (f, f, 0.3), X))
    row("Base", "cord channel diameter", 3.8, gap_at(b, (0, 104.4 + 2.9, 8), X))

    row("Knob", "diameter", 24, k.bounding_box().size.X)
    row("Knob", "height", 16, k.bounding_box().size.Z)
    row("Knob", "bore depth", 12, solid_along(k, (0, 0, -5), Z)[0][0] - 5)
    row("Knob", "bore across the flat, 4.5 shaft + 0.15 each side", 4.8, gap_at(k, (0, 0, 6), X))
    return rows


def same_solid(a: Part, b: Part) -> float:
    """Volume by which two solids differ, in mm³."""
    diff = 0.0
    for left, right in ((a, b), (b, a)):
        rest = left - right
        diff += sum(s.volume for s in rest.solids()) if rest else 0.0
    return diff


def supplied_step(path: str) -> dict[str, Part]:
    return {c.label: c for c in import_step(path).children}


def pan_screw(length: float, head_h: float = 2.4, head_d: float = 5.6) -> Part:
    """M3 pan-head screw pointing down, underside of the head at z=0."""
    return cylinder(head_d / 2, head_h) + Pos(0, 0, -length) * cylinder(1.5, length)


def extras(split: bool) -> dict[str, Part]:
    """Seals, screws and the encoder's shaft: things the brief describes but the STEP leaves out."""
    L = LAYOUT
    ex, ey = L.encoder_shaft
    shaft_top = L.z_top + ENCODER.shaft_len_mm
    flat = Pos(ENCODER.shaft_flat_mm - ENCODER.shaft_d_mm / 2 + 5, 0, ENCODER.shaft_len_mm - ENCODER.shaft_flat_len_mm / 2)
    shaft = cylinder(ENCODER.shaft_d_mm / 2, ENCODER.shaft_len_mm) - flat * Box(10, 10, ENCODER.shaft_flat_len_mm + 0.01)
    shaft += cylinder(ENCODER.bushing_d_mm / 2, ENCODER.bushing_len_mm)

    def group(items: list[Part]) -> Part:
        out = items[0]
        for i in items[1:]:
            out += i
        return out

    fan_screw = cylinder(FAN.screw_head_d_mm / 2, FAN.screw_head_recess_mm) + cylinder(
        2.5, FAN.screw_head_recess_mm + 10)
    out = {
        "seal_face": Pos(0, 0, L.z_floor_bottom - FACE_SEAL_COMPRESSED_MM)
        * ring(FACE_SEAL_R_IN_MM, FACE_SEAL_R_IN_MM + EVA.width_mm, FACE_SEAL_COMPRESSED_MM),
        "seal_side": Pos(0, 0, L.z_floor_bottom - EVA.width_mm) * ring(FILTER.od_mm / 2, L.skirt_r_in, EVA.width_mm),
        "encoder_shaft": Pos(ex, ey, L.z_top) * shaft,
        "fan_screws": group([Pos(x, y, L.z_floor_bottom) * fan_screw for x, y in L.fan_hole_centres]),
        "lid_screws": group([Pos(x, y, L.z_top + M3_SCREW.clamp_mm) * pan_screw(6) for x, y in L.lid_boss_centres]),
        "perfboard_screws": group([
            Pos(x, y, L.z_floor_top + PERF.standoff_h_mm + PERF.thickness_mm) * pan_screw(6)
            for x, y in L.perf_boss_centres]),
    }
    if split:
        out["ring_screws"] = group([Pos(x, y, L.z_floor_top) * pan_screw(8) for x, y in split_screw_centres()])
    return out


# Pairs that are meant to overlap, or where a stand-in is a plain box around empty space.
EXPECTED = {
    frozenset(("fan", "fan_screws")): "the screws cut their own thread in the fan's corner holes",
    frozenset(("perfboard", "perfboard_screws")): "the stand-in has no holes; the real board gets two Ø3.2 holes",
    frozenset(("esp32", "perfboard_screws")): "the stand-in is a full box; the heads sit between the pin sockets, under the ESP32",
    frozenset(("deck", "fan_screws")): "each screw pierces the 0.3 mm bridging skin once",
    frozenset(("encoder", "encoder_shaft")): "one component",
}


def collisions(parts: dict[str, Part], near_mm: float = 1.0) -> dict:
    hits, expected, near = [], [], []
    for (na, a), (nb, b) in combinations(parts.items(), 2):
        ba, bb = a.bounding_box(), b.bounding_box()
        gap = max(ba.min.X - bb.max.X, bb.min.X - ba.max.X, ba.min.Y - bb.max.Y, bb.min.Y - ba.max.Y,
                  ba.min.Z - bb.max.Z, bb.min.Z - ba.max.Z)
        if gap > near_mm:
            continue
        overlap = a & b
        volume = sum(s.volume for s in overlap.solids()) if overlap else 0.0
        if volume > TOUCH_MM3:
            why = EXPECTED.get(frozenset((na, nb)))
            (expected if why else hits).append({"a": na, "b": nb, "mm3": round(volume, 1), "why": why})
            continue
        d = a.distance_to(b)
        if 0.001 < d < near_mm:
            near.append({"a": na, "b": nb, "mm": round(d, 2)})
    n = len(parts)
    return {"pairs": n * (n - 1) // 2, "hits": hits, "expected": expected, "near": sorted(near, key=lambda r: r["mm"])}


def floor_openings(head: Part) -> list[dict]:
    """Every hole through the floor, and whether it opens into the fan pocket or into a bay."""
    face = section(head, section_by=Plane.XY.offset(LAYOUT.z_floor_bottom + 3.2)).faces()
    big = max(face, key=lambda f: f.area)
    out = []
    for wire in big.inner_wires():
        b = wire.bounding_box()
        c = b.center()
        inside = max(abs(b.min.X), abs(b.max.X), abs(b.min.Y), abs(b.max.Y)) <= LAYOUT.pocket_half_in + 1e-6
        out.append({"x": round(c.X, 2), "y": round(c.Y, 2), "d": round(b.size.X, 2), "opens_into": "fan pocket" if inside else "bay"})
    return out
