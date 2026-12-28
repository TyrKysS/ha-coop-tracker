"""Hen detection with D-FINE (Objects365) on ONNX Runtime."""

import io
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image

from .logic import Detection, iou

MODEL = Path(__file__).parent.parent / "model" / "detector.onnx"
SIZE = 640
# Objects365: wild bird, duck, pigeon, chicken, goose, parrot. Inside a coop every
# bird is a hen, and accepting similar classes helps with poor infrared images.
BIRD_CLASSES = [57, 137, 165, 222, 242, 320]
DUPLICATE_IOU = 0.55


class Detector:
    def __init__(self) -> None:
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2  # leave CPU for Home Assistant
        opts.log_severity_level = 3
        self._session = ort.InferenceSession(
            MODEL, opts, providers=["CPUExecutionProvider"]
        )

    def detect(self, jpeg: bytes, threshold: float) -> list[Detection]:
        image = Image.open(io.BytesIO(jpeg)).convert("RGB")
        image = image.resize((SIZE, SIZE), Image.Resampling.BILINEAR)
        pixels = np.asarray(image, dtype=np.float32).transpose(2, 0, 1)[None] / 255
        logits, boxes = self._session.run(None, {"images": pixels})

        scores = (1 / (1 + np.exp(-logits[0][:, BIRD_CLASSES]))).max(axis=1)
        found: list[Detection] = []
        for i in np.argsort(-scores):
            if scores[i] < threshold:
                break
            cx, cy, w, h = (float(v) for v in boxes[0][i])
            box = (
                max(0.0, cx - w / 2),
                max(0.0, cy - h / 2),
                min(1.0, cx + w / 2),
                min(1.0, cy + h / 2),
            )
            if all(iou(box, d.box) < DUPLICATE_IOU for d in found):
                found.append(Detection(box, float(scores[i])))
        return found
