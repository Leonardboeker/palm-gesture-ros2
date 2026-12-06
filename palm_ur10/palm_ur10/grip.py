"""Grip detection from a stream of palm states (pure Python, no ROS)."""

OPEN, CLOSED = 1, 2


class GripDetector:
    """
    Report a grip when a stable OPEN is followed by a stable CLOSED.

    A state is stable after `stable_count` identical messages in a row.
    No hand (0) and unsure (3) are ignored in between, as in palm_listener.
    """

    def __init__(self, stable_count=3):
        self.stable_count = stable_count
        self.value = None
        self.run = 0
        self.last_stable = None

    def update(self, state):
        """Feed one /palm_state value; return True on a grip."""
        if state == self.value:
            self.run += 1
        else:
            self.value, self.run = state, 1
        if self.run != self.stable_count or state not in (OPEN, CLOSED):
            return False
        grip = state == CLOSED and self.last_stable == OPEN
        self.last_stable = state
        return grip
