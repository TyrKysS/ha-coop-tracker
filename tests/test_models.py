import shutil

import pytest
from onnxruntime.datasets import get_example
from PIL import Image

from coop.detector import MODEL
from coop.models import ModelStore


def works(detector):
    return detector.detect_image(Image.new("RGB", (640, 360)), 0.5) == []


def test_default_model(tmp_path):
    store = ModelStore(tmp_path)
    assert works(store.load())
    assert store.status() == {"uploaded_at": None, "failed": False}


def test_install_survives_restart_and_reset(tmp_path):
    store = ModelStore(tmp_path)
    shutil.copy(MODEL, store.upload)
    assert works(store.install())

    store = ModelStore(tmp_path)
    assert works(store.load())
    assert store.status()["uploaded_at"] and not store.failed

    assert works(store.reset())
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("content", ["garbage", "truncated", "another model"])
def test_refused_model_keeps_the_current_one(tmp_path, content):
    store = ModelStore(tmp_path)
    shutil.copy(MODEL, store.upload)
    store.install()
    store.upload.write_bytes(
        {
            "garbage": lambda: b"not a model",
            "truncated": lambda: MODEL.read_bytes()[:1_000_000],
            "another model": lambda: open(get_example("sigmoid.onnx"), "rb").read(),
        }[content]()
    )
    with pytest.raises(ValueError):
        store.install()
    assert (tmp_path / "custom_model.onnx").stat().st_size == MODEL.stat().st_size


def test_broken_model_falls_back_to_default(tmp_path):
    (tmp_path / "custom_model.onnx").write_bytes(b"broken")
    store = ModelStore(tmp_path)
    assert works(store.load())
    assert store.status()["failed"]
    assert works(store.reset())
    assert not store.failed
