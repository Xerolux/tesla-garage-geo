"""One crossing per journey. Never queue a retry after a veto."""

from dataclasses import dataclass
from datetime import datetime, time
from math import asin, cos, isfinite, radians, sin, sqrt


def distance(home, position):
    lat, lon, other, east = map(float, (*home, *position))
    if not (
        abs(lat) <= 90 and abs(other) <= 90 and abs(lon) <= 180 and abs(east) <= 180
    ):
        raise ValueError("invalid coordinates")
    a = (
        sin(radians(other - lat) / 2) ** 2
        + cos(radians(lat)) * cos(radians(other)) * sin(radians(east - lon) / 2) ** 2
    )
    return 12742000 * asin(sqrt(min(1, a)))


def in_window(now, start, end):
    if not start and not end:
        return True
    if not start or not end:
        return False
    a, b = time.fromisoformat(start), time.fromisoformat(end)
    return a <= now <= b if a <= b else now >= a or now <= b


@dataclass
class Journey:
    near: bool | None = None
    previous: float | None = None
    stamp: datetime | None = None
    pending: datetime | None = None
    direction: str = "unknown"
    reason: str = "initial"
    gate_change: datetime | None = None

    def observe(self, meters, accuracy, stamp, now, gate_change, config, speed):
        inner = config.get("open_radius") or config.get("radius", 30)
        outer = config.get("close_radius") or inner + 10
        if not (0 < inner < outer and isfinite(outer) and 0 <= accuracy < inner):
            raise ValueError("invalid radii or accuracy")
        if self.stamp and not 0 <= (stamp - self.stamp).total_seconds() <= 60:
            self.near = self.pending = self.previous = None
            self.direction = "unknown"
        fresh = stamp != self.stamp
        self.stamp = stamp
        if fresh and self.previous is not None:
            delta = meters - self.previous
            self.direction = (
                "approaching"
                if delta < -1
                else "leaving"
                if delta > 1
                else "stationary"
            )
        self.previous = meters
        inside = meters + accuracy <= inner
        outside = meters - accuracy > outer
        if self.near is None:
            if inside or outside:
                self.near = inside
            self.reason = "baseline"
            return None
        if (self.near and outside) or (not self.near and inside):
            self.near = inside
            self.pending = now
            self.gate_change = gate_change
            if config.get("require_moving") and not (
                isfinite(float(speed)) and float(speed) > 1
            ):
                self.pending = None
                self.reason = "no_motion"
                return None
        if self.pending is None:
            self.reason = "steady"
            return None
        if self.gate_change != gate_change or not (inside if self.near else outside):
            self.pending = None
            self.reason = (
                "gate_changed"
                if self.gate_change != gate_change
                else "uncertain_position"
            )
            return None
        action = "open" if self.near else "close"
        delay = config.get(action + "_delay", 5 if self.near else 10)
        elapsed = (now - self.pending).total_seconds()
        if elapsed > delay + 60:
            self.pending = None
            self.reason = "expired"
            return None
        if elapsed < delay or not fresh or stamp <= self.pending:
            self.reason = "awaiting_confirmation"
            return None
        self.pending = None
        self.reason = action
        return action
