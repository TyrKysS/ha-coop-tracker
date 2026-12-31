"""The main loop: snapshot, detect, decide, publish."""

import asyncio
import logging
import time
from datetime import datetime
from datetime import time as clock
from pathlib import Path
from typing import Any

import aiohttp
from PIL import UnidentifiedImageError

from . import homeassistant, settings
from .detector import Detector
from .logic import (
    Debouncer,
    Detection,
    in_window,
    in_zone,
    roost_state,
    seconds_until,
)
from .output import HelperOutput

log = logging.getLogger(__name__)
MAX_FAILURES = 3  # failed snapshots in a row before the result becomes unavailable


class Tracker:
    def __init__(
        self,
        path: Path,
        detector: Detector,
        http: aiohttp.ClientSession,
        output: HelperOutput,
    ) -> None:
        self._path = path
        self._detector = detector
        self._http = http
        self._output = output
        self._wake = asyncio.Event()
        self._debounce = Debouncer()
        self._failures = 0
        self._preview = True  # one picture is needed even outside the watched hours
        self.settings = settings.load(path)
        self.active = True
        output.use(self.settings.helper)
        self.frame: bytes | None = None
        self.detections: list[Detection] = []
        self.seq = 0
        self.checked_at: float | None = None
        self.error: str | None = None

    def update_settings(self, new: settings.Settings) -> None:
        settings.save(self._path, new)
        if new.camera != self.settings.camera:
            self.frame, self.detections, self.checked_at = None, [], None
        self.settings = new
        self._output.use(new.helper)
        self._restart()

    def use_detector(self, detector: Detector) -> None:
        self._detector = detector
        self._restart()

    def _restart(self) -> None:
        """Forget earlier results, they no longer say anything about the new ones."""
        self._debounce.reset()
        self._failures = 0
        self._preview = True
        self._output.publish(None)
        self._wake.set()

    def _hens(self) -> list[dict[str, Any]]:
        s = self.settings
        return [
            {
                "box": d.box,
                "score": round(d.score, 2),
                "inside": bool(s.zone and in_zone(d.box, s.zone, s.min_overlap)),
            }
            for d in self.detections
        ]

    def status(self) -> dict[str, Any]:
        return {
            "settings": self.settings.to_dict(),
            "state": self._debounce.state,
            "active": self.active,
            "hens": self._hens(),
            "seq": self.seq,
            "has_frame": self.frame is not None,
            "checked_at": self.checked_at,
            "error": self.error,
            "helper_error": self._output.error,
        }

    async def run(self) -> None:
        while True:
            self._wake.clear()
            s = self.settings
            self._set_active(in_window(self._now(), s.active_from, s.active_to))
            if s.camera and (self.active or self._preview):
                await self._check()
            try:
                await asyncio.wait_for(self._wake.wait(), self._pause())
            except TimeoutError:
                pass

    @staticmethod
    def _now() -> clock:
        return datetime.now().time()

    def _pause(self) -> int:
        """Seconds to the next check, but never past a change of the watched hours."""
        s = self.settings
        if not s.active_from:
            return s.interval
        if self.active:
            return min(s.interval, seconds_until(self._now(), s.active_to) + 1)
        return min(60, seconds_until(self._now(), s.active_from) + 1)

    def _set_active(self, active: bool) -> None:
        if active != self.active:
            log.info("Watching the hens" if active else "Outside the watched hours")
            self._failures, self.error = 0, None
        self.active = active
        if not active:
            self._debounce.reset()
            self._output.publish(None)

    async def _check(self) -> None:
        s, detector = self.settings, self._detector
        try:
            frame = await homeassistant.snapshot(self._http, s.camera)
            found = await asyncio.to_thread(detector.detect, frame, s.threshold)
        except (aiohttp.ClientError, TimeoutError, UnidentifiedImageError, OSError) as e:
            if s is not self.settings or detector is not self._detector:
                return
            self._failures += 1
            self.error = str(e) or type(e).__name__
            log.warning("Camera %s: %s", s.camera, self.error)
            if self._failures >= MAX_FAILURES:
                self._debounce.reset()
                self._output.publish(None)
            return
        if s is not self.settings or detector is not self._detector:
            return  # settings or the model changed meanwhile, this result is no longer valid

        self._failures, self.error, self._preview = 0, None, False
        self.frame, self.detections = frame, found
        self.seq += 1
        self.checked_at = time.time()
        if s.zone is None or not self.active:
            return

        inside = sum(h["inside"] for h in self._hens())
        previous = self._debounce.state
        raw = roost_state(inside, len(found), s.expected)
        state = self._debounce.update(raw, s.checks)
        log.debug("inside=%s visible=%s raw=%s state=%s", inside, len(found), raw, state)
        if state is None:
            return
        if state != previous:
            log.info("Roost state: %s", state)
        self._output.publish(state)
