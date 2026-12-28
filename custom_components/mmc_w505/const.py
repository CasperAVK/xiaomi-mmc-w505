DOMAIN = "mmc_w505"
FE95 = "0000fe95-0000-1000-8000-00805f9b34fb"
CHARACTERISTIC = "00002a1e-0000-1000-8000-00805f9b34fb"
PLATFORMS = ["sensor", "binary_sensor"]
ACTIVE_STATES = {1, 2, 3, 5, 6, 7}
STATUS_NAMES = {
    1: "starting", 2: "fast_measuring", 3: "fast_calculated",
    7: "fast_ready", 5: "full_measuring", 6: "full_calculated", 8: "completed",
}

PROFILES = (1, 2, 3)
RESULT_FRESH_SECONDS = 86400
RESULT_RECENT_SECONDS = 60
