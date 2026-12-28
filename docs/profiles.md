# Xiaomi MMC-W505 v0.1.3 — user profiles

The update adds verified profile decoding from byte 12 (zero-based) of the 18-byte GATT notification on characteristic 0x2A1E. Values 01–03 correspond to P1–P3. Other values are not attributed.

Set the display names per thermometer in Settings → Devices & services → Xiaomi MMC-W505 → Configure. Existing config entries and entity IDs are retained. The generic last result stays available, even if its profile is unknown. Previous stored results are preserved and are not assigned retroactively to a guessed user.

New general sensors: profile, profile_name, result_profile, result_profile_name, and binary_sensor result_recent (60 seconds). Each profile p1_, p2_, p3_ has temperature_fast, temperature_full, temperature_result, measurement_type, fast_time, full_time, measurement_time and binary sensors result_fresh and result_recent. Prefix entity IDs with sensor.mmc_w505_abcd_ or binary_sensor.mmc_w505_abcd_ (replace abcd with the last four digits of the Bluetooth MAC address). Names are assigned independently per thermometer; equal names on different devices are not automatically merged.

The profile result timestamps and quick/full readings persist across HA restarts. Passive-only results are stored generically without a guessed profile. A later matching GATT result in the same session can establish ownership without resetting its timestamp. A quick reading from a different profile is not reassigned.

The freshness checks run at 5-second intervals, so the 60-second display may expire up to five seconds later. Each quick/full result gets its own timestamp; retransmissions do not refresh it. The limit refers to time of reception by HA, not the user's exact completion time while offline.

Profile support is optional. Existing general sensors work independently of profile selection. This integration is not a medical device. Back up HA, update through HACS or replace the custom_components/mmc_w505 directory manually, then restart Core; do not delete existing entries or their .storage/mmc_w505.* stores. If a custom result_recent helper already exists, resolve the entity ID collision before using the new card.

See [Russian documentation](profiles_ru.md) for a detailed guide and the [dashboard examples](../examples/). The offline protocol tests must be supplemented by hardware testing in HA.
