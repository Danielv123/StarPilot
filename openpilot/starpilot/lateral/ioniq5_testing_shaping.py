"""Ioniq 5 shaping from firestar5683/StarPilot testing at 59585faf35."""

from openpilot.starpilot.lateral.hkg_vehicle_shaping import (
  _ioniq_5_low_speed_factor,
  _ioniq_5_side_value,
  _ioniq_5_sigmoid,
  _ioniq_5_transition_envelope,
  _ioniq_5_transition_phase,
  get_hkg_canfd_base_friction_threshold,
)

IONIQ_5_BASE_LAT_ACCEL_FACTOR_MULT = 1.22
IONIQ_5_FF_REDUCTION_LEFT = 0.15
IONIQ_5_FF_REDUCTION_RIGHT = 0.25
IONIQ_5_TURN_IN_BOOST_LEFT = 0.10
IONIQ_5_TURN_IN_BOOST_RIGHT = 0.04
IONIQ_5_UNWIND_TAPER_LEFT = 0.92
IONIQ_5_UNWIND_TAPER_RIGHT = 1.04
IONIQ_5_TURN_IN_THRESHOLD_REDUCTION_LEFT = 0.05
IONIQ_5_TURN_IN_THRESHOLD_REDUCTION_RIGHT = 0.03
IONIQ_5_UNWIND_THRESHOLD_INCREASE_LEFT = 0.46
IONIQ_5_UNWIND_THRESHOLD_INCREASE_RIGHT = 0.50
IONIQ_5_CENTER_TAPER_MAX = 0.18
IONIQ_5_CENTER_TAPER_LAT = 0.16
IONIQ_5_CENTER_TAPER_LAT_WIDTH = 0.04
IONIQ_5_CENTER_TAPER_SPEED = 15.0
IONIQ_5_CENTER_TAPER_SPEED_WIDTH = 2.2
IONIQ_5_SUSTAINED_TURN_IN_FF_BOOST_LEFT = 0.10
IONIQ_5_SUSTAINED_TURN_IN_FF_BOOST_RIGHT = 0.16
IONIQ_5_SUSTAINED_TURN_IN_FF_SPEED = 13.5
IONIQ_5_SUSTAINED_TURN_IN_FF_SPEED_WIDTH = 1.8
IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_START = 1.10
IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_END = 3.60
IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_WIDTH = 0.30


def get_ioniq_5_ff_scale(desired_lateral_accel: float, desired_lateral_jerk: float, v_ego: float) -> float:
  if desired_lateral_accel == 0.0:
    return 1.0

  envelope = _ioniq_5_transition_envelope(v_ego, desired_lateral_accel, desired_lateral_jerk)
  phase = _ioniq_5_transition_phase(desired_lateral_accel, desired_lateral_jerk)
  turn_in_weight = max(phase, 0.0)
  unwind_weight = max(-phase, 0.0)
  low_speed_factor = _ioniq_5_low_speed_factor(v_ego)
  abs_lateral_accel = abs(desired_lateral_accel)

  base_reduction = _ioniq_5_side_value(desired_lateral_accel, IONIQ_5_FF_REDUCTION_LEFT, IONIQ_5_FF_REDUCTION_RIGHT) * envelope
  turn_in_boost = 1.0 + (_ioniq_5_side_value(desired_lateral_accel, IONIQ_5_TURN_IN_BOOST_LEFT, IONIQ_5_TURN_IN_BOOST_RIGHT) *
                          turn_in_weight * (0.35 + 0.65 * low_speed_factor))
  unwind_taper = 1.0 - (_ioniq_5_side_value(desired_lateral_accel, IONIQ_5_UNWIND_TAPER_LEFT, IONIQ_5_UNWIND_TAPER_RIGHT) *
                         unwind_weight * (0.35 + 0.65 * low_speed_factor))
  sustained_turn_in_scale = 0.0
  if desired_lateral_accel * desired_lateral_jerk > 0.0:
    sustained_speed_weight = _ioniq_5_sigmoid((max(v_ego, 0.0) - IONIQ_5_SUSTAINED_TURN_IN_FF_SPEED) /
                                              IONIQ_5_SUSTAINED_TURN_IN_FF_SPEED_WIDTH)
    sustained_lat_onset = _ioniq_5_sigmoid((abs_lateral_accel - IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_START) /
                                           IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_WIDTH)
    sustained_lat_cutoff = _ioniq_5_sigmoid((IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_END - abs_lateral_accel) /
                                            IONIQ_5_SUSTAINED_TURN_IN_FF_LAT_WIDTH)
    sustained_turn_in_scale = (_ioniq_5_side_value(desired_lateral_accel,
                                                   IONIQ_5_SUSTAINED_TURN_IN_FF_BOOST_LEFT,
                                                   IONIQ_5_SUSTAINED_TURN_IN_FF_BOOST_RIGHT) *
                               sustained_speed_weight * sustained_lat_onset * sustained_lat_cutoff)
  return (1.0 + sustained_turn_in_scale) * (1.0 - base_reduction) * turn_in_boost * max(unwind_taper, 0.0)


def get_ioniq_5_friction_threshold(v_ego: float, desired_lateral_accel: float = 0.0, desired_lateral_jerk: float = 0.0) -> float:
  base_threshold = get_hkg_canfd_base_friction_threshold(v_ego)
  envelope = _ioniq_5_transition_envelope(v_ego, desired_lateral_accel, desired_lateral_jerk)
  phase = _ioniq_5_transition_phase(desired_lateral_accel, desired_lateral_jerk)
  turn_in_weight = max(phase, 0.0)
  unwind_weight = max(-phase, 0.0)

  threshold_scale = 1.0 - (_ioniq_5_side_value(desired_lateral_accel, IONIQ_5_TURN_IN_THRESHOLD_REDUCTION_LEFT, IONIQ_5_TURN_IN_THRESHOLD_REDUCTION_RIGHT) *
                           envelope * turn_in_weight)
  threshold_scale += (_ioniq_5_side_value(desired_lateral_accel, IONIQ_5_UNWIND_THRESHOLD_INCREASE_LEFT, IONIQ_5_UNWIND_THRESHOLD_INCREASE_RIGHT) *
                      envelope * unwind_weight)
  return base_threshold * min(max(threshold_scale, 0.86), 1.18)


def get_ioniq_5_center_taper_scale(desired_lateral_accel: float, v_ego: float) -> float:
  speed_weight = _ioniq_5_sigmoid((v_ego - IONIQ_5_CENTER_TAPER_SPEED) / IONIQ_5_CENTER_TAPER_SPEED_WIDTH)
  center_weight = _ioniq_5_sigmoid((IONIQ_5_CENTER_TAPER_LAT - abs(desired_lateral_accel)) / IONIQ_5_CENTER_TAPER_LAT_WIDTH)
  reduction = IONIQ_5_CENTER_TAPER_MAX * speed_weight * center_weight
  return 1.0 - reduction
