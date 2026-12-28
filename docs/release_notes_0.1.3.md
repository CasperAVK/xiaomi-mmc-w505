## 0.1.3 — User profiles and recent results

- Decode verified P1–P3 profile IDs from the MMC-W505 GATT measurement frame.
- Configure a display name for each profile per thermometer without restarting a measurement.
- Retain separate quick/full results, timestamps and freshness entities per profile.
- Add a one-minute result_recent binary sensor (general and per profile).
- Preserve existing entity IDs, device configuration and previous stored results.
- Keep passive-only results unassigned unless confirmed by a matching GATT result.
- Add example dashboard cards for profile results and AlertTicker.
- Expand offline regression tests for profile decoding, storage migration, repeat packets and expiry.
