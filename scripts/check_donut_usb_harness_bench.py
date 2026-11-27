#!/usr/bin/env python3
"""Fail-closed bench-verification checker for a Donut (D9N29T) 3-wire no-VBUS
USB observation harness.

Validates a RECORDED bench-measurement JSON file against constraints C1-C6 of
docs/donut-usb-harness-build-plan-2026-10-27.md. Bench-side only: this tool
never opens a USB or serial device, never touches an Echo, and a PASS here
authorizes NO device contact of any kind.

Hard limits enforced (fail-closed, missing data = failure, never assumed):
  C1 exactly three contacts (gnd, dn, dp) on USB-A pins 4/2/3;
  C2 host VBUS conductor recorded as cut AND individually insulated, with a
     recorded open circuit (>= VBUS open threshold) to every harness contact;
  C3 an off-target contact guard that physically precludes touching
     non-target pads (e.g. the Donut 12 V / ~1.9 V neighbors);
  no shorts between any two contacts;
  host-pin-to-contact continuity within the continuity threshold.

What this tool CANNOT establish: the device-end pad identity (Donut base
board TM1/TM3, TM4, TM5) remains unverified until the actual-unit photograph
checkpoint (Phase H2); wire colors are recorded for reproducibility but are
never trusted for identity; mechanical stability on the real device is NOT
tested here.
"""
import argparse
import json
import sys
from pathlib import Path

CONTACT_NAMES = ("gnd", "dn", "dp")
USB_A_PINS = {"gnd": 4, "dn": 2, "dp": 3}  # USB-A: 1=VBUS, 2=D-, 3=D+, 4=GND
PAIRWISE_PAIRS = ("gnd-dn", "gnd-dp", "dn-dp")

VBUS_OPEN_MIN_OHMS = 1_000_000.0
PAIRWISE_MIN_OHMS = 10_000.0
CONTINUITY_MAX_OHMS = 5.0

REQUIRED_TOP_KEYS = (
    "harness_id", "recorded_utc_date", "host_connector", "vbus_treatment",
    "contacts", "vbus_isolation_ohms", "pairwise_isolation_ohms",
    "off_target_contact_guard", "mechanical", "notes",
)
REQUIRED_CONTACT_KEYS = ("host_pin", "wire_color", "continuity_ohms")


def _is_open(value, threshold):
    return value == "open" or (
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and value >= threshold)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def check_bench(data, continuity_max, vbus_open_min, pairwise_min):
    """Return (ok, report_lines). Fail-closed: any missing or malformed
    entry is a failure, never an assumption."""
    failures = []
    lines = []

    def fail(msg):
        failures.append(msg)

    for key in REQUIRED_TOP_KEYS:
        if key not in data:
            fail("missing top-level key %r" % key)
    if failures:
        return False, failures  # cannot interpret anything else safely

    if data["host_connector"] != "usb-a":
        fail("host_connector must be 'usb-a' (only supported mapping)")
    if not str(data["harness_id"]).strip():
        fail("harness_id must be non-empty")

    contacts = data["contacts"]
    if set(contacts) != set(CONTACT_NAMES):
        fail("contacts must be exactly %s, got %s"
             % (sorted(CONTACT_NAMES), sorted(contacts)))
        return False, failures

    # C1: pin mapping; colors recorded but never trusted for identity.
    for name in CONTACT_NAMES:
        c = contacts[name]
        if not isinstance(c, dict):
            fail("contact %r must be an object" % name)
            continue
        for key in REQUIRED_CONTACT_KEYS:
            if key not in c:
                fail("contact %r missing key %r" % (name, key))
        if c.get("host_pin") != USB_A_PINS[name]:
            fail("contact %r must be USB-A pin %d, got %r"
                 % (name, USB_A_PINS[name], c.get("host_pin")))
        if not str(c.get("wire_color", "")).strip():
            fail("contact %r wire_color must be recorded (not trusted)")

    # C2: VBUS cut + insulated + open to every contact.
    vt = data["vbus_treatment"]
    if not isinstance(vt, dict):
        fail("vbus_treatment must be an object")
    else:
        if vt.get("cut") is not True:
            fail("C2: VBUS conductor must be recorded as cut")
        if vt.get("insulated") is not True:
            fail("C2: cut VBUS conductor must be recorded as individually insulated")
        if not str(vt.get("location", "")).strip():
            fail("C2: VBUS cut location must be recorded")

    iso = data["vbus_isolation_ohms"]
    if not isinstance(iso, dict) or set(iso) != set(CONTACT_NAMES):
        fail("vbus_isolation_ohms must contain exactly %s"
             % sorted(CONTACT_NAMES))
    else:
        for name in CONTACT_NAMES:
            value = iso[name]
            if not _is_open(value, vbus_open_min):
                fail("C2: VBUS-to-%s must be open (>= %s Ohms or 'open'), got %r"
                     % (name, vbus_open_min, value))

    # No shorts between contacts.
    pair = data["pairwise_isolation_ohms"]
    if not isinstance(pair, dict) or set(pair) != set(PAIRWISE_PAIRS):
        fail("pairwise_isolation_ohms must contain exactly %s"
             % sorted(PAIRWISE_PAIRS))
    else:
        for p in PAIRWISE_PAIRS:
            if not _is_number(pair[p]) or pair[p] < pairwise_min:
                fail("short risk: %s isolation must be >= %s Ohms, got %r"
                     % (p, pairwise_min, pair[p]))

    # Continuity of the three conductors.
    for name in CONTACT_NAMES:
        c = contacts[name]
        if isinstance(c, dict) and "continuity_ohms" in c:
            value = c["continuity_ohms"]
            if not _is_number(value) or value > continuity_max:
                fail("contact %r continuity must be <= %s Ohms, got %r"
                     % (name, continuity_max, value))

    # C3: off-target contact guard.
    guard = data["off_target_contact_guard"]
    if not isinstance(guard, dict):
        fail("off_target_contact_guard must be an object")
    else:
        if guard.get("present") is not True:
            fail("C3: off-target contact guard must be present")
        if guard.get("precludes_contact_with_non_target_pads") is not True:
            fail("C3: guard must physically preclude contact with non-target pads")
        if not str(guard.get("description", "")).strip():
            fail("C3: guard description must be recorded")

    # Mechanical bench observations.
    mech = data["mechanical"]
    if not isinstance(mech, dict):
        fail("mechanical must be an object")
    else:
        if mech.get("strain_relief_present") is not True:
            fail("mechanical: strain relief must be present")
        if mech.get("stable_contact_demonstrated_on_bench_fixture") is not True:
            fail("mechanical: stable contact must be demonstrated on the bench fixture")

    lines.append("Harness: %s" % data["harness_id"])
    lines.append("Recorded: %s" % data["recorded_utc_date"])
    if not failures:
        lines.append("Bench constraints: PASS (C1 mapping, C2 VBUS open, "
                     "no shorts, continuity, C3 guard, mechanical)")
        lines.append("LIMIT: device-end TM4/TM5 pad identity NOT verified "
                     "(gated on the Phase H2 actual-unit photograph).")
        lines.append("LIMIT: a bench PASS authorizes NO device contact.")
    else:
        lines.append("Bench constraints: FAIL (%d problem(s))" % len(failures))
    return not failures, failures + lines


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("bench_json", type=Path,
                   help="Recorded bench-measurement JSON file (read-only)")
    p.add_argument("--continuity-max-ohms", type=float, default=CONTINUITY_MAX_OHMS,
                   help="Max host-pin-to-contact Ohms (default %s)"
                        % CONTINUITY_MAX_OHMS)
    p.add_argument("--vbus-open-min-ohms", type=float, default=VBUS_OPEN_MIN_OHMS,
                   help="Min VBUS-to-contact Ohms for 'open' (default %s)"
                        % VBUS_OPEN_MIN_OHMS)
    p.add_argument("--pairwise-min-ohms", type=float, default=PAIRWISE_MIN_OHMS,
                   help="Min contact-to-contact Ohms (default %s)"
                        % PAIRWISE_MIN_OHMS)
    args = p.parse_args()

    try:
        raw = json.loads(args.bench_json.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print("FAIL: cannot read bench JSON: %s" % exc)
        return 2
    if not isinstance(raw, dict):
        print("FAIL: bench JSON top level must be an object")
        return 2

    ok, report = check_bench(raw, args.continuity_max_ohms,
                             args.vbus_open_min_ohms, args.pairwise_min_ohms)
    for line in report:
        print(line)
    print("RESULT:", "PASS" if ok else "FAIL")
    print("This tool validates bench records only; it never opens devices "
          "and grants no device-access authorization.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
