# Home Assistant App: Coop Tracker

[![CI][ci-shield]][ci]
![Project Stage][project-stage-shield]
[![License][license-shield]](LICENSE)

![Supports aarch64 Architecture][aarch64-shield]
![Supports amd64 Architecture][amd64-shield]

Know whether your hens are on the roost, using a camera in the coop.

**English** | [Čeština](README.cs.md)

## About

In the evening hens go to roost on their own. Before you close the coop door or turn off
the light, you want to know that all of them are really there. A timer or a light sensor
cannot tell you that, but a camera can.

Coop Tracker finds the hens in the camera picture, compares their position with a zone you
draw around the roost, and writes the result to a dropdown helper (`input_select`) in Home
Assistant. What happens next is up to your own automations.

[:books: Read the full app documentation][docs]

## Features

- **Local**: pictures are processed in memory on your Home Assistant machine and are not
  sent anywhere.
- **Simple result**: one helper with four values: `All on roost`, `Some on roost`,
  `None on roost` and `Unknown`.
- **Any camera** that is available in Home Assistant as a `camera` entity.
- **Web interface** for choosing the camera and drawing the zone, in English and Czech.
- **Few dependencies**: no MQTT broker, cloud account or graphics card is needed.

> [!WARNING]
> This app is experimental. Do not rely on it as the only protection of your animals. The
> detector was fine-tuned on a single coop with four brown hens, so read the
> [limitations][limitations] before you let it control a door.

## Installation

You need Home Assistant OS or Supervised on `amd64` or `aarch64`.

1. Add this repository to your Home Assistant:

   [![Open your Home Assistant instance and show the add app repository dialog with a specific repository URL pre-filled.][add-repo-shield]][add-repo]

   Or open **Settings → Apps** (Add-ons in older versions) **→ store → ⋮ → Repositories**
   and add this URL:

   ```txt
   https://github.com/TyrKysS/ha-coop-tracker
   ```

2. Install **Coop Tracker**. The first build takes several minutes.
3. Start the app and open its web interface.
4. Follow the [setup guide][setup].

<details>
<summary>While this repository is private</summary>

Home Assistant cannot read a private repository without credentials. There are two ways
around that. Neither has been tested with this project yet.

- **Token in the URL.** Create a *fine-grained personal access token* limited to this
  repository with *Contents: Read-only* permission, and add
  `https://TyrKysS:TOKEN@github.com/TyrKysS/ha-coop-tracker`. Home Assistant stores the
  token in readable form, so do not give it any other permissions.
- **Manual copy.** Copy the `coop_tracker` folder to the `addons` share, for example over
  Samba. It appears in the store among the local apps.

</details>

## Support

Check the [troubleshooting][troubleshooting] section first. If it does not help,
[open an issue][issue] on GitHub.

Changes in each version are listed in the [changelog](coop_tracker/CHANGELOG.md).

## Contributing

Contributions are welcome. The [contribution guide](CONTRIBUTING.md) describes how to run
the tests, try the detector on a video and train it on your own coop.

## License

Copyright 2026 TyrKysS. Licensed under the [Apache License 2.0](LICENSE).

The detector is based on [D-FINE][d-fine] trained on Objects365, licensed under Apache-2.0.
See the [model notice](coop_tracker/model/NOTICE.md).

[aarch64-shield]: https://img.shields.io/badge/aarch64-yes-green.svg
[add-repo-shield]: https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg
[add-repo]: https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FTyrKysS%2Fha-coop-tracker
[amd64-shield]: https://img.shields.io/badge/amd64-yes-green.svg
[ci-shield]: https://github.com/TyrKysS/ha-coop-tracker/actions/workflows/ci.yaml/badge.svg
[ci]: https://github.com/TyrKysS/ha-coop-tracker/actions/workflows/ci.yaml
[d-fine]: https://github.com/Peterande/D-FINE
[docs]: coop_tracker/DOCS.md
[issue]: https://github.com/TyrKysS/ha-coop-tracker/issues
[license-shield]: https://img.shields.io/badge/license-Apache--2.0-blue.svg
[limitations]: coop_tracker/DOCS.md#limitations
[project-stage-shield]: https://img.shields.io/badge/project%20stage-experimental-yellow.svg
[setup]: coop_tracker/DOCS.md#setup
[troubleshooting]: coop_tracker/DOCS.md#troubleshooting
