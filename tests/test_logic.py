import pytest

from coop.logic import ALL, NONE, SOME, Debouncer, in_zone, roost_state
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
        {"camera": "camera.x/../../config"},
        {"zone": [0, 0, 2, 1]},
        {"zone": [0.5, 0.5, 0.2, 0.2]},
        {"interval": 0},
        {"expected": "3"},
    ],
)
def test_settings_reject(bad):
    with pytest.raises(ValueError):
        Settings.parse(bad)


def test_settings_roundtrip(tmp_path):
    s = Settings.parse({"camera": "camera.kurnik_1", "zone": [0, 0, 0.5, 0.5]})
    save(tmp_path / "s.json", s)
    assert load(tmp_path / "s.json") == s
