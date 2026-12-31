"""Live preview of the detection on a video or camera, without Home Assistant.

    .venv/bin/python tools/preview.py video.mp4
    .venv/bin/python tools/preview.py video.mp4 --model data/model.onnx --threshold 0.5
    .venv/bin/python tools/preview.py 0                      # webcam
    .venv/bin/python tools/preview.py rtsp://user:password@address/stream

Drag to draw the zone. It is remembered separately for each source.
Keys: space = pause, + / - = threshold, c = clear the zone, q / Esc = quit.
"""

import argparse
import hashlib
import json
import platform
import sys
import threading
import time
from pathlib import Path

import cv2
import onnxruntime as ort
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "coop_tracker"))

from coop.detector import MODEL, Detector  # noqa: E402
from coop.logic import in_zone, roost_state  # noqa: E402

DATA = ROOT / "data"  # ignored by git
ZONES = DATA / "preview_zones.json"
WINDOW = "Coop Tracker"
GREEN, ORANGE, YELLOW, WHITE = (90, 220, 90), (60, 130, 255), (60, 210, 255), (255, 255, 255)
STATES = {"all": "All in the zone", "some": "Only some in the zone", "none": "None in the zone"}


class FileSource:
    """Plays at normal speed: frames the detector has no time for are skipped."""

    def __init__(self, capture):
        self.capture = capture
        self.fps = capture.get(cv2.CAP_PROP_FPS) or 25
        self.shown = 0
        self.started = time.monotonic()

    def resume(self):
        self.started = time.monotonic() - self.shown / self.fps

    def read(self):
        due = int((time.monotonic() - self.started) * self.fps)
        while self.shown < due and self.capture.grab():
            self.shown += 1
        ok, frame = self.capture.read()
        if ok:
            self.shown += 1
            return frame
        if self.shown == 0:
            return None
        self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)  # play in a loop
        self.shown = 0
        self.resume()
        ok, frame = self.capture.read()
        self.shown = int(ok)
        return frame if ok else None


class LiveSource:
    """Keeps only the newest camera frame so the picture does not lag behind."""

    def __init__(self, capture):
        self.capture = capture
        self.frame = None
        self.ended = False
        self.ready = threading.Condition()
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            ok, frame = self.capture.read()
            with self.ready:
                self.frame, self.ended = (frame, False) if ok else (None, True)
                self.ready.notify()
            if not ok:
                return

    def resume(self):
        pass

    def read(self):
        with self.ready:
            self.ready.wait_for(lambda: self.frame is not None or self.ended, timeout=15)
            frame, self.frame = self.frame, None
            return frame


def picture_area(frame):
    """Picture without black bars, which screen recordings have and which hurt detection."""
    gray = frame.mean(axis=2)
    cols = (gray.mean(axis=0) > 12).nonzero()[0]
    rows = (gray.mean(axis=1) > 12).nonzero()[0]
    h, w = gray.shape
    if len(cols) < w / 2 or len(rows) < h / 2:
        return 0, h, 0, w  # just a dark picture
    return int(rows[0]), int(rows[-1]) + 1, int(cols[0]), int(cols[-1]) + 1


class ZoneEditor:
    def __init__(self, source):
        # Hashed because a camera address may contain a password.
        self.key = hashlib.sha256(source.encode()).hexdigest()[:16]
        self.zone = self._load().get(self.key)
        self.start = None
        self.draft = None
        self.size = (1, 1)

    @staticmethod
    def _load():
        return json.loads(ZONES.read_text()) if ZONES.exists() else {}

    def set(self, zone):
        self.zone = zone
        ZONES.write_text(json.dumps(self._load() | {self.key: zone}))

    def mouse(self, event, x, y, flags, _):
        w, h = self.size
        x, y = min(1, max(0, x / w)), min(1, max(0, y / h))
        if event == cv2.EVENT_LBUTTONDOWN:
            self.start = (x, y)
        elif self.start and event in (cv2.EVENT_MOUSEMOVE, cv2.EVENT_LBUTTONUP):
            a, b = self.start
            self.draft = [min(a, x), min(b, y), max(a, x), max(b, y)]
            if event == cv2.EVENT_LBUTTONUP:
                x1, y1, x2, y2 = self.draft
                if x2 - x1 > 0.02 and y2 - y1 > 0.02:
                    self.set(self.draft)
                self.start = self.draft = None


def text(img, value, x, y, scale=0.6, color=WHITE):
    font = cv2.FONT_HERSHEY_SIMPLEX
    (w, h), below = cv2.getTextSize(value, font, scale, 1)
    cv2.rectangle(img, (x - 4, y - h - 4), (x + w + 4, y + below), (30, 30, 30), -1)
    cv2.putText(img, value, (x, y), font, scale, color, 1, cv2.LINE_AA)


def draw(frame, hens, zone, args, note):
    img = frame.copy()
    h, w = img.shape[:2]

    def rect(box, color, thickness):
        x1, y1, x2, y2 = (int(v * s) for v, s in zip(box, (w, h, w, h)))
        cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness)
        return x1, y1

    inside = 0
    for hen in hens:
        ok = bool(zone) and in_zone(hen.box, zone, args.overlap)
        inside += ok
        color = GREEN if ok else ORANGE
        x, y = rect(hen.box, color, 2)
        text(img, f"{hen.score:.0%}", x + 4, y + 18, 0.5, color)
    if zone:
        x, y = rect(zone, YELLOW, 2)
        text(img, "zone", x + 4, max(y - 6, 14), 0.5, YELLOW)
        state = roost_state(inside, len(hens), args.expected)
        text(img, STATES[state], 12, 30, 0.9, GREEN if state == "all" else WHITE)
        text(img, f"{inside} in the zone, {len(hens)} visible", 12, 62)
    else:
        text(img, "Drag to draw the zone", 12, 30, 0.8, YELLOW)
        text(img, f"{len(hens)} visible", 12, 62)
    text(img, note, 12, h - 12, 0.5)
    return img


def load_detector(cpu, model):
    if not cpu and platform.machine() == "arm64" and (
        "CoreMLExecutionProvider" in ort.get_available_providers()
    ):
        # CoreML would keep using the old model if a new one had the same path.
        version = hashlib.sha256(model.read_bytes()).hexdigest()[:12]
        cache = DATA / "coreml-cache" / version
        cache.mkdir(parents=True, exist_ok=True)
        print("Loading the model, the first time takes about 20 seconds…", flush=True)
        options = {"ModelFormat": "MLProgram", "ModelCacheDirectory": str(cache)}
        providers = [("CoreMLExecutionProvider", options), "CPUExecutionProvider"]
        return Detector(0, providers, model)
    return Detector(0, model=model)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("source", help="video, camera number or stream URL")
    parser.add_argument("--expected", type=int, default=0, help="number of hens (0 = unknown)")
    parser.add_argument("--threshold", type=float, default=0.2, help="detection threshold")
    parser.add_argument("--model", type=Path, default=MODEL, help="custom .onnx model")
    parser.add_argument("--overlap", type=float, default=0.5, help="part of the hen in the zone")
    parser.add_argument("--width", type=int, default=1280, help="maximum window width")
    parser.add_argument("--cpu", action="store_true", help="use only the CPU, like the app does")
    args = parser.parse_args()

    is_file = Path(args.source).is_file()
    if not is_file and not args.source.isdigit() and "://" not in args.source:
        sys.exit(f"The file does not exist: {args.source}")
    if not args.model.is_file():
        sys.exit(f"The model does not exist: {args.model}")
    DATA.mkdir(exist_ok=True)
    detector = load_detector(args.cpu, args.model)
    capture = cv2.VideoCapture(int(args.source) if args.source.isdigit() else args.source)
    if not capture.isOpened():
        sys.exit("The source cannot be opened. For a webcam, allow the terminal to access the camera.")
    source = FileSource(capture) if is_file else LiveSource(capture)

    first = source.read()
    if first is None:
        sys.exit("The source sends no picture.")
    top, bottom, left, right = area = picture_area(first)
    name = str(Path(args.source).resolve()) if is_file else args.source
    editor = ZoneEditor(f"{name} {area}")
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WINDOW, editor.mouse)

    frame, hens, paused, stale, took = None, [], False, False, 0.0
    while True:
        # The picture stands still while the zone is being drawn.
        frozen = frame is not None and (paused or editor.start is not None)
        if not frozen:
            frame = source.read()
            if frame is None:
                print("The video has ended.")
                break
            frame = frame[top:bottom, left:right]
            h, w = frame.shape[:2]
            if w > args.width:
                frame = cv2.resize(
                    frame, (args.width, h * args.width // w), interpolation=cv2.INTER_AREA
                )
            editor.size = (frame.shape[1], frame.shape[0])
        if not frozen or stale:
            started = time.monotonic()
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            hens = detector.detect_image(image, args.threshold)
            took, stale = time.monotonic() - started, False

        note = f"threshold {args.threshold:.0%} (+/-)   detection {took * 1000:.0f} ms"
        if paused:
            note += "   PAUZA"
        cv2.imshow(WINDOW, draw(frame, hens, editor.draft or editor.zone, args, note))

        key = cv2.waitKey(20 if frozen else 1) & 0xFF
        if key in (ord("q"), 27) or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            break
        if key == ord(" "):
            paused = not paused
        elif key == ord("c"):
            editor.set(None)
        elif key in (ord("+"), ord("="), ord("-")):
            step = -0.05 if key == ord("-") else 0.05
            args.threshold = round(min(0.95, max(0.05, args.threshold + step)), 2)
            stale = True
        if frozen and not paused and editor.start is None:
            source.resume()

    capture.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
