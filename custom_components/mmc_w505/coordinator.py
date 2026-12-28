"""One connection task per MAC, using Home Assistant's shared BLE scanners."""
import asyncio
from collections.abc import Callable
import logging
from time import monotonic, time

from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components import bluetooth
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from datetime import timedelta

from .const import CHARACTERISTIC, DOMAIN, PROFILES
from .model import Measurement
from .parser import is_model, parse_advertisement, parse_frame

_LOGGER = logging.getLogger(__name__)
SIGNAL_TIMEOUT = 22
NOTIFY_TIMEOUT = 12
RETRY_DELAY = 5
ADVERTISEMENT_AGE = 15


class Thermometer:
    def __init__(self, hass, address, options=None):
        self.hass = hass
        self.address = address.upper()
        self.suffix = self.address.replace(":", "")[-4:].lower()
        self.name = f"MMC-W505 {self.suffix.upper()}"
        self.store = Store(hass, 1, f"{DOMAIN}.{self.address.replace(':', '').lower()}")
        self.model = Measurement()
        self.profile_names = self._profile_names(options or {})
        self.connected = False
        self.rssi = None
        self.source = None
        self._listeners: set[Callable] = set()
        self._unsubs = []
        self._task = None
        self._last_packet = -1e9
        self._last_ad = -1e9
        self._last_ad_timestamp = -1e9
        self._last_attempt = -1e9
        self._visibility = self._visibility_state(time())
        self._stopping = False
        self._want_connection = False
        self._saved_snapshot = self.model.snapshot()

    async def async_load(self):
        restored = await self.store.async_load()
        self.model = Measurement(restored)
        self._saved_snapshot = self.model.snapshot()
        self._visibility = self._visibility_state(time())

    @callback
    def async_subscribe(self, listener):
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def _publish(self):
        snapshot = self.model.snapshot()
        if snapshot != self._saved_snapshot:
            self._saved_snapshot = snapshot
            # Single store per MAC; save completed results immediately on next
            # event-loop turn, independently of HA entity last_changed.
            self.store.async_delay_save(self.model.snapshot, 0)
        self._visibility = self._visibility_state(time())
        for listener in tuple(self._listeners):
            listener()

    @staticmethod
    def _profile_names(options):
        return {p: str(options.get(f"p{p}_name") or "").strip() or f"P{p}"
                for p in PROFILES}

    def profile_name(self, profile):
        return self.profile_names.get(profile)

    @callback
    def update_options(self, options):
        self.profile_names = self._profile_names(options)
        self._publish()

    def _visibility_state(self, now):
        return {p: (self.model.fresh(now, p), self.model.recent(now, p))
                for p in (None, *PROFILES)}

    @property
    def fresh(self):
        return self._visibility[None][0]

    def result_fresh(self, profile=None):
        return self._visibility[profile][0]

    def result_recent(self, profile=None):
        return self._visibility[profile][1]

    @callback
    def async_start(self):
        self._unsubs.append(bluetooth.async_register_callback(
            self.hass, self._advertisement,
            {"address": self.address, "connectable": False},
            bluetooth.BluetoothScanningMode.PASSIVE,
        ))
        self._unsubs.append(async_track_time_interval(
            self.hass, self._tick, timedelta(seconds=5)
        ))
        _LOGGER.debug("%s: started", self.name)

    @callback
    def _advertisement(self, info, change):
        if self._stopping or not is_model(info.service_data):
            return
        now_mono = monotonic()
        # HA may replay cached advertisements after startup. Do not treat old
        # cached data, or delayed packets from a second proxy, as a new session.
        stamp = getattr(info, "time", now_mono)
        if stamp is None:
            stamp = now_mono
        if now_mono - stamp > ADVERTISEMENT_AGE or stamp <= self._last_ad_timestamp:
            return
        self._last_ad_timestamp = stamp
        self._last_ad = now_mono
        self._last_packet = now_mono
        self.rssi = info.rssi
        self.source = info.source
        ad = parse_advertisement(info.service_data)
        if ad is not None:
            self.model.advertisement(ad, time(), connected=self.connected)
            # Do not keep connecting to a finished device in its display phase.
            if ad.status in (1, 2):
                self._want_connection = True
            elif ad.status in (3, 5, 6, 7) and not self.model.completed:
                self._want_connection = True
            elif ad.status == 8:
                self._want_connection = False
        elif not self.model.completed:
            # Valid model but different/short packet: GATT may still be useful.
            self._want_connection = True
        self._publish()
        self._maybe_connect()

    @callback
    def _tick(self, _now):
        if self._stopping:
            return
        changed = False
        if monotonic() - self._last_packet > SIGNAL_TIMEOUT:
            if self.model.active:
                self.model.interrupt()
                changed = True
            self._want_connection = False
        if self._visibility_state(time()) != self._visibility:
            changed = True
        if changed:
            self._publish()
        self._maybe_connect()

    @callback
    def _maybe_connect(self):
        if (self._stopping or not self._want_connection or self.model.completed
                or self._task is not None or monotonic() - self._last_attempt < RETRY_DELAY
                or monotonic() - self._last_packet > SIGNAL_TIMEOUT):
            return
        if bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True) is None:
            return
        self._last_attempt = monotonic()
        self._task = self.hass.async_create_background_task(
            self._connection(), f"{DOMAIN}-{self.suffix}-gatt"
        )

    async def _connection(self):
        client = None
        ended = asyncio.Event()
        last_notify = monotonic()
        finished = False

        def disconnected(_client):
            self.hass.loop.call_soon_threadsafe(ended.set)

        @callback
        def consume(payload):
            nonlocal last_notify, finished
            if self._stopping or finished or ended.is_set():
                return
            frame = parse_frame(payload)
            if frame is None:
                _LOGGER.debug("%s: unrecognized GATT packet %s", self.name, payload.hex())
                return
            last_notify = self._last_packet = monotonic()
            if frame.profile != self.model.profile:
                _LOGGER.debug("%s: GATT profile %s", self.name, frame.profile)
            self.model.frame(frame, time())
            self._publish()
            if frame.status == 8 and frame.displayed is not None:
                finished = True
                self._want_connection = False
                ended.set()

        def notification(_sender, payload):
            self.hass.loop.call_soon_threadsafe(consume, bytes(payload))

        try:
            # Resolve again before each retry so HA can select another proxy.
            device = bluetooth.async_ble_device_from_address(self.hass, self.address, connectable=True)
            if device is None:
                return
            _LOGGER.debug("%s: connecting through HA Bluetooth", self.name)
            async with asyncio.timeout(25):
                client = await establish_connection(
                    BleakClientWithServiceCache, device, self.name,
                    disconnected_callback=disconnected,
                    max_attempts=1, timeout=15,
                )
                if self.model.completed or self._stopping:
                    return
                self.connected = True
                self._publish()
                await client.start_notify(CHARACTERISTIC, notification)
            last_notify = monotonic()
            _LOGGER.debug("%s: subscribed to 2A1E", self.name)
            while not ended.is_set() and client.is_connected and not self._stopping:
                if monotonic() - last_notify > NOTIFY_TIMEOUT:
                    _LOGGER.debug("%s: GATT notify timeout", self.name)
                    break
                try:
                    await asyncio.wait_for(ended.wait(), timeout=1)
                except TimeoutError:
                    pass
        except asyncio.CancelledError:
            raise
        except Exception as err:
            _LOGGER.debug("%s: connection/notification failed: %s", self.name, err, exc_info=True)
        finally:
            ended.set()
            if client is not None and client.is_connected:
                try:
                    async with asyncio.timeout(8):
                        await client.disconnect()
                except Exception as err:
                    _LOGGER.debug("%s: disconnect: %s", self.name, err)
            self.connected = False
            self._task = None
            self._last_attempt = monotonic()
            if not self._stopping:
                self._publish()

    async def async_stop(self):
        self._stopping = True
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._task is not None:
            task = self._task
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await self.store.async_save(self.model.snapshot())
