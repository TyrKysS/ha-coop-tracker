"""Turns detections into a roost state. No I/O, so it is easy to test."""

from dataclasses import dataclass
from datetime import time
from statistics import median

ALL, SOME, NONE = "all", "some", "none"

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 as fractions of the image


@dataclass(frozen=True)
class Detection:
    box: Box
    score: float


def _intersection(a: Box, b: Box) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _area(b: Box) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def iou(a: Box, b: Box) -> float:
    inter = _intersection(a, b)
    return inter / (_area(a) + _area(b) - inter) if inter else 0.0


def _coverage(a: Box, b: Box) -> float:
    """Share of the smaller box that lies inside the other one."""
    smaller = min(_area(a), _area(b))
    return _intersection(a, b) / smaller if smaller else 0.0


def _is_group(box: Detection, others: list[Detection]) -> bool:
    """True for a box drawn around several hens that also have their own boxes."""
    members = [
        o.box
        for o in others
        if _area(o.box) < 0.7 * _area(box.box)
        and _coverage(o.box, box.box) > 0.8
        and o.score >= 0.5 * box.score
    ]
    return any(
        iou(a, b) < 0.2 for i, a in enumerate(members) for b in members[:i]
    )


def one_box_per_hen(found: list[Detection]) -> list[Detection]:
    """Removes duplicates, boxes around whole groups and small fragments.

    Seen from above the model is unsure about hens with their heads down, so the
    threshold has to be low, which also lets these extra boxes through.
    """
    unique: list[Detection] = []
    for d in sorted(found, key=lambda d: -d.score):
        if all(iou(d.box, k.box) < 0.55 for k in unique):
            unique.append(d)

    hens: list[Detection] = []
    for d in unique:
        if not _is_group(d, unique) and all(_coverage(d.box, k.box) < 0.7 for k in hens):
            hens.append(d)

    if len(hens) >= 3:
        typical = median(_area(d.box) for d in hens)
        hens = [d for d in hens if _area(d.box) >= 0.3 * typical]
    return hens


def in_zone(box: Box, zone: Box, min_overlap: float) -> bool:
    """True when at least min_overlap of the hen's box lies inside the zone."""
    area = _area(box)
    return area > 0 and _intersection(box, zone) / area >= min_overlap


def roost_state(inside: int, total: int, expected: int) -> str:
    """The three states are mutually exclusive.

    "all" is deliberately strict because it may close a door: no hen may be seen
    outside the zone and, if the flock size is known, all of them must be counted.
    """
    if inside == 0:
        return NONE
    if inside == total and inside >= expected:
        return ALL
    return SOME


def in_window(now: time, start: str, end: str) -> bool:
    """True when the hens should be watched. Without a window it is always.

    The window may cross midnight. The start belongs to it, the end does not.
    """
    if not start:
        return True
    a, b = time.fromisoformat(start), time.fromisoformat(end)
    return a <= now < b if a < b else now >= a or now < b


def seconds_until(now: time, clock: str) -> int:
    target = time.fromisoformat(clock)
    minutes = (target.hour - now.hour) * 60 + target.minute - now.minute
    return (minutes * 60 - now.second) % 86400


class Debouncer:
    """Accepts a new state only after it was seen `checks` times in a row."""

    def __init__(self) -> None:
        self.state: str | None = None
        self._candidate: str | None = None
        self._count = 0

    def reset(self) -> None:
        self.__init__()

    def update(self, raw: str, checks: int) -> str | None:
        self._count = self._count + 1 if raw == self._candidate else 1
        self._candidate = raw
        if self._count >= checks:
            self.state = raw
        return self.state
