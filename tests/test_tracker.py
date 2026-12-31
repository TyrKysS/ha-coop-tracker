import asyncio
from datetime import time

import pytest

pytest.importorskip("onnxruntime")

from coop import homeassistant
from coop.logic import ALL, Detection
from coop.settings import Settings, save
from coop.tracker import Tracker


class Detector:
    def detect(self, frame, threshold):
        return [Detection((0.1, 0.1, 0.2, 0.2), 0.9)]


class Output:
    error = None

    def __init__(self):
        self.states = []

    def use(self, helper):
        pass

    def publish(self, state):
        self.states.append(state)


def test_watches_only_in_the_window(tmp_path, monkeypatch):
    path = tmp_path / "s.json"
    save(path, Settings.parse({
        "camera": "camera.x", "zone": [0, 0, 0.5, 0.5], "checks": 1,
        "active_from": "16:00", "active_to": "18:00",
    }))
    snapshots = []

    async def snapshot(http, camera):
        snapshots.append(camera)
        if len(snapshots) == 1:
            raise OSError("camera is offline")
        return b"jpeg"

    async def scenario():
        now = time(12)
        monkeypatch.setattr(homeassistant, "snapshot", snapshot)
        monkeypatch.setattr(Tracker, "_now", staticmethod(lambda: now))
        monkeypatch.setattr(Tracker, "_pause", lambda self: 3600)
        output = Output()
        t = Tracker(path, Detector(), None, output)
        task = asyncio.create_task(t.run())

        async def step():
            t._wake.set()
            await asyncio.sleep(0.1)

        await asyncio.sleep(0.1)  # the first picture fails
        assert len(snapshots) == 1 and t.frame is None
        await step()  # so it tries again
        assert len(snapshots) == 2 and t.frame and not t.active
        await step()
        assert len(snapshots) == 2  # nothing more is downloaded
        assert set(output.states) == {None}
        now = time(16)
        await step()
        assert len(snapshots) == 3 and output.states[-1] == ALL
        now = time(18)
        await step()
        assert len(snapshots) == 3 and output.states[-1] is None
        assert t.status()["state"] is None
        task.cancel()

    asyncio.run(scenario())
