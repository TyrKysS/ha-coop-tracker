"""Trains the detector on the checked pictures from data/dataset.

uv run --python 3.13 --with torch,torchvision,transformers,scipy,opencv-python,pillow,numpy \
    tools/train.py --out data/model
"""

import argparse
import json
import random
import time
from pathlib import Path

import cv2
import numpy as np
import torch
from transformers import DFineForObjectDetection

DATASET = Path(__file__).resolve().parent.parent / "data" / "dataset"
BASE = "ustc-community/dfine-medium-obj365"
CHICKEN = 222  # class index in Objects365; the other classes stay untouched
SIZE = 640


def load(exclude):
    labels = json.loads((DATASET / "labels.json").read_text())
    items = []
    for name in sorted(labels):
        if labels[name]["status"] == "ok" and name not in exclude:
            image = cv2.cvtColor(cv2.imread(str(DATASET / "images" / name)), cv2.COLOR_BGR2RGB)
            items.append((image, np.array(labels[name]["boxes"], dtype=np.float32).reshape(-1, 4)))
    return items


def augment(image, boxes, rng):
    h, w = image.shape[:2]
    # Random crop or zoom out, so that hens appear in other places and sizes.
    zoom = rng.uniform(0.65, 1.25)
    cw, ch = w * zoom, h * zoom * rng.uniform(0.9, 1.1)
    x0, y0 = rng.uniform(min(0, w - cw), max(0, w - cw)), rng.uniform(min(0, h - ch), max(0, h - ch))
    m = np.array([[SIZE / cw, 0, -x0 * SIZE / cw], [0, SIZE / ch, -y0 * SIZE / ch]], dtype=np.float32)
    out = cv2.warpAffine(image, m, (SIZE, SIZE), flags=cv2.INTER_AREA, borderValue=(114, 114, 114))
    b = boxes * [w, h, w, h]
    b = (b - [x0, y0, x0, y0]) / [cw, ch, cw, ch]
    clipped = b.clip(0, 1)
    area = lambda a: (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])  # noqa: E731
    b = clipped[area(clipped) > 0.4 * area(b)]
    if rng.random() < 0.5:
        out, b = out[:, ::-1], np.c_[1 - b[:, 2], b[:, 1], 1 - b[:, 0], b[:, 3]]
    if rng.random() < 0.3:
        out, b = out[::-1], np.c_[b[:, 0], 1 - b[:, 3], b[:, 2], 1 - b[:, 1]]
    out = out.astype(np.float32) / 255
    if rng.random() < 0.2:
        out = np.repeat(out.mean(axis=2, keepdims=True), 3, axis=2)
    out = (out * rng.uniform(0.6, 1.3) + rng.uniform(-0.08, 0.08)).clip(0, 1)
    out = out * np.array([rng.uniform(0.9, 1.1) for _ in range(3)], dtype=np.float32)
    return out.clip(0, 1).astype(np.float32), b.astype(np.float32)


def train(items, epochs, batch=4, seed=0):
    rng = random.Random(seed)
    torch.manual_seed(seed)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    model = DFineForObjectDetection.from_pretrained(BASE).to(device)
    backbone = [p for n, p in model.named_parameters() if "backbone" in n]
    rest = [p for n, p in model.named_parameters() if "backbone" not in n]
    rates = [1e-5, 5e-5]
    optimizer = torch.optim.AdamW([{"params": backbone}, {"params": rest}], weight_decay=1e-4)
    steps = epochs * (len(items) // batch)
    step = 0
    for epoch in range(epochs):
        model.train()
        for module in model.modules():
            if isinstance(module, torch.nn.BatchNorm2d):
                module.eval()  # batches are too small for new statistics
        order = rng.sample(range(len(items)), len(items))
        started, losses = time.time(), []
        for k in range(0, len(order) - batch + 1, batch):
            images, targets = [], []
            for i in order[k : k + batch]:
                image, b = augment(*items[i], rng)
                images.append(image.transpose(2, 0, 1))
                cxcywh = np.c_[(b[:, :2] + b[:, 2:]) / 2, b[:, 2:] - b[:, :2]].astype(np.float32)
                targets.append(
                    {
                        "class_labels": torch.full((len(b),), CHICKEN, dtype=torch.long, device=device),
                        "boxes": torch.from_numpy(cxcywh).to(device),
                    }
                )
            warm = min(1, (step + 1) / 30)
            scale = warm * 0.5 * (1 + np.cos(np.pi * step / steps))
            for group, rate in zip(optimizer.param_groups, rates):
                group["lr"] = rate * scale
            loss = model(
                pixel_values=torch.from_numpy(np.stack(images)).to(device), labels=targets
            ).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 0.1)
            optimizer.step()
            optimizer.zero_grad()
            losses.append(loss.item())
            step += 1
        print(f"epoch {epoch + 1}/{epochs} loss {np.mean(losses):.3f} {time.time() - started:.0f}s", flush=True)
    return model.eval()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=14)
    parser.add_argument("--exclude", type=Path, help="JSON with a list of pictures to leave out")
    args = parser.parse_args()
    exclude = set(json.loads(args.exclude.read_text())) if args.exclude else set()
    items = load(exclude)
    print(f"{len(items)} pictures", flush=True)
    train(items, args.epochs).save_pretrained(args.out)


if __name__ == "__main__":
    main()
