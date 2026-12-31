# Changelog

## 0.5.0

- The hours when the hens are watched can be set. Outside them the app downloads nothing from
  the camera and the state is `Unknown`. Without the hours it watches all the time, as before.
- The web interface and the documentation are now only in English. Existing helpers with Czech
  values keep working, new helpers are created with English values.

## 0.4.0

- You can upload your own detection model in the web interface. It is kept when the app is
  updated, and you can return to the default model at any time.
- **The default model is again the original one**, not the one trained on a single coop. The
  default detection threshold for new installations is therefore 20 % again. If you update from
  an older version, upload your own model or lower *Detection threshold* to about 20 %, and
  check the counts before you let the app control a door.

## 0.3.1

- The detector was trained on 70 more pictures from a second day. It no longer takes a food
  bowl for a hen and counts hens crowded in a nest box better, though still not reliably.

## 0.3.0

- English and Czech web interface, helper values and documentation.
- Licensed under Apache-2.0.

## 0.2.0

- The result is written to a dropdown helper. MQTT is no longer needed.
- The detector was fine-tuned on hens seen from above.

## 0.1.0

- First version: camera selection, roost zone, hen detection and states over MQTT.
