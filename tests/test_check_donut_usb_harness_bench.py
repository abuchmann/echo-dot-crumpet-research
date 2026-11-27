import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_donut_usb_harness_bench.py"
sys.path.insert(0, str(SCRIPT.parent))

import check_donut_usb_harness_bench as checker  # noqa: E402


def base_record():
    """A complete, internally consistent bench record for a valid harness."""
    return {
        "harness_id": "bench-donut-01",
        "recorded_utc_date": "2026-11-27",
        "host_connector": "usb-a",
        "vbus_treatment": {
            "cut": True,
            "insulated": True,
            "location": "red conductor cut at the USB-A connector, sleeve heat-shrunk",
        },
        "contacts": {
            "gnd": {"host_pin": 4, "wire_color": "black", "continuity_ohms": 0.4},
            "dn": {"host_pin": 2, "wire_color": "white", "continuity_ohms": 0.6},
            "dp": {"host_pin": 3, "wire_color": "green", "continuity_ohms": 0.5},
        },
        "vbus_isolation_ohms": {"gnd": "open", "dn": "open", "dp": "open"},
        "pairwise_isolation_ohms": {
            "gnd-dn": 10_000_000.0,
            "gnd-dp": 10_000_000.0,
            "dn-dp": 10_000_000.0,
        },
        "off_target_contact_guard": {
            "present": True,
            "precludes_contact_with_non_target_pads": True,
            "description": "printed spacer masks all non-target pads in the 3x2 cluster",
        },
        "mechanical": {
            "strain_relief_present": True,
            "stable_contact_demonstrated_on_bench_fixture": True,
        },
        "notes": "synthetic baseline record",
    }


class CheckBenchUnitTest(unittest.TestCase):
    def test_valid_record_passes(self):
        ok, report = checker.check_bench(base_record(), 5.0, 1e6, 1e4)
        self.assertTrue(ok)
        self.assertIn("PASS", " ".join(report))

    def test_vbus_not_cut_fails(self):
        rec = base_record()
        rec["vbus_treatment"]["cut"] = False
        ok, report = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)
        self.assertTrue(any("VBUS conductor must be recorded as cut" in r for r in report))

    def test_vbus_cut_but_not_insulated_fails(self):
        rec = base_record()
        rec["vbus_treatment"]["insulated"] = False
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)

    def test_vbus_continuity_to_contact_fails(self):
        rec = base_record()
        rec["vbus_isolation_ohms"]["dp"] = 12.0
        ok, report = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)
        self.assertTrue(any("VBUS-to-dp" in r for r in report))

    def test_vbus_numeric_open_above_threshold_passes(self):
        rec = base_record()
        rec["vbus_isolation_ohms"]["gnd"] = 2_000_000.0
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertTrue(ok)

    def test_pairwise_short_fails(self):
        rec = base_record()
        rec["pairwise_isolation_ohms"]["dn-dp"] = 3.0
        ok, report = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)
        self.assertTrue(any("short risk: dn-dp" in r for r in report))

    def test_excessive_continuity_resistance_fails(self):
        rec = base_record()
        rec["contacts"]["dn"]["continuity_ohms"] = 42.0
        ok, report = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)
        self.assertTrue(any("contact 'dn' continuity" in r for r in report))

    def test_wrong_host_pin_fails(self):
        rec = base_record()
        rec["contacts"]["dp"]["host_pin"] = 1  # VBUS pin, must never happen
        ok, report = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)
        self.assertTrue(any("must be USB-A pin 3" in r for r in report))

    def test_missing_guard_fails(self):
        rec = base_record()
        rec["off_target_contact_guard"]["present"] = False
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)

    def test_guard_present_but_not_preclusive_fails(self):
        rec = base_record()
        rec["off_target_contact_guard"]["precludes_contact_with_non_target_pads"] = False
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)

    def test_extra_contact_key_fails(self):
        rec = base_record()
        rec["contacts"]["vbus"] = {"host_pin": 1, "wire_color": "red",
                                   "continuity_ohms": 0.3}
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)

    def test_missing_mechanical_flag_fails(self):
        rec = base_record()
        rec["mechanical"].pop("strain_relief_present")
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)

    def test_missing_top_level_key_fails_closed(self):
        rec = base_record()
        rec.pop("pairwise_isolation_ohms")
        ok, _ = checker.check_bench(rec, 5.0, 1e6, 1e4)
        self.assertFalse(ok)


class CheckBenchCliTest(unittest.TestCase):
    def run_cli(self, record):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(record, fh)
            path = fh.name
        try:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), path],
                capture_output=True, text=True, timeout=60)
            return proc.returncode, proc.stdout + proc.stderr
        finally:
            Path(path).unlink(missing_ok=True)

    def test_cli_valid_record_exit_zero(self):
        rc, out = self.run_cli(base_record())
        self.assertEqual(rc, 0)
        self.assertIn("RESULT: PASS", out)
        self.assertIn("authorizes NO device contact", out)

    def test_cli_short_record_exit_nonzero(self):
        rec = base_record()
        rec["vbus_treatment"]["cut"] = False
        rc, out = self.run_cli(rec)
        self.assertEqual(rc, 1)
        self.assertIn("RESULT: FAIL", out)

    def test_cli_unreadable_file_exit_two(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "/nonexistent/bench.json"],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("FAIL", proc.stdout)


if __name__ == "__main__":
    unittest.main()
