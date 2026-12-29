[![Tests](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/tests.yml/badge.svg)](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/tests.yml)
[![HACS validation](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/hacs.yml/badge.svg)](https://github.com/Xerolux/tesla-garage-geo/actions/workflows/hacs.yml)
[![HACS](https://img.shields.io/badge/HACS-custom-41BDF5.svg)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/Xerolux/tesla-garage-geo?display_name=tag&color=0369a1)](https://github.com/Xerolux/tesla-garage-geo/releases/latest)
[![MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<p align="center">
  <strong>Your Tesla parks itself. I build this in my spare time – thanks for every star and every coffee! ☕</strong><br>
  <a href="https://github.com/Xerolux/tesla-garage-geo"><img src="https://img.shields.io/github/stars/Xerolux/tesla-garage-geo?style=for-the-badge&logo=github&logoColor=white&label=Leave%20a%20star&color=f7b52c" alt="Leave a star"></a>
  <a href="https://github.com/sponsors/xerolux"><img src="https://img.shields.io/badge/Sponsor%20on%20GitHub-ea4aaa?logo=githubsponsors&logoColor=white&style=for-the-badge" alt="Sponsor on GitHub"></a>
  <a href="https://www.patreon.com/c/Xerolux"><img src="https://img.shields.io/badge/Join%20on-Patreon-141518?logo=patreon&logoColor=white&style=for-the-badge" alt="Join on Patreon"></a>
  <a href="https://ko-fi.com/xerolux"><img src="https://img.shields.io/badge/Tip%20on-Ko--fi-ff5e5b?logo=ko-fi&logoColor=white&style=for-the-badge" alt="Tip on Ko-fi"></a>
  <a href="https://www.buymeacoffee.com/xerolux"><img src="https://img.shields.io/badge/Buy%20Me%20A%20Coffee-xerolux-ffdd00?logo=buy-me-a-coffee&logoColor=black&style=for-the-badge" alt="Buy Me A Coffee"></a>
  <a href="https://paypal.me/xerolux"><img src="https://img.shields.io/badge/PayPal-xerolux-0070ba?logo=paypal&logoColor=white&style=for-the-badge" alt="PayPal"></a>
  <a href="https://ts.la/sebastian564489"><img src="https://img.shields.io/badge/Tesla-Referral-cc0000?logo=tesla&logoColor=white&style=for-the-badge" alt="Tesla referral"></a>
</p>

*[Deutsche Version](README.de.md)*

# Tesla Garage Geo

Home Assistant integration for a GPS-controlled garage door. One entry manages one door and one or more trackers. TeslaLogger, Tessie and other sources work if their HA entities provide the attributes described below.

**Test version 0.2.0b2 · Simulation is the default, including after an update from 0.1.0.** In simulation the integration sends no door commands and no notifications. Configured cameras, image storage and the transfer to the detection service remain active.

## Installation and first drive

1. In HACS, add the [repository](https://github.com/Xerolux/tesla-garage-geo) as a custom integration, install it and restart Home Assistant. For local testing, copy the `custom_components/tesla_garage_geo` folder into the matching config folder.
2. Under Settings → Devices & Services → Add Integration, search for Tesla Garage Geo. Create one entry per door. Add more vehicles at the same door via "Additional GPS entities".
3. Leave automatic control and simulation switched on. Start at home and away from home and observe one arrival and one departure each. The last decision sensor should report `would_open` or `would_close` once. Simulation does not move the door. To simulate closing, the cover must already be reported as open.
4. Parameters can be changed via "Configure". Before switching off simulation, check the failure cases described below. The automatic control switch keeps its last position after a restart. Switching it off discards pending actions. A motor run that has already been triggered is not stopped by it.

The integration requires a garage door operator that is suitable for this use, with its own independent safety devices. Light barrier, obstacle detection and manual operation must work independently of the integration. Frigate and GPS are additional decision aids only.

## How the decision is made

- Every 10 seconds the integration checks the HA states. After startup, reactivation or data loss, the first unambiguous position only establishes the initial state. A parked position never triggers repeated commands.
- Every tracker needs `latitude`, `longitude` and `gps_accuracy` in metres. HA must have updated its state within the last 60 seconds. This is not proof of the age of the GPS fix at the provider. Sleeping or rarely updated trackers can suspend the entire automation of this door.
- Inside applies when distance plus accuracy radius ≤ opening radius (default 30 m). Outside applies when distance minus accuracy radius > closing radius (default opening radius plus 10 m). In between, the previous zone is kept. Accuracy must be smaller than the inner radius.
- After a zone change, a further HA update on the same side is required. Default delay is 5 s on arrival and 10 s on departure. Even at 0 s, confirmation remains required. The optional motion filter demands `speed > 1` in the unit of the source at the moment of the crossing.
- Opening requires a closed door. The optional time window also spans midnight. With a license plate configured, the sensor must have switched to an allowed value since startup within the last 30 s. A single reading is used only once. A plate alone never opens.
- Closing requires an open door, all vehicles unambiguously outside, and at least one blocking sensor or detection service. Every configured check must give clearance. The old setting `require_all_clear` has been removed. Door changes during the waiting period and failed checks discard the attempt. There is no automatic retry.
- Distance and direction refer to the nearest vehicle. "Near Garage" shows the shared state and the `reason` attribute. Examples are `baseline` (initial position), `awaiting_confirmation`, `invalid_or_stale_gps`, `sensor_blocked_or_unknown` and `camera_blocked_or_unknown`. `requested_open` and `requested_close` confirm the service call. The actual movement can be checked on the cover.

## Camera, Frigate and notifications

As a blocking sensor, a shared binary sensor for vehicles, people and animals in the door area is a good choice. Only `off` gives clearance. If its sources fail, the sensor must fail or block as well. An `off` that is stuck incorrectly is not detected by the integration.

An optional external service receives a camera image as the multipart field `image` before a closing attempt. Only use a trusted service. Expected is HTTP 200 with e.g. `{"vehicle_detected": false, "confidence": 0.0}`. The number from 0 to 1 denotes the vehicle suspicion. Detection, uncertain range, exceeded or reached threshold, timeout and invalid responses all prevent closing.

- Images are stored under `/config/tesla_garage_geo/snapshots/` and `/config/tesla_garage_geo/training/`. No automatic deletion. Old recordings under `/config/www/` remain unchanged after the update.
- Active Learning stores the actually analysed uncertain image when the detection service is enabled. Manual captures via `tesla_garage_geo.save_training_image` need the `cover` field when several doors are configured.
- Optionally specify the service name, e.g. `mobile_app_my_phone`. After the door command, that service receives a message with a camera proxy link, provided a camera is configured. Image display depends on the client and its HA access.

See also [Frigate](FRIGATE_EXAMPLE.md), [Training](TRAINING.md) and [Coral](CORAL_OPTIMIZATION.md) (these guides are in German).

## Tests

Run `python -m pytest -q` in an isolated Python 3.14 environment with Home Assistant 2026.12.0 and pytest. The tests use simulated devices and a local HA state machine. For the field test, additionally check GPS failure, Frigate failure, manual operation, restart and simultaneous drives in simulation mode.

## Support

The integration is and remains free and open source. If it saves you a walk to the garage door, a star, a bug report or a coffee is welcome.

- ⭐ Star the repository on GitHub
- 🐛 [Report bugs](https://github.com/Xerolux/tesla-garage-geo/issues)
- ☕ Sponsor on [GitHub Sponsors](https://github.com/sponsors/Xerolux), [Patreon](https://www.patreon.com/c/Xerolux), [Ko-fi](https://ko-fi.com/xerolux), [Buy Me a Coffee](https://www.buymeacoffee.com/xerolux) or [PayPal](https://paypal.me/xerolux)
- 🚗 Buying a Tesla? Use my [referral link](https://ts.la/sebastian564489)

## License

[MIT](LICENSE) © Xerolux
