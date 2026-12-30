# SimCity 64 (N64DD) — Reverse-Engineering & Decompilation Foundation

Preservation-oriented reverse-engineering effort for the Japanese retail 64DD release of
*Sim City 64* (シムシティー64), disk code **DSCJ0**, product serial **NUD-DSCJ-JPN**.

The founding document is [docs/project_brief.md](docs/project_brief.md). Read it before
contributing: it defines the evidence labels (`CONFIRMED` / `SUPPORTED` / `HYPOTHESIS` /
`UNKNOWN` / `DISPROVEN`), the anti-hallucination rules, and the phase plan that this
repository is organised around.

> **Scope.** This project starts as reverse engineering, not as a port. The first
> engineering question is *"what exactly is on this disk, how does the N64DD load it, and
> can we reproduce that mapping from evidence?"* A matching decompilation, a static
> recompilation (e.g. N64Recomp), and a native port are separate routes that are chosen
> only after the disk and runtime are characterised.

## Current status

| Area | State | Where |
|---|---|---|
| Public-source recheck for prior SimCity 64 RE work | Done — none found in indexed sources reviewed | [analysis/source_recheck.md](analysis/source_recheck.md) |
| LeoSplit upstream inspection (v1.2.0a1) | Done — source read, tests run, limits documented | [analysis/leosplit_report.md](analysis/leosplit_report.md) |
| Target disk image | **Not yet supplied** — no dump exists in the workspace | [evidence/disk_identity.md](evidence/disk_identity.md) |
| LeoSplit manifest / extraction / rebuild | Blocked on a verified disk image | GitHub issues |
| Disk-to-RDRAM map, Ghidra validation, emulator baseline | Blocked on a verified disk image and manifest | GitHub issues |

Everything that can be established without the copyrighted disk image has been done.
The remaining phases are tracked as GitHub issues grouped by phase milestones; start with
the `input-needed` issue for a dump.

## No game data in this repository

This repository contains **no** disk images, ROM images, extracted segments, disassembly
of game code, or other copyrighted game data. It contains tooling, documentation, and
evidence records that point at a dump the researcher supplies locally. `.gitignore`
blocks the common image and binary extensions as a safety net. See
[docs/evidence_ledger.md](docs/evidence_ledger.md) for how to record local artifacts
(hash + location) without publishing their bytes.

## Quick start

### 1. Fingerprint your own disk image (Phase 0)

You need a legally obtained dump. Keep it read-only; the script never writes to it.

```bash
python3 scripts/inspect_disk.py /path/to/your/dump.ndd --json evidence/local/disk_hashes.json
```

The script records byte length, SHA-256, SHA-1, CRC32, a size-based format hint, and
compares the result with the MAME software-list metadata for `NUD-DSCJ-JPN`
(size `70,627,520`, CRC32 `0b253f8f`,
SHA-1 `ebac4aaa4737f1fa58453fbb7bfb05b8012c5d3d`). Size-based hints are heuristics, not
proof of format — treat them as `HYPOTHESIS` until checked against raw bytes.

Run the script's tests (stdlib `unittest`, no dependencies; pytest also collects them):

```bash
python3 -m unittest discover -s tests
```

### 2. Install the pinned LeoSplit (Phase 2, isolated environment)

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-leosplit.txt
.venv/bin/leosplit-manifest --help
```

### 3. Run LeoSplit against the image (Phase 2)

```bash
.venv/bin/leosplit-manifest /path/to/dump.ndd -o evidence/local/leosplit_manifest.json --verbose
```

Before trusting the output, read the caveats in
[analysis/leosplit_report.md](analysis/leosplit_report.md): the detector scans only the
first 8 MiB for one 24-byte record layout derived from Mario Artist titles, fabricates an
`entry_point` when the record's entry field is out of range, and only uses its variable
zone LBA map when the image is exactly 64,458,560 bytes.

## Repository layout

```text
docs/
  project_brief.md        Founding brief (verbatim copy)
  evidence_ledger.md      Dated claim → evidence → reproduction ledger
analysis/
  source_recheck.md       Prior-art recheck (brief §11 task 1)
  leosplit_report.md      LeoSplit 1.2.0a1 upstream audit (brief §11 task 2)
evidence/
  disk_identity.md        Phase 0 identity record — pending a user-supplied dump
  tool_versions.txt       Recorded tool/runtime versions
scripts/
  inspect_disk.py         Read-only disk fingerprint + MAME metadata comparison
tests/
  test_inspect_disk.py    Tests for the fingerprint script
requirements-leosplit.txt Pinned LeoSplit pre-release
```

Directories that the brief proposes but that would be empty today (`asm/`, `src/`,
`manifests/`, `analysis/experiments/`, `third_party/`) are created only when there is
evidence-backed content for them.

## Legal

*Sim City 64* is © Nintendo / HAL Laboratory. This project distributes no game content.
Supply your own legally obtained dump; do not upload it or anything extracted from it.
