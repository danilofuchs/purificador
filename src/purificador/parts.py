"""Purifier parts, modelled upright: z=0 at the bottom of the head's skirt."""

import math
from dataclasses import dataclass

from build123d import (
    Align,
    Box,
    Cylinder,
    Part,
    Pos,
    Rot,
)

from .params import (
    BASE,
    ENCODER,
    EVA,
    FAN,
    FILTER,
    HEAD,
    JACK,
    KNOB,
    M3_SCREW,
    OLED,
    PERF,
    SPLIT,
)

BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)


def cylinder(radius: float, height: float) -> Part:
    return Cylinder(radius, height, align=BOTTOM)


def ring(r_inner: float, r_outer: float, height: float) -> Part:
    return cylinder(r_outer, height) - cylinder(r_inner, height)


def rotated(angle_deg: float, x: float, y: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


@dataclass(frozen=True)
class HeadLayout:
    r_out: float = HEAD.od_mm / 2
    r_in: float = HEAD.od_mm / 2 - HEAD.wall_mm
    skirt_r_in: float = FILTER.od_mm / 2 + EVA.thickness_mm - EVA.radial_squeeze_mm
    z_floor_bottom: float = HEAD.skirt_h_mm
    z_floor_top: float = HEAD.skirt_h_mm + HEAD.floor_mm
    pocket_half_in: float = (FAN.size_mm + HEAD.pocket_clear_mm) / 2
    pocket_half_out: float = (FAN.size_mm + HEAD.pocket_clear_mm) / 2 + HEAD.pocket_wall_mm

    @property
    def z_top(self) -> float:
        return self.z_floor_top + FAN.thickness_mm + HEAD.fan_headroom_mm

    @property
    def lid_boss_centres(self) -> list[tuple[float, float]]:
        x = self.pocket_half_out + M3_SCREW.boss_d_mm / 2 - 1.0
        return [rotated(a, x, HEAD.lid_boss_offset_mm) for a in (0, 90, 180, 270)]

    @property
    def fan_hole_centres(self) -> list[tuple[float, float]]:
        h = FAN.hole_spacing_mm / 2
        return [(sx * h, sy * h) for sx in (-1, 1) for sy in (-1, 1)]

    @property
    def perf_centre(self) -> tuple[float, float]:
        return -(self.pocket_half_out + 0.5 + PERF.width_mm / 2), 0.0

    @property
    def perf_boss_centres(self) -> list[tuple[float, float]]:
        cx, _ = self.perf_centre
        dy = PERF.length_mm / 2 - PERF.hole_inset_mm
        return [(cx, -dy), (cx, dy)]

    @property
    def front_bay_mid_y(self) -> float:
        return -(self.pocket_half_out + math.sqrt(self.r_in**2 - 17**2)) / 2

    @property
    def oled_frame_half(self) -> float:
        return (OLED.pcb_h_mm + 0.4 + 2.4) / 2

    @property
    def oled_centre(self) -> tuple[float, float]:
        return HEAD.oled_x_mm, -(self.pocket_half_out + self.oled_frame_half + 0.3)

    @property
    def encoder_shaft(self) -> tuple[float, float]:
        return HEAD.encoder_x_mm, self.front_bay_mid_y + 2.0

    @property
    def jack_z(self) -> float:
        return (self.z_floor_top + self.z_top) / 2


LAYOUT = HeadLayout()


def insert_boss(x: float, y: float, z_bottom: float, height: float) -> tuple[Part, Part]:
    boss = Pos(x, y, z_bottom) * cylinder(M3_SCREW.boss_d_mm / 2, height)
    hole = Pos(x, y, z_bottom + height - M3_SCREW.insert_hole_depth_mm) * cylinder(
        M3_SCREW.insert_hole_d_mm / 2, M3_SCREW.insert_hole_depth_mm + 0.01
    )
    return boss, hole


def head() -> Part:
    L = LAYOUT
    bay_h = L.z_top - L.z_floor_top

    body = ring(L.r_in, L.r_out, L.z_top)
    body += ring(L.skirt_r_in, L.skirt_r_in + HEAD.skirt_wall_mm, L.z_floor_bottom)
    body += Pos(0, 0, L.z_floor_bottom) * (
        cylinder(L.r_in + 0.01, HEAD.floor_mm) - cylinder(FAN.throat_d_mm / 2, HEAD.floor_mm)
    )

    side_out = 2 * L.pocket_half_out
    side_in = 2 * L.pocket_half_in
    body += Pos(0, 0, L.z_floor_top) * (
        Box(side_out, side_out, bay_h, align=BOTTOM) - Box(side_in, side_in, bay_h, align=BOTTOM)
    )

    holes = []
    for x, y in L.lid_boss_centres:
        boss, hole = insert_boss(x, y, L.z_floor_top, bay_h)
        body += boss
        holes.append(hole)
    for x, y in L.perf_boss_centres:
        boss, hole = insert_boss(x, y, L.z_floor_top, PERF.standoff_h_mm)
        body += boss
        holes.append(hole)
    for hole in holes:
        body -= hole

    for x, y in L.fan_hole_centres:
        body -= Pos(x, y, L.z_floor_bottom - 0.01) * cylinder(FAN.screw_clear_d_mm / 2, HEAD.floor_mm + 0.02)
        body -= Pos(x, y, L.z_floor_bottom - 0.01) * cylinder(
            FAN.screw_head_d_mm / 2, FAN.screw_head_recess_mm + 0.01
        )

    notch_y = FAN.size_mm / 2 - 15
    body -= Pos(-L.pocket_half_in - HEAD.pocket_wall_mm / 2, notch_y, L.z_top - HEAD.wire_notch_h_mm) * Box(
        HEAD.pocket_wall_mm + 0.2, HEAD.wire_notch_w_mm, HEAD.wire_notch_h_mm + 0.01, align=BOTTOM
    )

    jack_hole = Rot(-90, 0, 0) * cylinder(JACK.panel_hole_d_mm / 2, HEAD.wall_mm + 2)
    body -= Pos(0, L.r_in - 1, L.jack_z) * jack_hole

    return sensor_bay(body)


def sensor_bay(body: Part) -> Part:
    """Wall the +X bay off from the others and vent it to the room."""
    L = LAYOUT
    bay_h = L.z_top - L.z_floor_top
    r_mid = (L.pocket_half_out * math.sqrt(2) + L.r_in) / 2
    length = L.r_in - L.pocket_half_out * math.sqrt(2) + 4.0
    for angle in (45, -45):
        x, y = rotated(angle, r_mid, 0)
        body += Pos(x, y, L.z_floor_top) * (
            Rot(0, 0, angle) * Box(length, HEAD.divider_mm, bay_h, align=BOTTOM)
        )
    lip_relief_r = L.r_in - HEAD.lid_lip_clear_mm - 1.2 - 0.3
    body -= Pos(0, 0, L.z_top - HEAD.lid_lip_h_mm - 0.3) * ring(lip_relief_r, L.r_in, HEAD.lid_lip_h_mm + 0.31)
    wire_x, wire_y = rotated(45, r_mid, 0)
    body -= Pos(wire_x, wire_y, L.z_top - 4.0) * (Rot(0, 0, 45) * Box(4.0, HEAD.divider_mm + 1, 4.01, align=BOTTOM))

    half = (HEAD.sensor_vent_slots - 1) / 2
    for i in range(HEAD.sensor_vent_slots):
        angle = (i - half) * HEAD.sensor_vent_pitch_deg
        x, y = rotated(angle, L.r_in + HEAD.wall_mm / 2, 0)
        body -= Pos(x, y, L.jack_z - HEAD.sensor_vent_h_mm / 2) * (
            Rot(0, 0, angle) * Box(HEAD.wall_mm + 2, HEAD.sensor_vent_w_mm, HEAD.sensor_vent_h_mm, align=BOTTOM)
        )
    return body


def grille_cut(height: float) -> Part:
    r_hub = HEAD.grille_hub_r_mm
    r_max = FAN.throat_d_mm / 2
    bar = HEAD.grille_bar_mm
    count = max(1, round((r_max - r_hub + bar) / (HEAD.grille_slot_mm + bar)))
    slot = (r_max - r_hub - (count - 1) * bar) / count
    cut = None
    for i in range(count):
        r = r_hub + i * (slot + bar)
        ring_cut = ring(r, r + slot, height)
        cut = ring_cut if cut is None else cut + ring_cut
    for i in range(HEAD.grille_spoke_lines):
        cut -= Rot(0, 0, i * 180 / HEAD.grille_spoke_lines) * Box(2 * r_max + 2, bar, height, align=BOTTOM)
    return cut


def lid() -> Part:
    L = LAYOUT
    z0 = L.z_top
    plate = Pos(0, 0, z0) * cylinder(L.r_out, HEAD.lid_mm)
    lip_r_out = L.r_in - HEAD.lid_lip_clear_mm
    plate += Pos(0, 0, z0 - HEAD.lid_lip_h_mm) * ring(lip_r_out - 1.2, lip_r_out, HEAD.lid_lip_h_mm)

    plate -= Pos(0, 0, z0 - 0.01) * grille_cut(HEAD.lid_mm + 0.02)

    for x, y in L.lid_boss_centres:
        plate -= Pos(x, y, z0 - 0.01) * cylinder(M3_SCREW.clear_d_mm / 2, HEAD.lid_mm + 0.02)
        plate -= Pos(x, y, z0 + M3_SCREW.clamp_mm) * cylinder(M3_SCREW.head_d_mm / 2, HEAD.lid_mm)

    ox, oy = L.oled_centre
    frame_h = OLED.module_t_mm
    frame_out = Box(OLED.pcb_w_mm + 0.4 + 2.4, OLED.pcb_h_mm + 0.4 + 2.4, frame_h, align=BOTTOM)
    frame_in = Box(OLED.pcb_w_mm + 0.4, OLED.pcb_h_mm + 0.4, frame_h, align=BOTTOM)
    plate += Pos(ox, oy, z0 - frame_h) * (frame_out - frame_in)
    plate -= Pos(ox, oy + OLED.window_offset_mm, z0 - 0.01) * Box(
        OLED.window_w_mm, OLED.window_h_mm, HEAD.lid_mm + 0.02, align=BOTTOM
    )

    ex, ey = L.encoder_shaft
    plate -= Pos(ex, ey, z0 - 0.01) * cylinder(ENCODER.bushing_hole_d_mm / 2, HEAD.lid_mm + 0.02)

    return plate


def base() -> Part:
    r_in = FILTER.od_mm / 2 + BASE.clearance_mm
    r_out = r_in + BASE.wall_mm
    height = BASE.floor_mm + BASE.depth_mm
    cup = cylinder(r_out, height) - Pos(0, 0, BASE.floor_mm) * cylinder(r_in, BASE.depth_mm + 0.01)
    for a in (45, 135, 225, 315):
        x, y = rotated(a, 0.8 * r_in, 0)
        cup -= Pos(x, y, -0.01) * cylinder(BASE.foot_d_mm / 2, BASE.foot_recess_mm + 0.01)
    return cord_clip(cup, r_out, height)


def cord_clip(cup: Part, r_out: float, height: float) -> Part:
    """Snap-in channel at the back that holds the power cord against the base."""
    y_block = r_out + BASE.clip_depth_mm / 2 - 1.0
    cup += Pos(0, y_block, 0) * Box(BASE.clip_w_mm, BASE.clip_depth_mm, height, align=BOTTOM)
    y_cord = r_out + BASE.cord_d_mm / 2 + 1.0
    cup -= Pos(0, y_cord, -0.01) * cylinder(BASE.cord_d_mm / 2, height + 0.02)
    cup -= Pos(0, y_cord, -0.01) * Box(
        BASE.cord_mouth_mm, BASE.clip_depth_mm, height + 0.02, align=(Align.CENTER, Align.MIN, Align.MIN)
    )
    return cup


def knob() -> Part:
    r = KNOB.d_mm / 2
    body = cylinder(r, KNOB.height_mm)
    for i in range(KNOB.flutes):
        x, y = rotated(i * 360 / KNOB.flutes, r + 0.3, 0)
        body -= Pos(x, y, KNOB.plain_rim_mm) * cylinder(KNOB.flute_r_mm, KNOB.height_mm)
    bore = cylinder(ENCODER.shaft_d_mm / 2 + KNOB.bore_clear_mm, KNOB.bore_depth_mm)
    flat_keep = ENCODER.shaft_flat_mm + KNOB.bore_clear_mm - ENCODER.shaft_d_mm / 2
    bore -= Pos(flat_keep, 0, 0) * Box(
        ENCODER.shaft_d_mm, ENCODER.shaft_d_mm + 1, KNOB.bore_depth_mm, align=(Align.MIN, Align.CENTER, Align.MIN)
    )
    return body - Pos(0, 0, -0.01) * bore


def split_screw_centres() -> list[tuple[float, float]]:
    return [rotated(a, SPLIT.screw_r_mm, 0) for a in SPLIT.screw_angles_deg]


def head_deck() -> Part:
    """Everything above the floor's underside. Prints floor-down, so every seat is a top surface."""
    L = LAYOUT
    deck = head() & (Pos(0, 0, L.z_floor_bottom) * cylinder(L.r_out + 1, L.z_top))
    for x, y in split_screw_centres():
        deck -= Pos(x, y, L.z_floor_bottom - 0.01) * cylinder(M3_SCREW.clear_d_mm / 2, HEAD.floor_mm + 0.02)
    for x, y in L.fan_hole_centres:
        deck += Pos(x, y, L.z_floor_bottom + FAN.screw_head_recess_mm) * cylinder(
            FAN.screw_clear_d_mm / 2 + 0.05, SPLIT.bridge_skin_mm
        )
    return deck


def skirt_ring() -> Part:
    """Skirt and lower outer wall, joined by a flange that screws up against the deck. Prints flange-down."""
    L = LAYOUT
    outer = ring(L.r_in, L.r_out, L.z_floor_bottom)
    skirt = ring(L.skirt_r_in, L.skirt_r_in + HEAD.skirt_wall_mm, L.z_floor_bottom)
    flange = Pos(0, 0, L.z_floor_bottom - SPLIT.flange_mm) * ring(L.skirt_r_in, L.r_out, SPLIT.flange_mm)
    body = outer + skirt + flange
    channel = Pos(0, 0, L.z_floor_bottom - SPLIT.lug_h_mm) * ring(L.skirt_r_in, L.r_out, SPLIT.lug_h_mm)
    for angle, (x, y) in zip(SPLIT.screw_angles_deg, split_screw_centres()):
        block = Pos(x, y, L.z_floor_bottom - SPLIT.lug_h_mm) * (
            Rot(0, 0, angle) * Box(30, SPLIT.lug_w_mm, SPLIT.lug_h_mm, align=BOTTOM)
        )
        body += block & channel
        body -= Pos(x, y, L.z_floor_bottom - M3_SCREW.insert_hole_depth_mm) * cylinder(
            M3_SCREW.insert_hole_d_mm / 2, M3_SCREW.insert_hole_depth_mm + 0.01
        )
    return body
