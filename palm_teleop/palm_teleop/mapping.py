"""
Palm point + palm state -> tool velocity (pure, no ROS).

The image centre is "stand still". Moving the hand away from it moves the
tool in that direction, faster the farther the hand is. A dead zone around
the centre keeps the robot still while the hand shakes a little.
"""
OPEN = 1


def axis(error, dead_zone, max_speed):
    """Map an offset in -0.5..0.5 to a speed in -max_speed..max_speed."""
    size = abs(error)
    if size <= dead_zone:
        return 0.0
    scaled = min(1.0, (size - dead_zone) / (0.5 - dead_zone))
    return max_speed * scaled * (1.0 if error > 0 else -1.0)


def palm_to_velocity(point, state, size_ref, dead_zone=0.1, max_speed=0.15):
    """
    Return (vx, vy, vz) in m/s in the robot base frame.

    point: (x, y, size) from /palm_point, image coords 0..1, or None.
    state: /palm_state; anything but OPEN (fist, no hand, unsure) stops.
    size_ref: palm size that means "no forward/back motion".
    Image right -> base -y, image up -> base +z, hand closer -> base +x.
    """
    if point is None or state != OPEN or size_ref <= 0:
        return 0.0, 0.0, 0.0
    x, y, size = point
    vy = -axis(x - 0.5, dead_zone, max_speed)
    vz = -axis(y - 0.5, dead_zone, max_speed)       # image y grows downwards
    # Size ratio around 1.0; 0.5 of ratio change counts as a full deflection.
    vx = axis((size / size_ref - 1.0) / 2.0, dead_zone, max_speed)
    return vx, vy, vz
