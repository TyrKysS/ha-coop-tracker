# Coop Tracker

**English** | [Čeština](README.cs.md)

A Home Assistant app (formerly called an add-on) that watches a camera in a chicken coop
and tells you whether the hens are on the roost.

- [What it is](#what-it-is)
- [What it is good for](#what-it-is-good-for)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Setup](#setup)
- [Using the result](#using-the-result)
- [Limitations](#limitations)
- [Troubleshooting](#troubleshooting)
- [Development](#development)
- [Licence and credits](#licence-and-credits)

## What it is

In the evening hens go to roost on their own. Before you close the coop door or turn off
the light, you want to know that all of them are really there. A timer or a light sensor
cannot tell you that, but a camera can.

Coop Tracker finds the hens in the camera picture, compares their position with a zone you
draw around the roost, and writes one of four values to a helper in Home Assistant.

**The goal is to answer one question reliably: where are the hens?** The app contains no
rules and controls nothing. What happens next is up to your own automations in Home
Assistant or Node-RED.

Everything runs locally. Pictures are processed in memory on your Home Assistant machine
and are not sent anywhere.

## What it is good for

- Close the coop door once all hens are on the roost.
- Dim or turn off the light after they have settled.
- Get a notification when a hen is still missing after dark.
- See in the history when the hens go to roost each day.

## How it works

```
camera in HA ──snapshot──> hen detector ──> zone and count ──> confirmation ──> helper in HA ──> your automations
```

1. Every few seconds the app takes a snapshot from a camera entity in Home Assistant.
2. A neural network finds the hens and puts a box around each of them.
3. A hen counts as roosting when enough of its box lies inside your zone.
4. A new state has to be seen several times in a row before it is accepted, so a single
   wrong detection does not trigger anything.
5. The state is written to a dropdown helper (`input_select`).

| English helper | Czech helper | Meaning |
| --- | --- | --- |
| `All on roost` | `Všechny na bidle` | All hens are in the zone |
| `Some on roost` | `Část na bidle` | At least one hen is in the zone, but not all |
| `None on roost` | `Žádná na bidle` | No hen is in the zone |
| `Unknown` | `Neznámý` | The camera or the app is not working, or the state is still being determined |

The app creates the helper in the language you are using at that moment. Switching the web
interface to another language later does not change the values, so your automations keep
working.

"All" is deliberately strict, because it may close a door. The camera must see no hen
outside the zone, and the zone must contain at least as many hens as you entered.

## Requirements

- Home Assistant OS or Supervised, on `amd64` or `aarch64`
- A camera that is already available in Home Assistant as a `camera` entity
- A view of the whole roost, ideally from above, with enough light

No MQTT broker, cloud account or graphics card is needed.

## Installation

1. In Home Assistant open **Settings → Apps** (Add-ons in older versions) **→ store → ⋮ →
   Repositories**.
2. Add `https://github.com/TyrKysS/ha-coop-tracker`.
3. Install **Coop Tracker** and start it. The first build takes several minutes.

### While this repository is private

Home Assistant cannot read a private repository without credentials. There are two ways
around that. Neither has been tested with this project yet.

- **Token in the URL.** Create a *fine-grained personal access token* limited to this
  repository with *Contents: Read-only* permission, and add
  `https://TyrKysS:TOKEN@github.com/TyrKysS/ha-coop-tracker`. Home Assistant stores the
  token in readable form, so do not give it any other permissions.
- **Manual copy.** Copy the `coop_tracker` folder to the `addons` share, for example over
  Samba. It appears in the store among the local apps.

## Setup

Open the web interface of the app. It follows the language of your browser, and you can
switch between English and Czech in the top corner.

1. Choose the **Camera**.
2. Click **Create helper**, or choose your own under *Write the state to*. Only dropdown
   helpers that contain all four values in one language are listed.
3. Enter the **Number of hens**.
4. **Save**, and wait for the picture to appear.
5. Drag a rectangle around the roost and save again. Include the whole bodies of the hens,
   not just the perch.

Hens inside the zone have a green box, the others an orange one.

| Setting | Default | Meaning |
| --- | --- | --- |
| Number of hens | 0 | Number of hens. 0 means unknown, and "all" then only means *all that the camera can see right now* |
| Detection threshold | 50 % | Minimum confidence. A lower value finds more hens but makes more mistakes |
| Part of the hen in the zone | 50 % | How much of a hen's box must be inside the zone |
| Check interval | 10 s | Time between checks |
| Confirmations | 3 | Number of equal results in a row needed to change the state |

**If you control a door, always enter the number of hens.** With 0 the app cannot know that
a hen is missing from the picture.

## Using the result

This example closes the door when all hens have been on the roost for ten minutes after
sunset. The template condition checks that the value is fresh:

```yaml
triggers:
  - trigger: state
    entity_id: input_select.hens_on_roost
    to: "All on roost"
    for: "00:10:00"
conditions:
  - condition: sun
    after: sunset
  - condition: template
    value_template: >
      {{ now() - states.input_select.hens_on_roost.last_reported < timedelta(minutes=3) }}
actions:
  - action: cover.close_cover
    target:
      entity_id: cover.coop_door
```

The app writes `Unknown` when the camera fails and when the app is stopped normally. If it
crashes or loses power, the last value stays in the helper. The app therefore repeats the
value about once a minute, and `last_reported` shows how old it is.

In Node-RED, use an *events: state* node on the same helper.

## Limitations

**Do not rely on the app as the only protection of your animals.** Compare the counts with
reality for several evenings before you let it control a door, and add a notification for
the case when "all" does not come in time.

- **Trained on one coop.** The detector was fine-tuned on 138 pictures from a single coop,
  with four brown hens, one camera above them and one day of artificial light. Expect worse
  results with other breeds, camera angles or lighting. On unrelated photos it makes more
  mistakes than the original model.
- **Counting is not perfect.** In a part of the recording that was left out of training, a
  trial model counted all four hens squeezed together on the roost correctly in 91 % of
  frames. The original model managed 39 %. The released model was then trained on all the
  pictures, so there is no independent measurement of it yet.
- **Mistakes go both ways.** Hens that sit close together may be counted as one, and one
  hen may occasionally be counted twice.
- **Night vision is untested.** The app has not been tried with an infrared camera.
- **One camera and one zone.** The zone is a rectangle.
- **Hens are not told apart.** The app counts them but does not know which one is which.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| Hens have no box | Lower *Detection threshold*, check focus and light |
| The state never reaches "all" | Check the number of hens, and that the zone covers their whole bodies |
| The state changes slowly | It waits for several equal results, by default 3 × 10 s. Reduce *Check interval* or *Confirmations* |
| Writing to the helper failed | The helper was deleted or lacks one of the values. Create a new one and save |

## Development

| Path | Contents |
| --- | --- |
| `coop_tracker/` | The app itself |
| `coop_tracker/DOCS.md` | Documentation shown in Home Assistant (English and Czech) |
| `tools/` | Testing on video and training (Czech messages) |
| `tests/` | Unit tests |
| `docs/PLAN.md` | Decisions and future plans (Czech) |

Install the dependencies with [uv](https://docs.astral.sh/uv/) and run the tests:

```sh
uv venv -p 3.13 .venv
uv pip install -r coop_tracker/requirements.txt pytest 'opencv-python>=5'
.venv/bin/pytest
```

### Try it on a video

No Home Assistant is needed. The source can be a video file, a webcam number or a stream URL:

```sh
.venv/bin/python tools/preview.py video.mp4 --expected 4
```

Drag to draw the zone, press space to pause, `+` / `-` to change the threshold, `c` to clear
the zone and `q` to quit.

### Train on your own coop

```sh
.venv/bin/python tools/dataset.py prepare video.mp4 --hens 4   # choose frames, suggest boxes
.venv/bin/python tools/dataset.py check                        # correct the boxes by hand

uv run --python 3.13 --with torch,torchvision,transformers,scipy,opencv-python,pillow,numpy \
  tools/train.py --out data/model
uv run --python 3.13 --with torch,torchvision,transformers,onnx,onnxscript,pillow \
  tools/export_model.py data/model
```

The last command replaces the model in the app. Pictures and trained weights stay in `data/`,
which git ignores.

### Run the app outside Home Assistant

It connects to your Home Assistant with a long-lived access token from your profile:

```sh
cd coop_tracker && mkdir -p ../data
COOP_DEV=1 DATA_DIR=../data HA_URL=http://homeassistant.local:8123 \
  SUPERVISOR_TOKEN=... ../.venv/bin/python -m coop
```

The web interface is then at http://localhost:8099. `COOP_DEV` turns off access control, so
do not leave it running on a shared network.

### Release

Increase `version` in `coop_tracker/config.yaml` and describe the change in `CHANGELOG.md`.
Home Assistant offers an update only when the version changes.

## Licence and credits

Copyright 2026 TyrKysS. Licensed under the [Apache License 2.0](LICENSE), the same licence
that Home Assistant uses.

The detector is based on [D-FINE](https://github.com/Peterande/D-FINE) trained on
Objects365, licensed under Apache-2.0. See the [model notice](coop_tracker/model/NOTICE.md).
