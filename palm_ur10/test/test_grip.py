"""Self-check of the grip rule (no ROS, no robot)."""
from palm_ur10.grip import GripDetector


def grips(seq, stable_count=3):
    g = GripDetector(stable_count)
    return sum(g.update(s) for s in seq)


def test_open_then_closed_is_one_grip():
    assert grips([1, 1, 1, 2, 2, 2]) == 1


def test_flicker_is_no_grip():
    assert grips([1, 2, 1, 2, 1, 2]) == 0


def test_closed_without_open_is_no_grip():
    assert grips([2, 2, 2, 2, 2]) == 0


def test_unsure_in_between_is_ignored():
    assert grips([1, 1, 1, 3, 3, 3, 2, 2, 2]) == 1


def test_holding_fist_counts_once():
    assert grips([1, 1, 1] + [2] * 30) == 1


def test_two_grips():
    assert grips([1, 1, 1, 2, 2, 2, 0, 0, 0, 1, 1, 1, 2, 2, 2]) == 2
