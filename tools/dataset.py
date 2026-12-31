"""Prepares pictures for training. Everything stays local in data/.

    .venv/bin/python tools/dataset.py prepare video.mp4 --hens 4
    .venv/bin/python tools/dataset.py check

`prepare` chooses varied frames from the video and suggests boxes.
`check` shows them one by one for correction. Every hen should have exactly one box
around its whole visible body.

Controls:
    drag               new box
    right button       delete the box under the cursor
    space / Enter      the picture is correct, next
    b                  back
    k                  take the boxes from the previous picture
    x                  leave the picture out
    q / Esc            quit (everything is saved continuously)
"""

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from preview import DATA, GREEN, MODEL, WHITE, YELLOW, load_detector, picture_area, text

from coop.logic import Detection, one_box_per_hen

DATASET = DATA / "dataset"
LABELS = DATASET / "labels.json"
WINDOW = "Check pictures"
WORKERS = 4
WIDTH = 1280
CANDIDATE_SCORE = 0.1
SURE_SCORE = 0.3


def load():
    return json.loads(LABELS.read_text()) if LABELS.exists() else {}


def save(labels):
    tmp = LABELS.with_suffix(".tmp")
    tmp.write_text(json.dumps(labels, indent=1))
    os.replace(tmp, LABELS)


def read_frames(video, indices):
    """Yields (index, cropped frame), each worker reads its own part of the video."""
    probe = cv2.VideoCapture(video)
    probe.set(cv2.CAP_PROP_POS_FRAMES, indices[len(indices) // 2])
    ok, frame = probe.read()
    if not ok:
        sys.exit("The video cannot be read.")
    top, bottom, left, right = picture_area(frame)

    def part(chunk):
        capture, out = cv2.VideoCapture(video), []
        for i in chunk:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(i))
            ok, frame = capture.read()
            if ok:
                frame = frame[top:bottom, left:right]
                height = frame.shape[0] * WIDTH // frame.shape[1]
                out.append((int(i), cv2.resize(frame, (WIDTH, height), interpolation=cv2.INTER_AREA)))
        return out

    with ThreadPoolExecutor(WORKERS) as pool:
        for done in pool.map(part, np.array_split(indices, WORKERS)):
            yield from done


def varied(frames):
    """Drops phone overlays and frames in which nothing moved since the last one."""
    small = np.stack([cv2.resize(f, (96, 54), interpolation=cv2.INTER_AREA) for _, f in frames])
    small = small.astype(np.float32).mean(axis=3)
    background = np.median(small, axis=0)
    foreign = (np.abs(small - background) > 40).mean(axis=(1, 2)) > 0.12
    kept, last = [], None
    for frame, thumb, skip in zip(frames, small, foreign):
        if skip:
            continue
        if last is None or (np.abs(thumb - last) > 20).mean() > 0.01:
            kept.append(frame)
            last = thumb
    print(f"Left out {int(foreign.sum())} foreign and {len(frames) - int(foreign.sum()) - len(kept)} "
          f"nearly identical frames, {len(kept)} remain.")
    return kept


def propose(detector, frame, hens):
    """Boxes found in the picture or in its mirror image, at most one per hen."""
    found = []
    for mirrored in (False, True):
        view = frame[:, ::-1] if mirrored else frame
        image = Image.fromarray(cv2.cvtColor(view, cv2.COLOR_BGR2RGB))
        for d in detector.detect_image(image, CANDIDATE_SCORE):
            x1, y1, x2, y2 = d.box
            found.append(Detection((1 - x2, y1, 1 - x1, y2) if mirrored else d.box, d.score))
    return one_box_per_hen(found)[:hens]


def prepare(args):
    video = str(Path(args.video).resolve())
    probe = cv2.VideoCapture(video)
    total, fps = probe.get(cv2.CAP_PROP_FRAME_COUNT), probe.get(cv2.CAP_PROP_FPS)
    if not probe.isOpened() or not total or not fps:
        sys.exit(f"The video cannot be opened: {args.video}")
    indices = np.arange(0, total - fps * args.skip_end, fps * args.every).astype(int)
    print(f"Reading {len(indices)} frames…", flush=True)
    frames = varied(list(read_frames(video, indices)))

    detector = load_detector(False, args.model)
    proposals = [(i, f, propose(detector, f, args.hens)) for i, f in frames]
    # Half of the set are frames the model struggles with, the rest is spread evenly.
    unsure = [
        len(boxes) < args.hens or min(d.score for d in boxes) < SURE_SCORE
        for _, _, boxes in proposals
    ]
    hard = [n for n, u in enumerate(unsure) if u]
    easy = [n for n, u in enumerate(unsure) if not u]

    def spread(items, count):
        if len(items) <= count:
            return items
        return [items[n] for n in np.linspace(0, len(items) - 1, count).astype(int)]

    chosen_easy = spread(easy, max(args.count // 2, args.count - len(hard)))
    chosen = sorted(chosen_easy + spread(hard, args.count - len(chosen_easy)))

    (DATASET / "images").mkdir(parents=True, exist_ok=True)
    labels = load()
    prefix = "".join(c if c.isalnum() else "_" for c in Path(video).stem)
    added = 0
    for n in chosen:
        i, frame, boxes = proposals[n]
        name = f"{prefix}_{i:07d}.jpg"
        if name in labels:
            continue  # never overwrite checked work
        cv2.imwrite(str(DATASET / "images" / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
        labels[name] = {
            "boxes": [[round(v, 5) for v in d.box] for d in boxes],
            "unsure": unsure[n],
            "status": "new",
        }
        added += 1
    save(labels)
    print(f"Added {added} pictures, {sum(unsure[n] for n in chosen)} of them uncertain. "
          f"Total in the dataset: {len(labels)}.")


class Checker:
    def __init__(self, labels):
        self.labels = labels
        self.names = sorted(labels)
        self.n = next((k for k, x in enumerate(self.names) if labels[x]["status"] == "new"), 0)
        self.start = self.draft = None
        self.size = (1, 1)

    @property
    def item(self):
        return self.labels[self.names[self.n]]

    def edited(self):
        save(self.labels)

    def mouse(self, event, x, y, flags, _):
        w, h = self.size
        if y >= h and self.start is None:
            return  # the strip with controls
        x, y = min(1, max(0, x / w)), min(1, max(0, y / h))
        boxes = self.item["boxes"]
        if event == cv2.EVENT_LBUTTONDOWN:
            self.start = (x, y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            under = [b for b in boxes if b[0] <= x <= b[2] and b[1] <= y <= b[3]]
            if under:
                boxes.remove(min(under, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])))
                self.edited()
        elif self.start and event in (cv2.EVENT_MOUSEMOVE, cv2.EVENT_LBUTTONUP):
            a, b = self.start
            self.draft = [min(a, x), min(b, y), max(a, x), max(b, y)]
            if event == cv2.EVENT_LBUTTONUP:
                x1, y1, x2, y2 = self.draft
                if x2 - x1 > 0.01 and y2 - y1 > 0.01:
                    boxes.append([round(v, 5) for v in self.draft])
                    self.edited()
                self.start = self.draft = None

    def finish(self, status):
        self.item["status"] = status
        self.edited()
        self.move(1)

    def move(self, step):
        self.n = min(len(self.names) - 1, max(0, self.n + step))
        self.start = self.draft = None

    def key(self, key):
        if key in (ord(" "), 13):
            self.finish("ok")
        elif key == ord("x"):
            self.finish("skip")
        elif key == ord("b"):
            self.move(-1)
        elif key == ord("k") and self.n > 0:
            previous = self.labels[self.names[self.n - 1]]["boxes"]
            self.item["boxes"] = [list(b) for b in previous]
            self.edited()

    def draw(self, frame):
        h, w = frame.shape[:2]
        # Controls are below the picture so that they never cover a hen.
        img = cv2.copyMakeBorder(frame, 0, 76, 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30))
        for box, color in [(b, GREEN) for b in self.item["boxes"]] + (
            [(self.draft, YELLOW)] if self.draft else []
        ):
            x1, y1, x2, y2 = (int(v * s) for v, s in zip(box, (w, h, w, h)))
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
        done = sum(x["status"] != "new" for x in self.labels.values())
        status = {"new": "to check", "ok": "correct", "skip": "left out"}[self.item["status"]]
        text(img, f"Boxes: {len(self.item['boxes'])}", 12, h + 32, 0.9,
             YELLOW if self.item["unsure"] else WHITE)
        text(img, f"{self.n + 1}/{len(self.names)}   {status}   hotovo {done}", 230, h + 30)
        text(img, "drag = add   right button = delete   space = OK   b = back   "
                  "k = take previous   x = leave out   q = quit", 12, h + 62, 0.5)
        return img


def check(_):
    labels = load()
    if not labels:
        sys.exit("The dataset is empty, run prepare first.")
    checker = Checker(labels)
    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(WINDOW, checker.mouse)
    shown, frame = None, None
    while True:
        name = checker.names[checker.n]
        if name != shown:
            frame = cv2.imread(str(DATASET / "images" / name))
            if frame is None:
                sys.exit(f"Picture {name} is missing")
            checker.size, shown = (frame.shape[1], frame.shape[0]), name
        cv2.imshow(WINDOW, checker.draw(frame))
        key = cv2.waitKey(20) & 0xFF
        if key in (ord("q"), 27) or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            break
        checker.key(key)
    cv2.destroyAllWindows()
    counts = [x["status"] for x in labels.values()]
    print(f"Correct {counts.count('ok')}, left out {counts.count('skip')}, "
          f"remaining {counts.count('new')}.")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(required=True)
    p = commands.add_parser("prepare", help="choose frames from a video")
    p.add_argument("video")
    p.add_argument("--hens", type=int, required=True, help="number of hens in the coop")
    p.add_argument("--count", type=int, default=150, help="number of frames to choose")
    p.add_argument("--every", type=float, default=6, help="spacing in seconds")
    p.add_argument("--model", type=Path, default=MODEL, help=".onnx model that suggests the boxes")
    p.add_argument("--skip-end", type=float, default=15, help="seconds to skip at the end")
    p.set_defaults(run=prepare)
    commands.add_parser("check", help="check the boxes").set_defaults(run=check)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
