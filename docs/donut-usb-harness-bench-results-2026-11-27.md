# Donut USB harness — bench results and H0 host readiness (2026-11-27)

> **Separate device and project track. Not Crumpet.** Donut D9N29T / donut, eMMC. Never apply this harness to **C78MP8 / crumpet** or any other device.

**Status: bench-side only. No Echo was connected, opened or photographed.** This document records (a) the host-only readiness check from [Phase B](donut-usb-physical-preflight-2026-10-27.md) and (b) the bench-verification protocol and record format for the [harness build plan](donut-usb-harness-build-plan-2026-10-27.md), to be filled with **observed** meter readings. A bench PASS authorizes **no device contact**.

New fail-closed bench-record checker: [scripts/check_donut_usb_harness_bench.py](../scripts/check_donut_usb_harness_bench.py) with 16 synthetic tests ([tests](../tests/test_check_donut_usb_harness_bench.py)).

## 1. H0 Phase B — host-only readiness (observed, this host, 2026-11-27)

Native Linux host (no VM/WSL/macOS involved), per the preflight requirement:

```text
Linux 6.17.0-42-generic x86_64
lsusb        /usr/bin/lsusb
python3      /usr/bin/python3
sha256sum    /usr/bin/sha256sum
dmesg        /usr/bin/dmesg
udevadm      /usr/bin/udevadm
adb          MISSING
fastboot     MISSING
```

`lsusb` shows only hubs, docks and generic peripherals; **no `0e8d:` (MediaTek) device of any kind is present**, confirming no Echo is attached to this host. Per the preflight, a missing tool only means later preparation is needed: `adb`/`fastboot` are unnecessary for H0/H1 bench work and would only matter for later, separately gated phases. No unlock tooling, no `udev` installer and no Echo interaction was performed.

Full offline suite on this tree: **271/271 pass** (Python 3.12, capstone 5.0.9).

## 2. H1 — bench-verification protocol and record format

**Parts (bench side only):**

| Part | Purpose | Status |
|---|---|---|
| Sacrificial USB-A cable | becomes the 3-wire harness | to be acquired |
| Multimeter with continuity/Ω mode | all proofs below | to be confirmed |
| USB-A breakout/tester board (optional) | host-end pin identification; **not required**: pins can be mapped by probing the four blades inside the plug's mating face (unplugged, logo up: pin 1 VBUS left → pin 4 GND right) with meter continuity to the stripped wires | not needed |
| Scrap 2-mm-pitch header or junk board (bench fixture only, **never an Echo**) | demonstrating stable contact + off-target guard geometry | to be acquired if none at hand |
| Heat-shrink or tape | individual insulation of the cut VBUS conductor | to be acquired |
| 2-mm-pitch pogo pins or header + spacer material | fixture contacts and off-target guard (geometry provisional until Phase H2 photo) | optional at this stage |

**Procedure — record every reading; never assume:**

1. **Cut VBUS.** Cut the red conductor at the host-connector end of the sacrificial cable. Sleeve or tape **each** cut end individually. Record location.
2. **Identify host pins without a breakout board:** with the plug unplugged, hold it logo-up; the four blades left→right are pin 1 = VBUS, 2 = D−, 3 = D+, 4 = GND. Meter continuity from each blade to each stripped wire to establish the true mapping. Wire colors are recorded for reproducibility only; identity comes from the blade probing, not the color. Optional cross-check before cutting: individually tape all stripped ends, plug into a host port, briefly verify ~5 V between the pin-1 and pin-4 wires, unplug again.
3. **Continuity:** measure host pin ↔ harness contact for GND, D−, D+. Each must be ≤ 5 Ω (tool default).
4. **C2 VBUS isolation:** measure cut-VBUS pin ↔ each of the three contacts. All must read open (no beep; or ≥ 1 MΩ). Any low reading means a mistake — stop and rebuild.
5. **Short check:** measure pairwise between the three contacts (GND↔D−, GND↔D+, D−↔D+). All must be ≥ 10 kΩ.
6. **C3 guard:** document the physical mask/spacer that precludes off-target contact on the fixture. Until the Phase H2 photograph exists this is provisional — record what exists.
7. **Mechanical:** strain relief on all conductors; stable contact demonstrated against a bench fixture (e.g. a spare 2-mm-pitch header on a scrap board — **not** any Echo).
8. **Save** the readings in the JSON format below, then run:

```sh
.venv/bin/python scripts/check_donut_usb_harness_bench.py bench-record.json
```

The checker is fail-closed: a missing or contradictory value is a failure, never an assumption. Exit 0 with `RESULT: PASS` is the bench checkpoint.

**Bench record JSON (template — fill with observed values):**

```json
{
  "harness_id": "donut-novbus-01",
  "recorded_utc_date": "YYYY-MM-DD",
  "host_connector": "usb-a",
  "vbus_treatment": {
    "cut": true,
    "insulated": true,
    "location": "describe where the red conductor was cut and insulated"
  },
  "contacts": {
    "gnd": {"host_pin": 4, "wire_color": "...", "continuity_ohms": 0.0},
    "dn":  {"host_pin": 2, "wire_color": "...", "continuity_ohms": 0.0},
    "dp":  {"host_pin": 3, "wire_color": "...", "continuity_ohms": 0.0}
  },
  "vbus_isolation_ohms": {"gnd": "open", "dn": "open", "dp": "open"},
  "pairwise_isolation_ohms": {"gnd-dn": 0.0, "gnd-dp": 0.0, "dn-dp": 0.0},
  "off_target_contact_guard": {
    "present": false,
    "precludes_contact_with_non_target_pads": false,
    "description": "describe the physical mask/spacer, or record not-yet-built"
  },
  "mechanical": {
    "strain_relief_present": false,
    "stable_contact_demonstrated_on_bench_fixture": false
  },
  "notes": ""
}
```

## 3. Evidence labels (per CONTRIBUTING)

- **Observed:** §1 host output on this machine, 2026-11-27.
- **To be observed:** every field in §2's JSON; the checker output line.
- **Hypothesis / not established:** device-end TM4/TM5 pad identity (gated on the Phase H2 actual-unit photograph); mechanical stability against the real recessed pad cluster; any Donut USB enumeration.

No device was accessed in producing this document. A passing bench record remains **read-only preparation** and authorizes no electrical contact with any Echo.
