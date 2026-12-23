"""Every dimension in millimetres. Bought-part values are nominal until measured."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Filter:
    # Bore measured on the bought clone; od and height from the Conrad datasheet for Xiaomi M8R-FLH.
    od_mm: float = 200.0
    bore_mm: float = 144.0
    height_mm: float = 293.0


@dataclass(frozen=True)
class Fan:
    size_mm: float = 140.0
    thickness_mm: float = 27.0
    hole_spacing_mm: float = 124.5
    throat_d_mm: float = 134.0
    screw_clear_d_mm: float = 5.4
    screw_head_d_mm: float = 10.0
    screw_head_recess_mm: float = 2.5


@dataclass(frozen=True)
class Eva:
    width_mm: float = 12.0
    thickness_mm: float = 3.0
    radial_squeeze_mm: float = 1.0


@dataclass(frozen=True)
class M3:
    insert_hole_d_mm: float = 4.2
    insert_hole_depth_mm: float = 5.5
    boss_d_mm: float = 9.0
    clear_d_mm: float = 3.4
    head_d_mm: float = 6.4
    clamp_mm: float = 2.0


@dataclass(frozen=True)
class Esp32Board:
    length_mm: float = 55.0
    width_mm: float = 28.0
    row_spacing_mm: float = 25.4
    stack_h_mm: float = 18.0


@dataclass(frozen=True)
class Perfboard:
    length_mm: float = 58.0
    width_mm: float = 30.0
    thickness_mm: float = 1.6
    standoff_h_mm: float = 6.0
    hole_inset_mm: float = 3.0


@dataclass(frozen=True)
class Oled:
    pcb_w_mm: float = 27.5
    pcb_h_mm: float = 27.8
    window_w_mm: float = 23.0
    window_h_mm: float = 12.0
    window_offset_mm: float = 0.0
    module_t_mm: float = 4.0


@dataclass(frozen=True)
class Encoder:
    pcb_w_mm: float = 26.0
    pcb_h_mm: float = 19.0
    bushing_hole_d_mm: float = 7.4
    shaft_d_mm: float = 6.0
    shaft_flat_mm: float = 4.5
    below_lid_mm: float = 18.0
    pcb_offset_x_mm: float = 4.0
    # Typical EC11 with a 20 mm shaft, measured up from the underside of the lid. Not in the brief: measure.
    bushing_d_mm: float = 7.0
    bushing_len_mm: float = 7.0
    shaft_len_mm: float = 20.0
    shaft_flat_len_mm: float = 10.0


@dataclass(frozen=True)
class SenseairS8:
    length_mm: float = 34.0
    width_mm: float = 20.0
    height_mm: float = 9.0


@dataclass(frozen=True)
class DcJack:
    # DC-022B; the DC-022 variant needs a larger hole. Measure before printing.
    panel_hole_d_mm: float = 8.2
    body_d_mm: float = 11.0
    body_len_mm: float = 16.0


@dataclass(frozen=True)
class Head:
    od_mm: float = 224.0
    wall_mm: float = 2.4
    floor_mm: float = 4.0
    skirt_h_mm: float = 15.0
    skirt_wall_mm: float = 2.4
    pocket_clear_mm: float = 0.6
    pocket_wall_mm: float = 2.0
    fan_headroom_mm: float = 4.0
    lid_mm: float = 3.0
    lid_lip_h_mm: float = 2.0
    lid_lip_clear_mm: float = 0.3
    grille_slot_mm: float = 4.5
    grille_bar_mm: float = 1.8
    grille_hub_r_mm: float = 20.0
    grille_spoke_lines: int = 3
    divider_mm: float = 2.0
    sensor_vent_slots: int = 5
    sensor_vent_w_mm: float = 2.5
    sensor_vent_h_mm: float = 14.0
    sensor_vent_pitch_deg: float = 7.0
    wire_notch_w_mm: float = 8.0
    wire_notch_h_mm: float = 5.0
    lid_boss_offset_mm: float = 62.0
    oled_x_mm: float = -15.0
    encoder_x_mm: float = 24.0


@dataclass(frozen=True)
class SplitHead:
    """Support-free proposal: the head cut at the floor's underside, with the skirt as its own ring."""

    flange_mm: float = 3.0
    lug_h_mm: float = 7.5
    lug_w_mm: float = 11.0
    screw_r_mm: float = 106.0
    screw_angles_deg: tuple[float, ...] = (30.0, 100.0, 150.0, 210.0, 270.0, 330.0)
    # Closes the bottom of each fan-screw hole so the recess prints as a bridge; the screw pierces it.
    bridge_skin_mm: float = 0.3


@dataclass(frozen=True)
class Base:
    clearance_mm: float = 2.0
    wall_mm: float = 2.4
    floor_mm: float = 3.0
    depth_mm: float = 12.0
    foot_d_mm: float = 10.5
    foot_recess_mm: float = 0.6
    cord_d_mm: float = 3.8
    cord_mouth_mm: float = 3.0
    clip_w_mm: float = 12.0
    clip_depth_mm: float = 9.0


@dataclass(frozen=True)
class Knob:
    d_mm: float = 24.0
    height_mm: float = 16.0
    bore_depth_mm: float = 12.0
    bore_clear_mm: float = 0.15
    flutes: int = 24
    flute_r_mm: float = 0.9
    plain_rim_mm: float = 2.0
    above_lid_mm: float = 1.5


FILTER = Filter()
FAN = Fan()
EVA = Eva()
M3_SCREW = M3()
ESP32 = Esp32Board()
PERF = Perfboard()
OLED = Oled()
ENCODER = Encoder()
JACK = DcJack()
S8 = SenseairS8()
HEAD = Head()
BASE = Base()
KNOB = Knob()
SPLIT = SplitHead()
