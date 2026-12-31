from datetime import time

import pytest

from coop.logic import (
    ALL,
    NONE,
    SOME,
    Debouncer,
    Detection,
    in_window,
    in_zone,
    one_box_per_hen,
    roost_state,
    seconds_until,
)
from coop.output import OPTIONS, helper_language
from coop.settings import Settings, load, save

ZONE = (0.0, 0.0, 0.5, 0.5)


@pytest.mark.parametrize(
    ("inside", "total", "expected", "state"),
    [
        (0, 0, 0, NONE),
        (0, 3, 3, NONE),
        (1, 3, 3, SOME),
        (3, 3, 0, ALL),
        (3, 3, 3, ALL),
        (3, 3, 4, SOME),  # one hen is not visible at all
        (4, 5, 4, SOME),  # somebody is still walking around
    ],
)
def test_roost_state(inside, total, expected, state):
    assert roost_state(inside, total, expected) == state


def test_in_zone():
    assert in_zone((0.1, 0.1, 0.2, 0.2), ZONE, 0.5)
    assert not in_zone((0.6, 0.6, 0.7, 0.7), ZONE, 0.5)
    assert in_zone((0.4, 0.1, 0.55, 0.2), ZONE, 0.5)
    assert not in_zone((0.4, 0.1, 0.55, 0.2), ZONE, 0.8)


def test_one_box_per_hen():
    a = Detection((0.0, 0.0, 0.2, 0.2), 0.3)
    b = Detection((0.3, 0.0, 0.5, 0.2), 0.25)
    c = Detection((0.6, 0.0, 0.8, 0.2), 0.8)
    group = Detection((0.0, 0.0, 0.5, 0.21), 0.4)
    duplicate = Detection((0.6, 0.0, 0.8, 0.15), 0.5)
    fragment = Detection((0.25, 0.3, 0.3, 0.35), 0.6)
    hens = one_box_per_hen([a, b, c, group, duplicate, fragment])
    assert sorted(hens, key=lambda d: d.box) == [a, b, c]


def test_debounce_ignores_flicker():
    d = Debouncer()
    assert [d.update(s, 2) for s in (ALL, ALL, SOME, ALL, SOME, SOME)] == [
        None, ALL, ALL, ALL, ALL, SOME,
    ]


@pytest.mark.parametrize(
    "bad",
    [
        [],
        {"camera": "light.x"},
        {"helper": "input_boolean.x"},
        {"camera": "camera.x/../../config"},
        {"zone": [0, 0, 2, 1]},
        {"zone": [0.5, 0.5, 0.2, 0.2]},
        {"interval": 0},
        {"expected": "3"},
        {"active_from": "16:00"},
        {"active_from": "16:00", "active_to": "16:00"},
        {"active_from": "16:00", "active_to": "24:00"},
    ],
)
def test_settings_reject(bad):
    with pytest.raises(ValueError):
        Settings.parse(bad)


@pytest.mark.parametrize(
    ("now", "start", "end", "active"),
    [
        (time(3), "", "", True),
        (time(15, 59, 59), "16:00", "18:00", False),
        (time(16), "16:00", "18:00", True),
        (time(18), "16:00", "18:00", False),
        (time(23), "22:00", "01:00", True),
        (time(0, 30), "22:00", "01:00", True),
        (time(12), "22:00", "01:00", False),
    ],
)
def test_in_window(now, start, end, active):
    assert in_window(now, start, end) == active


def test_seconds_until():
    assert seconds_until(time(15, 59, 30), "16:00") == 30
    assert seconds_until(time(23, 0), "01:00") == 7200


def test_helper_language():
    for language, texts in OPTIONS.items():
        assert helper_language(["extra", *texts.values()]) == language
        assert helper_language(list(texts.values())[1:]) is None


def test_settings_roundtrip(tmp_path):
    s = Settings.parse({"camera": "camera.kurnik_1", "zone": [0, 0, 0.5, 0.5],
                        "active_from": "16:00", "active_to": "18:00"})
    save(tmp_path / "s.json", s)
    assert load(tmp_path / "s.json") == s
