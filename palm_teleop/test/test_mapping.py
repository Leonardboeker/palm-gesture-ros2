"""Self-check of palm -> velocity, without ROS or a camera."""
from palm_teleop.mapping import palm_to_velocity

REF = 0.2
CLOSED, NO_HAND, OPEN = 2, 0, 1


def test_centre_is_dead_zone():
    assert palm_to_velocity((0.55, 0.45, 0.21), OPEN, REF) == (0.0, 0.0, 0.0)


def test_right_and_up():
    vx, vy, vz = palm_to_velocity((0.9, 0.1, REF), OPEN, REF)
    assert vx == 0.0 and vy < 0.0 and vz > 0.0


def test_speed_is_limited():
    vx, vy, vz = palm_to_velocity((1.0, 0.0, REF * 3), OPEN, REF, max_speed=0.1)
    assert max(abs(vx), abs(vy), abs(vz)) <= 0.1 + 1e-12
    assert abs(vy) == 0.1


def test_closer_hand_moves_forward():
    assert palm_to_velocity((0.5, 0.5, REF * 1.6), OPEN, REF)[0] > 0.0
    assert palm_to_velocity((0.5, 0.5, REF * 0.5), OPEN, REF)[0] < 0.0


def test_fist_no_hand_and_missing_point_stop():
    far = (1.0, 0.0, REF * 2)
    for point, state in [(far, CLOSED), (far, NO_HAND), (None, OPEN), (far, 3)]:
        assert palm_to_velocity(point, state, REF) == (0.0, 0.0, 0.0)


def test_uncalibrated_stops():
    assert palm_to_velocity((1.0, 0.0, 0.3), OPEN, 0.0) == (0.0, 0.0, 0.0)
