"""Offline regression tests with anonymized frames based on device captures."""
import importlib.util
import pathlib
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "mmc_w505"
# Load pure modules without importing the HA entrypoint (HA not installed here).
package = types.ModuleType("mmc_w505")
package.__path__ = [str(ROOT)]
sys.modules["mmc_w505"] = package
from mmc_w505.const import FE95
from mmc_w505.parser import parse_advertisement, parse_frame, is_model, Frame
from mmc_w505.model import Measurement

def adv(hex_string):
    return parse_advertisement({FE95: bytes.fromhex(hex_string)})

def frame(status, elapsed, live, displayed, remaining, duration):
    return Frame(status, elapsed, live, displayed, remaining, duration)

class ProtocolTests(unittest.TestCase):
    def test_advertisement(self):
        d = adv("70 22 91 03 2f cd ab 00 00 00 02 09 0a 00 02 46 0e 07")
        self.assertEqual((d.status, d.temperature), (7, 36.54))
        self.assertFalse(is_model({FE95: bytes.fromhex("70 22 90 03 2f")}))
        self.assertIsNone(adv("70 22 91 03 2f"))
    def test_actual_gatt_packets(self):
        d = parse_frame(bytes.fromhex("00 03 00 ff 1c 00 ff ff c9 0d 3f 0e 03 ff 05 00 05 00"))
        self.assertEqual(d, Frame(3,28,35.29,36.47,5,5))
        d = parse_frame(bytes.fromhex("00 05 00 ff 30 00 ff ff e7 0d e7 0d 03 ff f9 00 0e 01"))
        self.assertEqual(d, Frame(5,48,35.59,35.59,249,270))
        self.assertIsNone(parse_frame(bytes(18)))
        self.assertIsNone(parse_frame(b"\x00"))
    def test_complete_cycle(self):
        m = Measurement()
        base = 100000
        m.frame(frame(2,0,32.06,32.06,29,30),base)
        self.assertTrue(m.active)
        self.assertIsNone(m.results.latest)
        m.frame(frame(3,30,35.33,36.47,5,5),base+30)
        self.assertIsNone(m.results.latest)
        m.frame(frame(7,35,35.43,36.47,60,60),base+35)
        self.assertEqual((m.results.fast, m.results.fast_time), (36.47,base+35))
        m.frame(frame(7,36,35.44,36.47,59,60),base+36)
        self.assertEqual(m.results.fast_time,base+35)
        m.frame(frame(5,50,35.62,35.62,249,270),base+50)
        self.assertEqual(m.remaining,254)
        m.frame(frame(6,300,36.58,36.59,5,5),base+300)
        self.assertEqual(m.results.latest,36.47)
        m.frame(frame(8,305,36.60,36.59,300,300),base+305)
        self.assertEqual(m.results.latest,36.59)
        self.assertEqual(m.results.fast,36.47)
        self.assertFalse(m.active)
        self.assertTrue(m.completed)
        self.assertEqual(m.progress,100)
        m.frame(frame(8,306,36.60,36.59,299,300),base+306)
        self.assertEqual(m.results.full_time,base+305)
    def test_reboot_same_session_and_expiry(self):
        m = Measurement()
        m.frame(frame(7,35,35,36.47,60,60),100035)
        restored = Measurement(m.snapshot())
        self.assertFalse(restored.active)
        restored.frame(frame(7,45,35,36.47,50,60),100045)
        self.assertEqual(restored.results.fast_time,100035)
        restored.frame(frame(8,305,36.6,36.59,300,300),100305)
        self.assertTrue(restored.fresh(100305+86399))
        self.assertFalse(restored.fresh(100305+86400))
    def test_two_identical_measurements_clear_old_full(self):
        m = Measurement()
        m.frame(frame(7,35,35,36.47,60,60),100035)
        m.frame(frame(8,305,36.6,36.59,300,300),100305)
        m.frame(frame(2,0,33,33,29,30),101000)
        m.frame(frame(7,35,35,36.47,60,60),101035)
        self.assertEqual(m.results.fast,36.47)
        self.assertEqual(m.results.fast_time,101035)
        self.assertIsNone(m.results.full)
    def test_passive_fallback_and_stale_result(self):
        m = Measurement()
        start = adv("70 22 91 03 06 cd ab 00 00 00 02 09 0a 00 02 00 00 01")
        fast = adv("70 22 91 03 2f cd ab 00 00 00 02 09 0a 00 02 46 0e 07")
        full = adv("70 22 91 03 31 cd ab 00 00 00 02 09 0a 00 02 44 0e 08")
        m.advertisement(full,100001)
        self.assertIsNone(m.results.latest)
        m.advertisement(start,100010)
        m.advertisement(fast,100050)
        m.advertisement(fast,100051)
        self.assertEqual(m.results.fast_time,100050)
        m.advertisement(full,100310)
        self.assertEqual(m.results.full,36.52)
        self.assertFalse(m.active)
        m.advertisement(full,100320)
        self.assertEqual(m.results.full_time,100310)
    def test_disconnect_preserves_fast_and_later_full(self):
        m = Measurement()
        m.frame(frame(7,35,35,36.47,60,60),100035)
        m.interrupt()
        self.assertFalse(m.active)
        self.assertEqual(m.results.fast,36.47)
        m.frame(frame(5,60,35.8,35.8,239,270),100060)
        self.assertTrue(m.active)
        m.frame(frame(8,305,36.6,36.59,300,300),100305)
        self.assertEqual(m.results.fast_time,100035)
    def test_two_independent_thermometers(self):
        a,b = Measurement(),Measurement()
        a.frame(frame(7,35,35,36.47,60,60),100035)
        b.frame(frame(7,35,35,38.2,60,60),100035)
        self.assertEqual((a.results.latest,b.results.latest),(36.47,38.2))

if __name__ == "__main__":
    unittest.main()
