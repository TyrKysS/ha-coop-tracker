# Plan

## Architecture

```
camera in HA ──snapshot──> detector (D-FINE, ONNX) ──> zone + count ──> confirmation ──> helper in HA ──> automations
                                                           ▲
                                         web UI in HA (ingress): camera, zone, thresholds
```

| Decision | Reason |
| --- | --- |
| Snapshots through the camera entity in HA | Works with every camera in HA, no need to deal with RTSP and passwords |
| D-FINE-M / Objects365 | Knows the class "Chicken", which COCO lacks; Apache-2.0 licence |
| ONNX Runtime on the CPU | Runs on x86 and Raspberry Pi without an accelerator |
| Default model stored in the repository | Installation works even from a private repository |
| Custom model uploaded to `/data` | Training needs no new version of the app; the default stays the original, general model |
| Output to a dropdown helper | No other app needed; the value survives a restart of HA |
| No rules in the app | The app only reports where the hens are. The rest belongs in automations |
| Mutually exclusive states (`all`/`some`/`none`) | Unambiguous automation triggers |
| Camera failure = `Unknown` | A fault must not look like "no hen" |

## Phases

### 1. Basics (0.1.0, done)
Camera, drawing the zone, detection, three states and output to HA.

### 2. Verification in a real coop (in progress)
- With an infrared camera the model can find all four hens, but when they sit close together
  the state keeps changing between `all` and `some`. The accuracy in the dark has not been
  measured.
- Keep comparing the counts with reality for several evenings.
- Daytime recordings from above with 4 hens (3 videos, 120 frames from each): after lowering
  the threshold to 20 % and removing boxes around groups, exactly 4 hens are found in 96, 84
  and 68 % of frames, compared with 67, 48 and 36 % before.
- Watch mainly for double counting. On a test photo with 8 birds the model reports 7 after the
  change. A count that is too high can cause a false `all`.
- Measure the duration of one check on the target hardware.
- Done when `all` never occurs wrongly and occurs correctly on most evenings.

### 3. Training on own pictures (depending on the result of phase 2)
- A button that saves a picture with its detections, only locally.
- Correcting labels and training on infrared night pictures and crowded hens.

Result of the first training (138 daytime pictures from one day): on a time span the model had
not seen in training, exactly 4 hens on the roost are found in 91 % of frames instead of 39 %.

Second training (70 pictures from 29 December added): a bowl and a bag reported as hens
disappeared (bowl 25 → 0 and bag 16 → 0 of 36 pictures left out of training). In an independent
part of the recording with hens in a nest box, exactly 4 are found in 42 % of frames instead of
10 %. Recordings from 28 December stayed practically the same (95 % → 94 %).
- Hens crowded in a nest box remain a weak spot, add more labelled pictures.
- The model adapted to one coop and makes more mistakes on unrelated photos. Before publishing,
  add pictures from other coops or ship the original model.
  Since 0.4.0 the original model is shipped and a trained one is uploaded in the web interface.

### 4. Publishing
- Prebuilt images in GHCR instead of building on the user's machine, an icon.
- Depending on interest: more zones and more cameras.

### 5. Eyes in infrared light
An open eye reflects the infrared light as a small bright point.

- Look for eyes only inside the detected hens, in a crop from the **full resolution**. The
  detector works at 640 × 640, where an eye would be lost.
- Start simply: small bright points in the upper part of the hen, tracked over several frames.
- Output: number of hens with a visible open eye and the time since the last glint.
- Limitation: a missing glint does **not** mean sleep, the hen may only be turned away. The
  output will therefore be "eyes visible / not visible", not "asleep / awake".
- First verify on real footage that the camera captures the glint at all. It depends on the
  angle between the light and the lens, on the resolution and on compression.
