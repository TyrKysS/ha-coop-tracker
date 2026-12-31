# Coop Tracker

## How it works

```
camera in HA ──snapshot──> hen detector ──> zone and count ──> confirmation ──> helper in HA ──> automations
```

1. Every few seconds the app takes a snapshot from a camera entity in Home Assistant.
2. A neural network finds the hens and puts a box around each of them.
3. A hen counts as roosting when enough of its box lies inside the zone.
4. A new state has to be seen several times in a row before it is accepted, so a single
   wrong detection does not trigger anything.
5. The state is written to a dropdown helper (`input_select`).

| State | Meaning |
| --- | --- |
| `All on roost` | All hens are in the zone |
| `Some on roost` | At least one hen is in the zone, but not all |
| `None on roost` | No hen is in the zone |
| `Unknown` | The camera or the app is not working, the state is still being determined, or it is outside the watched hours |

Helpers created by an older version with Czech values keep working, and the app writes the Czech
values to them.

"All" is deliberately strict, because it may close a door. The camera must see no hen
outside the zone, and the zone must contain at least as many hens as the entered number.

## Setup

Open the web interface of the app.

1. Choose the **Camera**.
2. Click **Create helper**, or choose an existing one under *Write the state to*. Only dropdown
   helpers that contain all four values are listed.
3. Enter the **Number of hens**.
4. **Save**, and wait for the picture to appear.
5. Drag a rectangle around the roost and save again. Include the whole bodies of the hens,
   not just the perch.

Hens inside the zone have a green box, the others an orange one.

| Setting | Default | Meaning |
| --- | --- | --- |
| Number of hens | 0 | Number of hens. 0 means unknown, and "all" then only means *all that the camera can see right now* |
| Detection threshold | 20 % | Minimum confidence. A lower value finds more hens but makes more mistakes |
| Part of the hen in the zone | 50 % | How much of a hen's box must be inside the zone |
| Check interval | 10 s | Time between checks |
| Confirmations | 3 | Number of equal results in a row needed to change the state |
| Watch only between | empty | Hours when the hens are watched, in the time zone of Home Assistant. They may cross midnight. Empty means always |

Outside the watched hours the app downloads nothing from the camera, except for one picture
after it starts or after the settings are saved, so that the zone can be drawn. Hens go to roost
at a different time in summer and in winter, so adjust the hours during the year.

**When controlling a door, always enter the number of hens.** With 0 the app cannot know that
a hen is missing from the picture.

## Custom model

The app comes with a general model that was not trained on hens seen from above. It can be
trained on pictures from a specific coop on a computer, as described in
[CONTRIBUTING.md](https://github.com/TyrKysS/ha-coop-tracker/blob/main/CONTRIBUTING.md#train-on-a-specific-coop).
Upload the resulting `.onnx` file under **Model** in the web interface.

- The app tries the file first. If it cannot be used, the current model stays.
- The new model is used immediately, without a restart. The state is `Unknown` until it is
  confirmed again.
- Check the boxes and *Detection threshold* afterwards. A trained model usually works better
  with a higher value, about 50 %.
- The model is kept when the app is updated and is part of its backup (about 40 MB).
- **Return to the default model** deletes the uploaded file from the app, so keep a copy.

Only models exported by `tools/export_model.py` are supported, not other ONNX models.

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

Or send a notification to a phone. Keep the triggers and conditions and replace the actions.
The name of the phone is in the list of actions in Home Assistant:

```yaml
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: Coop
      message: All hens are on the roost.
```

The app writes `Unknown` when the camera fails and when the app is stopped normally. If it
crashes or loses power, the last value stays in the helper. The app therefore repeats the
value about once a minute, and `last_reported` shows how old it is.

In Node-RED, use an *events: state* node on the same helper.

## Limitations

**Do not rely on the app as the only protection of the animals.** Compare the counts with
reality for several evenings before letting it control a door, and add a notification for
the case when "all" does not come in time.

- **The default model is general.** It often misses hens or counts several as one when they
  sit close together and are seen from above. In a recording from one coop it counted four
  hens squeezed together on the roost correctly in 39 % of frames.
- **Training helps, but only for the coop in the pictures.** A trial model trained on one coop
  reached 91 % on a part of the recording it had not seen. On four hens crowded in and around
  a nest box, a later model still reached only 42 %, and on unrelated photos it made more
  mistakes than the default one.
- **Mistakes go both ways.** Hens that sit close together may be counted as one, and one
  hen may occasionally be counted twice.
- **Night vision is unreliable.** In one coop with an infrared camera the app could find all
  four hens, but when they sat close together the state kept changing between "all" and
  "some". The accuracy has not been measured.
- **One camera and one zone.** The zone is a rectangle.
- **Hens are not told apart.** The app counts them but does not know which one is which.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| Hens have no box | Lower *Detection threshold*, check focus and light |
| Too many hens are counted | Raise *Detection threshold*, or train a custom model |
| The uploaded model cannot be used | Export it again with `tools/export_model.py` and upload it. Until then the default model is used |
| The state never reaches "all" | Check the number of hens, and that the zone covers their whole bodies |
| The state changes slowly | It waits for several equal results, by default 3 × 10 s. Reduce *Check interval* or *Confirmations* |
| Writing to the helper failed | The helper was deleted or lacks one of the values. Create a new one and save |
