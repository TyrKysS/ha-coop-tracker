# Contributing

Bug reports, ideas and pull requests are welcome. Please
[open an issue](https://github.com/TyrKysS/ha-coop-tracker/issues) before starting a larger change.

## Repository layout

| Path | Contents |
| --- | --- |
| `coop_tracker/` | The app itself |
| `coop_tracker/DOCS.md` | Documentation shown in Home Assistant (English and Czech) |
| `tools/` | Testing on video and training (Czech messages) |
| `tests/` | Unit tests |
| `docs/PLAN.md` | Decisions and future plans (Czech) |

## Run the tests

Install the dependencies with [uv](https://docs.astral.sh/uv/) and run the tests:

```sh
uv venv -p 3.13 .venv
uv pip install -r coop_tracker/requirements.txt pytest 'opencv-python>=5'
.venv/bin/pytest
```

## Try it on a video

No Home Assistant is needed. The source can be a video file, a webcam number or a stream URL:

```sh
.venv/bin/python tools/preview.py video.mp4 --expected 4
```

Drag to draw the zone, press space to pause, `+` / `-` to change the threshold, `c` to clear
the zone and `q` to quit.

## Train on a specific coop

```sh
.venv/bin/python tools/dataset.py prepare video.mp4 --hens 4   # choose frames, suggest boxes
.venv/bin/python tools/dataset.py check                        # correct the boxes by hand

uv run --python 3.13 --with torch,torchvision,transformers,scipy,opencv-python,pillow,numpy \
  tools/train.py --out data/model
uv run --python 3.13 --with torch,torchvision,transformers,onnx,onnxscript,pillow \
  tools/export_model.py data/model
```

The last command creates `data/model.onnx`. Try it on a video with
`tools/preview.py video.mp4 --model data/model.onnx --threshold 0.5`, then upload it under
**Model** in the web interface of the app. Pictures and models stay in `data/`, which git
ignores. Without arguments, `export_model.py` rebuilds the default model in the app.

## Run the app outside Home Assistant

It connects to Home Assistant with a long-lived access token from the user profile:

```sh
cd coop_tracker && mkdir -p ../data
COOP_DEV=1 DATA_DIR=../data HA_URL=http://homeassistant.local:8123 \
  SUPERVISOR_TOKEN=... ../.venv/bin/python -m coop
```

The web interface is then at http://localhost:8099. `COOP_DEV` turns off access control, so
do not leave it running on a shared network.

## Release

Increase `version` in `coop_tracker/config.yaml` and describe the change in `CHANGELOG.md`.
Home Assistant offers an update only when the version changes.
