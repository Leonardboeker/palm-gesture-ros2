"""
Finger count -> teleop mode, and hand motion -> tool velocity (pure, no ROS).

Mode table (thumb not counted, so the open hand is 4):
    no hand / fist  -> hold
    1 finger        -> reset (back to the start pose)
    2 / 3 / 4       -> move along base X / Y / Z
The hand's height when an axis mode starts is its anchor. Hand above the
anchor = plus, below = minus; staying at the anchor = standing still.
"""
HOLD, RESET = 'hold', 'reset'
MODES = {-1: HOLD, 0: HOLD, 1: RESET, 2: 'x', 3: 'y', 4: 'z'}
AXES = ('x', 'y', 'z')


def mode_from_fingers(fingers):
    """Map /palm_fingers to a mode; anything unknown holds."""
    return MODES.get(fingers, HOLD)


class ModeFilter:
    """A mode counts only after `stable` equal readings in a row."""

    def __init__(self, stable=4):
        self.stable = stable
        self.candidate, self.count = HOLD, 0
        self.mode = HOLD

    def update(self, mode):
        """Feed one reading; return the stable mode."""
        if mode == self.candidate:
            self.count += 1
        else:
            self.candidate, self.count = mode, 1
        if self.count >= self.stable:
            self.mode = mode
        return self.mode


def axis_velocity(mode, anchor_y, y, dead_zone=0.04, full=0.25,
                  max_speed=0.1):
    """
    Return (vx, vy, vz) in m/s in the base frame; only the mode's axis moves.

    anchor_y, y: image heights 0..1 (0 = top). Up from the anchor = plus.
    `full` is the hand travel (in image heights) that gives max_speed.
    """
    if mode not in AXES or anchor_y is None or y is None:
        return 0.0, 0.0, 0.0
    d = anchor_y - y
    if abs(d) <= dead_zone:
        speed = 0.0
    else:
        speed = max_speed * min(1.0, (abs(d) - dead_zone) / (full - dead_zone))
        speed = speed if d > 0 else -speed
    v = [0.0, 0.0, 0.0]
    v[AXES.index(mode)] = speed
    return tuple(v)
