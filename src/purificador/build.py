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

from .params import BASE, ENCODER, ESP32, FAN, FILTER, HEAD, JACK, OLED, PERF, S8
from .parts import BOTTOM, LAYOUT, base, cylinder, head, knob, lid, ring

OUT = Path(__file__).resolve().parents[2] / "out"
PRINT_BED_MM = 250.0
FACE_SEAL_COMPRESSED_MM = 2.0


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
        "encoder": Pos(ex + 4, ey, L.z_top - ENCODER.below_lid_mm)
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


def check_interference(assembly: dict[str, Part]) -> list[str]:
    problems = []
    printed = [assembly["head"], assembly["lid"], assembly["base"]]
    for name, dummy in dummies().items():
        for part in printed:
            overlap = part & dummy
            volume = sum(s.volume for s in overlap.solids()) if overlap else 0.0
            if volume > 1.0:
                problems.append(f"{name} overlaps a printed part by {volume:.0f} mm³")
    head_lid = assembly["head"] & assembly["lid"]
    if head_lid and sum(s.volume for s in head_lid.solids()) > 1.0:
        problems.append("lid overlaps head")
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
    return Pos(ex, ey, LAYOUT.z_top + HEAD.lid_mm + 1.5) * knob()


def placed_printed_parts(assembly: dict[str, Part]) -> dict[str, Part]:
    return {**{name: assembly[name] for name in ("head", "lid", "base")}, "knob": placed_knob()}


def export_assembly_step(assembly: dict[str, Part], path: Path) -> None:
    named = {
        **{f"print_{name}": part for name, part in placed_printed_parts(assembly).items()},
        **{f"bought_{name}": part for name, part in dummies().items()},
    }
    solids = []
    for name, part in named.items():
        solid = part.solids()[0]
        solid.label = name
        solids.append(solid)
    export_step(Compound(label="purifier", children=solids), str(path))


def export_viewer_models(assembly: dict[str, Part], summary: list[dict]) -> None:
    VIEWER_MODELS.mkdir(parents=True, exist_ok=True)
    shown = {**placed_printed_parts(assembly), **dummies()}
    packed = {}
    for name, part in shown.items():
        path = VIEWER_MODELS / f"{name}.stl"
        export_stl(part, str(path), tolerance=0.15, angular_tolerance=0.3)
        mesh = trimesh.load_mesh(path)
        path.unlink()
        packed[name] = {
            "positions": base64.b64encode(mesh.vertices.astype(np.float32).tobytes()).decode(),
            "indices": base64.b64encode(mesh.faces.astype(np.uint32).tobytes()).decode(),
        }
    (VIEWER_MODELS / "models.json").write_text(json.dumps({"meshes": packed, "parts": summary}))


def main() -> int:
    OUT.mkdir(exist_ok=True)
    assembly = {"head": head(), "lid": lid(), "base": placed_base(), "knob": knob()}

    problems = check_solids(assembly) + check_interference(assembly)

    printable = print_oriented(assembly)
    problems += check_solids(printable)
    summary = []
    for name, part in printable.items():
        export_step(part, str(OUT / f"{name}.step"))
        mesh = to_mesh(part, OUT / f"{name}.stl")
        bb = part.bounding_box().size
        print(f"{name:5s} {bb.X:6.1f} x {bb.Y:6.1f} x {bb.Z:5.1f} mm  "
              f"{part.volume / 1000:6.1f} cm³  overhang >45°: {overhang_report(mesh):5.1f} cm²")
        render_part(mesh, OUT / f"{name}.png", f"{name} (print orientation)")
        summary.append({"name": name, "size_mm": [round(bb.X), round(bb.Y), round(bb.Z)],
                        "volume_cm3": round(part.volume / 1000, 1), "overhang_cm2": round(overhang_report(mesh), 1)})

    section_meshes = {
        name: to_mesh(part, OUT / f"_section_{name}.stl")
        for name, part in {**{k: assembly[k] for k in ("head", "lid", "base")}, **dummies()}.items()
    }
    render_section(section_meshes, (0, 1, 0), OUT / "section_xz.png", "Section y=0 (ESP32 bay left, spare bay right)")
    render_section(section_meshes, (1, 0, 0), OUT / "section_yz.png", "Section x=0 (UI bay front/left, jack bay back/right)")
    for stale in OUT.glob("_section_*.stl"):
        stale.unlink()

    export_viewer_models(assembly, summary)
    export_assembly_step(assembly, OUT / "assembly.step")

    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print(" -", p)
        return 1
    print("\nAll checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
