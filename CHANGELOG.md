# Changelog
## [0.1.3] - 2026-12-28

### Added
- Automatic P1, P2 and P3 profile detection.
- Configurable user profile names.
- Independent measurement results and timestamps per profile.
- General and per-profile result_recent binary sensors.
- New Decluttering Card and AlertTicker examples.

### Improved
- Persistent measurement history.
- Duplicate BLE packet handling.
- Profile-aware quick and full measurement processing.
- Extended automated protocol tests.

### Compatibility
- Existing entities and device configurations are preserved.
- Profile support is optional.
- No changes to ESPHome Bluetooth Proxy firmware are required.
## 0.1.2 — HACS installation and repository improvements

- Confirmed successful installation via HACS.
- Added a one-click HACS installation link.
- Added HACS and Hassfest validation workflows.
- Improved integration metadata.
- Updated English and Russian documentation.
- Added thermometer product photo and dashboard preview.
- No changes to the measurement logic.
## 0.1.1 — first public release

- Retain the tested 0.1.1 Bluetooth measurement logic and per-device storage.
- Remove the redundant display-temperature entity from 0.1.0; preserve live, quick and full result entities.
- Add local integration icons and optional variants.
- Add GitHub and HACS metadata, bilingual documentation, optional basic and animated Lovelace examples, and offline regression tests.
- Anonymize MAC bytes in advertisement fixtures and use fictional addresses in examples.

## 0.1.0 — initial local prototype

- Decode MMC-W505 BLE advertisements and GATT notifications.
- Track quick/full readings, progress, timestamps and freshness across restarts.
