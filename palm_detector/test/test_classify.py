"""Self-check of the open/closed rule with synthetic landmarks (no camera)."""
from palm_detector.palm_detector_node import classify, CLOSED, NO_HAND, OPEN, palm_point


def hand(extended):
    """
    21 landmarks, wrist at origin, fingers pointing up (-y).

    PIP at distance 0.5; tip at 1.0 when extended, 0.3 when curled.
    """
    pts = [(0.0, 0.0)] * 21
    for i, (tip, pip) in enumerate([(8, 6), (12, 10), (16, 14), (20, 18)]):
        x = -0.15 + 0.1 * i
        pts[pip] = (x, -0.5)
        pts[tip] = (x, -1.0 if extended[i] else -0.3)
    return pts


def test_open():
    assert classify(hand([1, 1, 1, 1])) == OPEN


def test_closed():
    assert classify(hand([0, 0, 0, 0])) == CLOSED


def test_rotated_open_hand_is_still_open():
    rotated = [(y, x) for x, y in hand([1, 1, 1, 1])]  # hand pointing sideways
    assert classify(rotated) == OPEN


def test_no_hand():
    assert classify(None) == NO_HAND


def test_palm_point_same_for_open_and_fist():
    """Curling the fingers must not move the palm point."""
    hand_open, fist = hand([1, 1, 1, 1]), hand([0, 0, 0, 0])
    for pts in (hand_open, fist):
        for k in (5, 9, 13, 17):
            pts[k] = (-0.15 + 0.1 * [5, 9, 13, 17].index(k), -0.3)
    assert palm_point(hand_open) == palm_point(fist)
    x, y, size = palm_point(hand_open)
    assert abs(x) < 1e-9 and abs(y - (-0.24)) < 1e-9
    assert abs(size - 0.3041) < 1e-3
