"""Build every part, run the fit checks, export print-ready STL/STEP and preview PNGs."""

import base64
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from build123d import Align, Box, Compound, Part, Pos, Rot, export_step, export_stl
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from .params import BASE, ENCODER, ESP32, FAN, FILTER, HEAD, JACK, KNOB, OLED, PERF, S8
from .checks import ASSUMED, FACE_SEAL_COMPRESSED_MM, collisions, extras, floor_openings, size_checks
from .parts import BOTTOM, LAYOUT, base, cylinder, head, head_deck, knob, lid, ring, skirt_ring

OUT = Path(__file__).resolve().parents[2] / "out"
PRINT_BED_MM = 250.0


def dummies() -> dict[str, Part]:
    L = LAYOUT
    filter_top = L.z_floor_bottom - FACE_SEAL_COMPRESSED_MM
    filter_bottom = filter_top - FILTER.height_mm
    perf_x, perf_y = L.perf_centre
    perf_z = L.z_floor_top + PERF.standoff_h_mm
    ox, oy = L.oled_centre
    ex, ey = L.encoder_shaft
    return {
        "filter": Pos(0, 0, filter_bottom) * ring(FILTER.bore_mm / 2, FILTER.od_mm / 2, FILTER.height_mm),
        "fan": Pos(0, 0, L.z_floor_top) * Box(FAN.size_mm, FAN.size_mm, FAN.thickness_mm, align=BOTTOM),
        "perfboard": Pos(perf_x, perf_y, perf_z) * Box(PERF.width_mm, PERF.length_mm, PERF.thickness_mm, align=BOTTOM),
        "esp32": Pos(perf_x, perf_y, perf_z + PERF.thickness_mm)
        * Box(ESP32.width_mm, ESP32.length_mm, ESP32.stack_h_mm, align=BOTTOM),
        "oled": Pos(ox, oy, L.z_top - OLED.module_t_mm) * Box(OLED.pcb_w_mm, OLED.pcb_h_mm, OLED.module_t_mm, align=BOTTOM),
        "encoder": Pos(ex + ENCODER.pcb_offset_x_mm, ey, L.z_top - ENCODER.below_lid_mm)
        * Box(ENCODER.pcb_w_mm, ENCODER.pcb_h_mm, ENCODER.below_lid_mm, align=BOTTOM),
        "jack": Pos(0, L.r_in - 0.5, L.jack_z) * (Rot(90, 0, 0) * cylinder(JACK.body_d_mm / 2, JACK.body_len_mm)),
        "s8": Pos(L.pocket_half_out + 1 + S8.width_mm / 2, 0, L.z_floor_top)
        * Box(S8.width_mm, S8.length_mm, S8.height_mm, align=BOTTOM),
    }


def placed_base() -> Part:
    filter_bottom = LAYOUT.z_floor_bottom - FACE_SEAL_COMPRESSED_MM - FILTER.height_mm
    return Pos(0, 0, filter_bottom - BASE.floor_mm) * base()


def print_oriented(parts: dict[str, Part]) -> dict[str, Part]:
    flipped = {
        "head": Rot(180, 0, 0) * parts["head"],
        "lid": Rot(180, 0, 0) * parts["lid"],
        "base": parts["base"],
        "knob": Rot(180, 0, 0) * parts["knob"],
        "head_deck": parts["head_deck"],
        "skirt_ring": Rot(180, 0, 0) * parts["skirt_ring"],
    }
    return {name: Pos(0, 0, -p.bounding_box().min.Z) * p for name, p in flipped.items()}


def check_solids(parts: dict[str, Part]) -> list[str]:
    problems = []
    for name, part in parts.items():
        solids = part.solids()
        if len(solids) != 1:
            problems.append(f"{name}: {len(solids)} solids, expected 1")
        if not part.is_valid:
            problems.append(f"{name}: invalid shape")
        bb = part.bounding_box()
        if max(bb.size.X, bb.size.Y, bb.size.Z) > PRINT_BED_MM:
            problems.append(f"{name}: bounding box {bb.size} exceeds {PRINT_BED_MM} mm")
    return problems


def to_mesh(part: Part, path: Path) -> trimesh.Trimesh:
    export_stl(part, str(path), tolerance=0.05, angular_tolerance=0.2)
    return trimesh.load_mesh(path)


def overhang_report(mesh: trimesh.Trimesh) -> float:
    normals = mesh.face_normals
    centroids = mesh.triangles_center
    down = (normals[:, 2] < -math.cos(math.radians(45))) & (centroids[:, 2] > 0.3)
    return float(mesh.area_faces[down].sum()) / 100.0


def render_part(mesh: trimesh.Trimesh, path: Path, title: str) -> None:
    fig = plt.figure(figsize=(7, 7))
    ax = fig.add_subplot(111, projection="3d")
    tris = mesh.triangles
    light = np.array([0.4, -0.5, 0.8])
    shade = np.clip(mesh.face_normals @ (light / np.linalg.norm(light)), 0.15, 1.0)
    colours = np.outer(shade, np.array([0.35, 0.55, 0.85]))
    ax.add_collection3d(Poly3DCollection(tris, facecolors=colours, edgecolor="none"))
    lo, hi = mesh.bounds
    centre = (lo + hi) / 2
    span = (hi - lo).max() / 2
    for setter, c in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), centre):
        setter(c - span, c + span)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=30, azim=-60)
    ax.set_title(title)
    ax.set_axis_off()
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


def render_section(meshes: dict[str, trimesh.Trimesh], normal: tuple[float, float, float], path: Path, title: str) -> None:
    palette = {
        "head": "#3b6fb6",
        "lid": "#5d93d6",
        "base": "#3b6fb6",
        "filter": "#c9d6e8",
        "fan": "#555555",
        "perfboard": "#2e8b57",
        "esp32": "#1f1f1f",
        "oled": "#e0a000",
        "encoder": "#b04040",
        "jack": "#8a5a2b",
        "deck": "#3b6fb6",
        "ring": "#c1121f",
        "seal_face": "#111111",
        "seal_side": "#111111",
    }
    fig, ax = plt.subplots(figsize=(11, 6))
    axis = 0 if normal[0] == 0 else 1
    for name, mesh in meshes.items():
        section = mesh.section(plane_origin=[0, 0, 0], plane_normal=normal)
        if section is None:
            continue
        for polyline in section.discrete:
            ax.fill(polyline[:, axis], polyline[:, 2], color=palette.get(name, "#999999"), alpha=0.85, linewidth=0.3)
    ax.set_aspect("equal")
    ax.set_title(title)
    ax.set_xlabel("mm")
    ax.set_ylim(LAYOUT.z_floor_bottom - 60, LAYOUT.z_top + 10)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


VIEWER_MODELS = Path(__file__).resolve().parents[2] / "viewer" / "models"


def placed_knob() -> Part:
    ex, ey = LAYOUT.encoder_shaft
    return Pos(ex, ey, LAYOUT.z_top + HEAD.lid_mm + KNOB.above_lid_mm) * knob()


def assemblies(printed: dict[str, Part]) -> dict[str, dict[str, Part]]:
    """The current design and the support-free proposal, in place, with every bought part."""
    common = {"lid": printed["lid"], "base": printed["base"], "knob": placed_knob(), **dummies()}
    return {
        "current": {"head": printed["head"], **common, **extras(split=False)},
        "proposal": {"deck": printed["head_deck"], "ring": printed["skirt_ring"], **common, **extras(split=True)},
    }


STEP_NAMES = {"head": "print_head", "deck": "print_head_deck", "ring": "print_skirt_ring",
              "lid": "print_lid", "base": "print_base", "knob": "print_knob"}


def export_assembly_step(parts: dict[str, Part], path: Path) -> None:
    solids = []
    for name, part in parts.items():
        if len(part.solids()) != 1 or name in ASSUMED or name.startswith("seal_"):
            continue
        solid = part.solids()[0]
        solid.label = STEP_NAMES.get(name, f"bought_{name}")
        solids.append(solid)
    export_step(Compound(label="purifier", children=solids), str(path))


def section_outlines(mesh: trimesh.Trimesh, normal: tuple[float, float, float]) -> list[list[list[float]]]:
    cut = mesh.section(plane_origin=[0, 0, 0], plane_normal=normal)
    axis = 0 if normal[0] == 0 else 1
    return [] if cut is None else [np.round(line[:, [axis, 2]], 2).tolist() for line in cut.discrete]


def export_viewer_models(designs: dict[str, dict[str, Part]], report: dict) -> None:
    VIEWER_MODELS.mkdir(parents=True, exist_ok=True)
    packed, sections = {}, {"xz": {}, "yz": {}}
    for name, part in {**designs["current"], **designs["proposal"]}.items():
        path = VIEWER_MODELS / f"{name}.stl"
        export_stl(part, str(path), tolerance=0.1, angular_tolerance=0.2)
        mesh = trimesh.load_mesh(path)
        path.unlink()
        packed[name] = {
            "positions": base64.b64encode(mesh.vertices.astype(np.float32).tobytes()).decode(),
            "indices": base64.b64encode(mesh.faces.astype(np.uint32).tobytes()).decode(),
        }
        sections["xz"][name] = section_outlines(mesh, (0, 1, 0))
        sections["yz"][name] = section_outlines(mesh, (1, 0, 0))
    designs_parts = {key: list(parts) for key, parts in designs.items()}
    (VIEWER_MODELS / "models.json").write_text(
        json.dumps({"meshes": packed, "designs": designs_parts, "sections": sections, **report}, ensure_ascii=False))


def main() -> int:
    OUT.mkdir(exist_ok=True)
    printed = {"head": head(), "lid": lid(), "base": placed_base(), "knob": knob(),
               "head_deck": head_deck(), "skirt_ring": skirt_ring()}
    problems = check_solids(printed)

    sizes = size_checks({"head": printed["head"], "lid": printed["lid"], "base": base(), "knob": printed["knob"]})
    print(f"{sum(r['ok'] for r in sizes)} of {len(sizes)} sizes match the brief")
    warnings = [f"{r['part']} {r['what']}: brief {r['brief']}, measured {r['measured']}" for r in sizes if not r["ok"]]

    designs = assemblies(printed)
    clashes = {key: collisions(parts) for key, parts in designs.items()}
    for key, result in clashes.items():
        print(f"{key}: {result['pairs']} pairs tested, {len(result['hits'])} collisions")
        for hit in result["hits"]:
            line = f"{key}: {hit['a']} overlaps {hit['b']} by {hit['mm3']} mm³"
            (warnings if {hit["a"], hit["b"]} & ASSUMED else problems).append(line)
    if any(o["opens_into"] == "bay" for o in floor_openings(printed["head"])):
        problems.append("head: a bay opens through the floor")

    printable = print_oriented(printed)
    problems += check_solids(printable)
    summary = []
    for name, part in printable.items():
        export_step(part, str(OUT / f"{name}.step"))
        mesh = to_mesh(part, OUT / f"{name}.stl")
        bb = part.bounding_box().size
        print(f"{name:10s} {bb.X:6.1f} x {bb.Y:6.1f} x {bb.Z:5.1f} mm  "
              f"{part.volume / 1000:6.1f} cm³  overhang >45°: {overhang_report(mesh):5.1f} cm²")
        render_part(mesh, OUT / f"{name}.png", f"{name} (print orientation)")
        summary.append({"name": name, "size_mm": [round(bb.X), round(bb.Y), round(bb.Z)],
                        "volume_cm3": round(part.volume / 1000, 1), "overhang_cm2": round(overhang_report(mesh), 1)})

    for key, suffix in (("current", ""), ("proposal", "_split")):
        meshes = {name: to_mesh(part, OUT / f"_section_{name}.stl") for name, part in designs[key].items()}
        render_section(meshes, (0, 1, 0), OUT / f"section_xz{suffix}.png", f"Section y=0, {key} (ESP32 bay left, spare bay right)")
        render_section(meshes, (1, 0, 0), OUT / f"section_yz{suffix}.png", f"Section x=0, {key} (UI bay front/left, jack bay back/right)")
        export_assembly_step(designs[key], OUT / f"assembly{suffix}.step")
    for stale in OUT.glob("_section_*.stl"):
        stale.unlink()

    export_viewer_models(designs, {"parts": summary, "sizes": sizes, "collisions": clashes})

    for title, lines in (("TO CONFIRM", warnings), ("PROBLEMS", problems)):
        if lines:
            print(f"\n{title}:")
            for line in lines:
                print(" -", line)
    if problems:
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
