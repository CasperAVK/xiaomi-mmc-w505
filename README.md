# Xiaomi MMC-W505 for Home Assistant

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=CasperAVK&repository=xiaomi-mmc-w505&category=integration)
[![Protocol tests](https://github.com/CasperAVK/xiaomi-mmc-w505/actions/workflows/tests.yml/badge.svg)](https://github.com/CasperAVK/xiaomi-mmc-w505/actions/workflows/tests.yml)
[![Repository validation](https://github.com/CasperAVK/xiaomi-mmc-w505/actions/workflows/validate.yml/badge.svg)](https://github.com/CasperAVK/xiaomi-mmc-w505/actions/workflows/validate.yml)

[Русский](README_RU.md) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/CasperAVK/xiaomi-mmc-w505/issues)

<img src="custom_components/mmc_w505/brand/icon.png" alt="Unofficial MMC-W505 thermometer icon" width="96" align="right">

A local, unofficial Home Assistant custom integration for the Xiaomi / Miaomiaoce MMC-W505 Bluetooth Low Energy body thermometer (MiBeacon product ID `0x0391`).

It uses Home Assistant's shared Bluetooth subsystem rather than requiring dedicated ESPHome firmware, MQTT, Xiaomi cloud access or a bind key.
<p align="center">
  <img src="https://www.vopmart.com/media/wysiwyg/Xiaomi/Mijia/Mijia_Medical_Electronic_Thermometer-04.jpg"
       alt="Xiaomi Mijia MMC-W505 Bluetooth Thermometer"
       width="450">
  <br>
  <b>Xiaomi Mijia MMC-W505 Bluetooth Thermometer</b>
</p>

## Features

- Live sensor temperature during an active BLE GATT session.
- Preliminary quick reading and final full reading; both are retained from the same measurement session when received.
- Measurement status, elapsed time, estimated time remaining and progress.
- Separate result timestamps, preserved across Home Assistant restarts.
- A freshness binary sensor that turns off 24 hours after the last result; the stored result itself is retained.
- Multiple thermometers with independent state and storage.
- Support for connectable Home Assistant Bluetooth adapters and standard ESPHome Bluetooth Proxies.
- Optional Lovelace examples with color-coded icons, animated progress and a result card.

## User profiles (since v0.1.3)

- Automatic detection of P1, P2 and P3 user profiles.
- Custom profile names for each thermometer.
- Independent quick and full measurement results for each profile.
- Measurement timestamps preserved across Home Assistant restarts.
- Optional one-minute result freshness sensor.

Profile support is optional. All existing general temperature
sensors and dashboard cards continue to work independently
of the selected profile.

[User profiles documentation](docs/profiles.md)

## Dashboard preview

![Screenshot of live thermometer progress and stored result cards](images/dashboard.webp)

The upper card shows the live temperature and progress of a new measurement. The lower card shows the previously stored full reading and the quick reading from that session.

## Requirements and known compatibility

- Home Assistant with a working Bluetooth integration. This first public package uses a conservative HACS minimum of **2026.11.2**, the Home Assistant version used during development; older versions have not been verified.
- A connectable BLE adapter supported by Home Assistant (local internal/USB adapter or an ESPHome Bluetooth Proxy with active connections enabled).
- The MMC-W505 model, powered on and within Bluetooth range.

The integration was tested by its developer/user on ESPHome Bluetooth Proxies. Direct local-adapter operation uses standard Home Assistant Bluetooth APIs, but has not yet been independently verified on physical hardware. No special ESPHome configuration is necessary beyond standard Bluetooth Proxy support.

## Installation

### HACS — custom repository

This project is distributed as a custom repository, not yet as an approved default HACS listing.

**Quick installation:** [open this repository in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=CasperAVK&repository=xiaomi-mmc-w505&category=integration). The link opens HACS in your Home Assistant instance when HACS and My Home Assistant are configured. Confirm adding the repository and downloading the integration. If the link does not work, follow the manual custom-repository steps below.


1. Open HACS in Home Assistant and select **⋮ → Custom repositories**.
2. Enter `https://github.com/CasperAVK/xiaomi-mmc-w505`, select **Integration**, and add it.
3. Find **Xiaomi MMC-W505**, download the desired version, and restart Home Assistant Core.
4. Wake the thermometer by taking it out of its case. Open **Settings → Devices & services** and confirm the discovered Xiaomi MMC-W505 device.
5. If discovery does not appear, use **Add integration → Xiaomi MMC-W505** and enter the actual Bluetooth MAC address of your thermometer.
6. Repeat for each thermometer.

If HACS refuses to add the repository, report the exact error in Issues and use manual installation below in the meantime.

### Manual installation

Download the source from the repository or a release. Extract it and copy **only** the `custom_components/mmc_w505` directory into your Home Assistant configuration directory's `custom_components/` folder. The resulting path should be:

```text
/config/custom_components/mmc_w505/manifest.json
```

Restart Home Assistant Core and perform steps 4–6 above.

### Updating an existing manual installation

Back up Home Assistant before changing files. Replace the integration files with the new release (or allow HACS to manage them), then restart Core. Do **not** delete the configured integration, entities or its `.storage/mmc_w505.*` result files. Existing entity IDs and stored results are intended to remain intact. Migration from 0.1.0 removes the obsolete `temperature_display` entity; use `temperature_live` in cards in its place.

## Dashboard examples

The cards are optional and have separate frontend dependencies; the integration itself does not require them.

| Example | Dependencies | Behavior |
| --- | --- | --- |
| [Basic Mushroom cards](examples/mushroom_basic_en.yaml) | [Mushroom](https://github.com/piitaya/lovelace-mushroom), legacy template card | Live card while measuring and last-result card for 24 hours at any temperature. |
| [Animated reusable templates](examples/decluttering_templates_en.yaml) | Mushroom, [card-mod](https://github.com/thomasloven/lovelace-card-mod), [Decluttering Card](https://github.com/custom-cards/decluttering-card) | Live progress, temperature-colored animation; result card appears only when the stored result exceeds 37 °C and is less than 24 hours old. |

For basic cards, replace every `abcd` with the last four hexadecimal digits of your device's MAC address (lowercase, without separators), then paste the YAML into a manual dashboard card.

For reusable templates, open the dashboard's raw configuration editor and merge the `decluttering_templates` section into its root without replacing existing views or duplicating the key. Then paste [this small example](examples/decluttering_card.yaml) into a manual card:

```yaml
type: custom:decluttering-card
template: thermometer
variables:
  - id: abcd
```

Use a new card with a different `id` for each thermometer. If Home Assistant has renamed your entities or appended a suffix due to a collision, check the actual entity IDs and adapt the examples. The `abcd` address suffix is fictional.

The default UI goes green below 37 °C, yellow from 37 °C, orange from 38 °C, red from 38.5 °C. These are configurable display thresholds, not a medical assessment. The result-only card's strict `above: 37` condition can be removed or changed in the template. Frontend versions can change how card-mod styling is applied.

## Entities

Illustrative IDs begin with `sensor.mmc_w505_abcd_` or `binary_sensor.mmc_w505_abcd_`.

| Suffix | Meaning |
| --- | --- |
| `temperature_live` | GATT live temperature during an active connection |
| `temperature_fast` | Stored preliminary quick reading |
| `temperature_full` | Stored final full reading |
| `temperature_result` | Latest stored result (full if received, otherwise quick) |
| `measurement_type` | `fast` or `full` for the latest stored result |
| `measurement_status` | Current measurement status |
| `fast_time`, `full_time`, `measurement_time` | Time HA received the corresponding result |
| `elapsed`, `remaining`, `progress` | Elapsed seconds, remaining seconds and estimated percentage |
| `rssi`, `proxy` | Signal strength and source of the last advertisement (not necessarily the active GATT adapter) |

Binary sensors:

- `measurement_active`: a measurement is in progress.
- `connected`: the integration has a GATT connection.
- `result_fresh`: latest result is less than 24 hours old.

Results persist independently for each device using Home Assistant's Store API. Identical temperatures from new measurements still get new timestamps. Duplicate packets of one session are not meant to refresh its timestamp.

## Limitations

- This is an unofficial integration based on observed device packets, not an official Xiaomi protocol specification. Other firmware or operating modes may behave differently.
- The full-cycle progress is estimated from the observed 305-second cycle, not an exact device-reported percentage.
- Timestamps represent when Home Assistant receives a result; it may be later than the thermometer's actual completion time.
- When an active connection is unavailable, the integration can try reading quick/full results from advertisements, but only after observing the beginning of that session. Live values are not fabricated. A measurement that happened entirely while HA was offline is not guaranteed to be recovered.
- One active BLE connection slot per thermometer is needed for live readings. Multiple devices may compete for available slots.
- The previous result remains visible until a new quick/full result arrives or its freshness expires; an interrupted session can retain its preliminary result.
- For any medical decision, check the reading on the thermometer itself; this project is not a medical device or diagnostic tool.

## Troubleshooting

Check the Bluetooth integration, make sure the device is awake, and confirm that the adapter supports active connections. If a phone app is connected to the thermometer, disconnect it temporarily. The `connected`, `measurement_status`, and `rssi` entities may help diagnose issues.

Enable temporary debug logging using **Developer tools → Actions**:

```yaml
action: logger.set_level
data:
  custom_components.mmc_w505: debug
```

Perform a measurement, then inspect **Settings → System → Logs**. Restore `info` when finished. Before posting logs or screenshots in a public GitHub issue, remove MAC addresses, IP addresses, personal information, and credentials.

## Icons

The integration includes a local icon. [Alternative icons](icon_variants/README.md) can be installed manually; these are unofficial and unrelated to any official Xiaomi branding program.

## Development

```sh
python -m unittest discover -s tests -v
```

The offline tests exercise anonymized packet decoding, quick/full sessions, duplicate results, restored timestamps and expiry, reconnection state and independent thermometers. They do not replace real Home Assistant hardware testing. [GitHub Actions](https://github.com/CasperAVK/xiaomi-mmc-w505/actions) runs these tests when the workflow is uploaded and enabled.

Distributed under the repository's [MIT license](LICENSE). Not affiliated with Xiaomi, Miaomiaoce, ESPHome or Home Assistant.
