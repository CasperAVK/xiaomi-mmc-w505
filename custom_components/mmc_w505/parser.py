"""Decoders based on captured MMC-W505 packets, not generic 2A1E."""
from dataclasses import dataclass

from .const import FE95, PROFILES, STATUS_NAMES


@dataclass(frozen=True)
class Advertisement:
    counter: int
    status: int
    temperature: float | None


@dataclass(frozen=True)
class Frame:
    status: int
    elapsed: int
    live: float | None
    displayed: float | None
    remaining: int
    duration: int
    profile: int | None = None


def u16(data: bytes, index: int) -> int:
    return int.from_bytes(data[index:index + 2], "little")


def temperature(data: bytes, index: int) -> float | None:
    raw = u16(data, index)
    return raw / 100 if 0 < raw <= 6000 else None


def service_payload(service_data: dict) -> bytes | None:
    for key, data in service_data.items():
        if str(key).lower() in (FE95, "fe95", "0xfe95"):
            return bytes(data)
    return None


def is_model(service_data: dict) -> bool:
    data = service_payload(service_data)
    return bool(data and len(data) >= 5 and data[2:4] == b"\x91\x03")


def parse_advertisement(service_data: dict) -> Advertisement | None:
    data = service_payload(service_data)
    if (not data or len(data) != 18 or data[:4] != b"\x70\x22\x91\x03"
            or data[12:15] != b"\x0a\x00\x02" or data[17] not in STATUS_NAMES):
        return None
    return Advertisement(data[4], data[17], temperature(data, 15))


def parse_frame(data: bytes) -> Frame | None:
    if (len(data) != 18 or data[1] not in STATUS_NAMES
            or data[0] != 0 or data[2:4] != b"\x00\xff"
            or data[6:8] != b"\xff\xff"):
        return None
    elapsed, remaining, duration = u16(data, 4), u16(data, 14), u16(data, 16)
    if elapsed > 1800 or remaining > duration or duration > 1800:
        return None
    return Frame(data[1], elapsed, temperature(data, 8),
                 temperature(data, 10), remaining, duration,
                 data[12] if data[12] in PROFILES else None)
