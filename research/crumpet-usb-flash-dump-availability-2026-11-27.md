# Crumpet USB connectivity and flash-dump availability — read-only synthesis (2026-11-27)

**Scope:** synthesis of already-published evidence only. No device was accessed, no experiment was run, no exploit is proposed. This note separates two questions that are frequently conflated: (1) whether USB connections can be established on C78MP8 at all, and (2) whether any physical flash dump exists that reverse engineering still needs.

**Evidence levels.** Existing SHA-pinned repository analyses are cited by document. Two upstream pull requests are cited as **third-party reported**: [PR #5](https://github.com/Manantra/echo-dot-crumpet-research/pull/5) and [PR #7](https://github.com/Manantra/echo-dot-crumpet-research/pull/7) were **open and unmerged** as of 2026-11-27, so their contents are maintainer-unverified community reports, not repository-validated results.

## 1. USB connectivity: connections are established; privileged operations are blocked

Third-party reported, not reproduced here:

| Layer | Reported outcome | Source |
|---|---|---|
| Preloader USB `0e8d:2000` | appeared **50/50** power cycles in a timed sweep with crash attempts; on another unit, 36/36 cold-cycle `udev` events | PR #5; PR #7 |
| Preloader handshake / target ID | succeeds; serial-tool handshake answers with target config reporting `memread=false`, `memwrite=false` | PR #5; PR #7 |
| DA upload through Preloader mode | rejected: `0x2001` `DA_IMAGE_SIG_VERIFY_FAIL` and `DA_INVALID_LENGTH`, byte-identical across all four tested crash modes | PR #5; PR #7 |
| Preloader crash/download path | asserts `usbdl_send_da: invalid da parameters` → `PL fatal error`; its USBDL mode does not accept arbitrary DAs | PR #5 |
| BootROM USB `0e8d:0003` | **0 appearances in 50 cycles** with concurrent Kamakiri/Kamakiri2 attempts; 0 with the Action/KCOL0 path grounded, on both macOS and Linux hosts | PR #5; PR #7 |
| DA2 Stage-2 `SYNC` | never demonstrated on any C78MP8; the DA1-ack/DA2-status separation is analyzed in [da1-sha1-status-vs-da2-sync-ack](../docs/da1-sha1-status-vs-da2-sync-ack.md) | existing repo analyses |

**Reading of the evidence** (consistent with the existing [blocker matrix](../docs/crumpet-unlock-blocker-matrix-2026-10-25.md)): the connection layer is not the failure. The device enumerates, handshakes and identifies itself reliably; every path from that connection to memory or flash access is signature-gated or disabled. "No USB connection" is the wrong model; "gatekeeper that answers the door" is the accurate one.

## 2. Flash-dump availability for reverse engineering: three distinct layers

1. **BootROM — no dump exists, and NAND dumping cannot produce one.** The BootROM is mask ROM inside the MT8167/MT8516 SoC, not stored in NAND; a chip-off flash read yields zero BootROM bytes. No MT8167 BootROM dump is referenced or hosted by any source reviewed here. This repository's BROM understanding (USB protocol phases, EMI autoselection behavior, why `0e8d:0003` is not observed) is **inferred** from protocol behavior, pinned DA/preloader/EMI analysis ([BROM EMI analysis](../docs/crumpet-emi-2019-layout-and-brom-nand-gap.md)) and mtkclient's reverse-engineered knowledge — not from BROM bytes.
2. **Boot-chain firmware — already fully available; no physical dump needed.** Official Amazon OTA payloads (2019–2025, manifest SHA-256 verified in this repository, see [verified preloader timeline](../docs/verified-preloader-timeline.md)) contain the preloader, LK, TEE and boot images. These are already the basis of the repository's function-level disassembly work ([LK unlock call graph](../docs/lk-fastboot-unlock-disassembly.md), [TEE load ordering](../docs/tee-load-signature-order.md), [preloader bootstrap](../docs/crumpet-arm-bootstrap-memory-map.md)). Reverse engineering of the boot chain does not require any hardware access.
3. **Full flash contents — exist only in private hands; nothing full is public.** The no-alexa owner reported ~132,000 raw page files plus a decoded image (third-party reported; see the [evidence request](crumpet-hardware-evidence-request-2026-10-11.md)), but the public folder contains only `brhgptpl_0.bin` (196,608 bytes); the raw captures remain private and independently unverified. PR #7 reports a full 18-partition MTD main+OOB dump (568,197,120 bytes page-interleaved, plus a 2,097,152-byte unexposed gap) made via root ADB on one sacrificial unit — likewise unpublished, and MTD-exposed rather than controller-level raw.

**Value assessment.** A physical dump would add device-private data (keys, identifiers, the unexposed gap, bad-block metadata) — material for backup/restore questions, **not** for boot-chain reverse engineering, whose code is already in hand from OTA images. The one genuinely open static-analysis thread named by PR #7 — reconciling the crafted keyed-TEE1 composition against the 2021 preloader's second-subimage load path (observed hang at `blknr=0xE0F, blks=0x108`) — can be worked from already-verified OTA bytes plus the published sanitized UART excerpt, with no device access.

## 3. Limits of this synthesis

- PR #5 and PR #7 are **open, unmerged**; every number in §1 is a single-unit community result pending maintainer verification.
- Both contributing units failed to expose BootROM; upstream issue threads contain third-hand claims of BROM/Kamakiri access on other units that neither contributor reproduced. "Blocked" describes the two tested units, not a proven property of every C78MP8.
- Nothing in this note authorizes any device interaction, DA upload, flashing or hardware modification.

## Sources

- [PR #5 — UART capture, board photos, 50-cycle BROM sweep (open)](https://github.com/Manantra/echo-dot-crumpet-research/pull/5)
- [PR #7 — live 2021 keyed-TEE1 negative result (open)](https://github.com/Manantra/echo-dot-crumpet-research/pull/7)
- Existing repository analyses cited inline; no new firmware images were obtained or inspected for this note.
