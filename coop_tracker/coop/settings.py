"""Settings edited in the web UI and kept in /data."""

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .logic import Box


@dataclass(frozen=True)
class Settings:
    camera: str = ""
    helper: str = ""  # input_select that receives the result
    zone: Box | None = None
    expected: int = 0  # 0 = flock size unknown
    interval: int = 10  # seconds between checks
    threshold: float = 0.2  # minimum detection score
    min_overlap: float = 0.5  # share of the hen that must be inside the zone
    checks: int = 3  # equal results in a row needed to change state
    active_from: str = ""  # HH:MM in local time, both empty = watch all the time
    active_to: str = ""

    @classmethod
    def parse(cls, data: Any) -> "Settings":
        """Validate untrusted input. Raises ValueError."""
        if not isinstance(data, dict):
            raise ValueError("settings must be an object")

        def number(key: str, kind: type, low: float, high: float) -> Any:
            value = data.get(key, getattr(cls, key))
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{key} must be a number")
            if not low <= value <= high:
                raise ValueError(f"{key} must be between {low} and {high}")
            return kind(value)

        def entity(key: str, domain: str) -> str:
            value = data.get(key, "")
            if not isinstance(value, str) or (
                value and not re.fullmatch(rf"{domain}\.[a-z0-9_]+", value)
            ):
                raise ValueError(f"{key} must be an entity from {domain}")
            return value

        def clock(key: str) -> str:
            value = data.get(key, "")
            if not isinstance(value, str) or (
                value and not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", value)
            ):
                raise ValueError(f"{key} must be a time as HH:MM")
            return value

        active_from, active_to = clock("active_from"), clock("active_to")
        if bool(active_from) != bool(active_to) or (
            active_from and active_from == active_to
        ):
            raise ValueError("active_from and active_to must be two different times")

        zone = data.get("zone")
        if zone is not None:
            if (
                not isinstance(zone, (list, tuple))
                or len(zone) != 4
                or not all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in zone)
                or zone[2] - zone[0] < 0.01
                or zone[3] - zone[1] < 0.01
            ):
                raise ValueError("zone must be [x1, y1, x2, y2] between 0 and 1")
            zone = tuple(float(v) for v in zone)

        return cls(
            camera=entity("camera", "camera"),
            helper=entity("helper", "input_select"),
            zone=zone,
            expected=number("expected", int, 0, 200),
            interval=number("interval", int, 2, 3600),
            threshold=number("threshold", float, 0.05, 0.95),
            min_overlap=number("min_overlap", float, 0.05, 1),
            checks=number("checks", int, 1, 60),
            active_from=active_from,
            active_to=active_to,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load(path: Path) -> Settings:
    return Settings.parse(json.loads(path.read_text())) if path.exists() else Settings()


def save(path: Path, settings: Settings) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(settings.to_dict()))
    os.replace(tmp, path)
