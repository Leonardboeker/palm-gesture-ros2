"""Self-check of finger modes and anchor -> velocity, without ROS."""
from palm_teleop.mapping import (axis_velocity, HOLD, mode_from_fingers,
                                 ModeFilter, RESET)


def test_mode_table():
    assert [mode_from_fingers(f) for f in (-1, 0, 1, 2, 3, 4, 7)] == \
        [HOLD, HOLD, RESET, 'x', 'y', 'z', HOLD]


def test_filter_needs_stable_readings():
    f = ModeFilter(stable=3)
    assert [f.update(m) for m in ['x', 'x', 'y', 'x', 'x', 'x']] == \
        [HOLD, HOLD, HOLD, HOLD, HOLD, 'x']


def test_at_anchor_stands_still():
    assert axis_velocity('y', 0.5, 0.52) == (0.0, 0.0, 0.0)


def test_only_chosen_axis_moves_and_up_is_plus():
    assert axis_velocity('x', 0.5, 0.3)[0] > 0.0
    vx, vy, vz = axis_velocity('z', 0.5, 0.8)
    assert vx == 0.0 and vy == 0.0 and vz < 0.0


def test_speed_is_limited():
    assert axis_velocity('y', 0.9, 0.0, max_speed=0.1) == (0.0, 0.1, 0.0)


def test_hold_reset_and_missing_values_stop():
    for mode, a, y in [(HOLD, 0.5, 0.0), (RESET, 0.5, 0.0), ('x', None, 0.1),
                       ('x', 0.5, None)]:
        assert axis_velocity(mode, a, y) == (0.0, 0.0, 0.0)
