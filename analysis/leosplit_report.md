# LeoSplit upstream audit — v1.2.0a1

**Task:** brief §11 task 2 (and the parts of Phase 2 that do not need the disk).
**Date:** 2026-12-30 (UTC).
**Status of this document:** source-level audit plus two local control experiments. No
claim here is about SimCity 64 itself; every finding is about what the tool does.

## Artifact identity

| Field | Value | Status |
|---|---|---|
| Package | `leosplit` on PyPI, summary "64DD disk image splitting and decompilation helpers" | CONFIRMED (PyPI JSON) |
| Version audited | `1.2.0a1`, uploaded 2026-06-01T03:13:12Z (also `1.1.0a1`, same day) | CONFIRMED |
| sdist | `leosplit-1.2.0a1.tar.gz`, 29,469 bytes, SHA-256 `29f94e5f6d4275734a8a0493969cfddf8f07230b7d1dce3b830856d6ed525cce` | CONFIRMED |
| wheel | `leosplit-1.2.0a1-py3-none-any.whl`, 25,465 bytes | CONFIRMED |
| Runtime requirements | `Requires-Python >=3.9`, no third-party runtime dependencies (`requires_dist: None`) | CONFIRMED |
| Source repository | None advertised (`home_page` and `project_urls` absent); no GitHub repo named `leosplit` found | CONFIRMED as "not advertised" |
| Installed for audit | isolated venv, Python 3.13.18, macOS 26.6 arm64, `pip install ./leosplit-1.2.0a1.tar.gz` | CONFIRMED |
| Bundled test suite | `pytest` → 23 passed in 0.06s | CONFIRMED |

Console entry points: `leosplit-manifest`, `leosplit-extract`, `leosplit-asm`,
`leosplit-build` (from `src/leosplit.egg-info/entry_points.txt`).

Pin this version in any reproducible run: `requirements-leosplit.txt`.

## Does it ship a SimCity 64 manifest?

**No.** CONFIRMED.

* The sdist contains only `src/leosplit/**`, `tests/**`, `README.md`, `PKG-INFO`,
  `pyproject.toml`, `setup.cfg`. There is no `.json` or `.yaml` manifest anywhere.
* `simcity64.json` appears only in `README.md`/`PKG-INFO` as the argument to the example
  `leosplit-asm` command, and `DSCJ` appears in the code only as naming data:
  `KNOWN_DISK_TITLES["DSCJ"] = "Sim City 64"` and
  `KNOWN_DISK_BASENAMES["DSCJ"] = "simcity64"` (`disassembler/leosplit_asm.py:57,63`),
  plus `b"SimCity 64"` / `b"SimCity"` in the embedded-title search list (`:216-217`).
* The only SimCity-specific test (`tests/test_asm.py:189-207`) writes a fake
  `NUD-DSCJ-JPN.ndd` and asserts that the *project metadata* resolves to
  name "Sim City 64", basename "simcity64", linker script `simcity64.ld`, code `DSCJ`.
  It does not assert anything about manifest contents or detection.
* The documented example also passes `--name`, `--basename` and `--compiler IDO`
  explicitly, so even the metadata in the README example is overridden, not inferred.

**Consequence:** `simcity64.json` in the brief's example is a file the user must generate
themselves with `leosplit-manifest`; nothing SimCity-specific is distributed.

## What `leosplit-manifest` actually detects

Source: `src/leosplit/manifestor/leosplit_manifest.py`. Three detectors, tried in order,
first non-empty result wins (`main()`, lines 397-403).

### 1. Load-table scan (`find_n64dd_load_table_entries`, lines 113-184)

* Scans **only the first `0x800000` bytes (8 MiB)** of the image (`LOAD_TABLE_SCAN_LIMIT`,
  line 19), every 4 bytes, for 24 bytes readable as six big-endian u32:
  `lba_start, lba_end, load_start, load_end, entry_point, ram_end_again`.
* Accepts a hit when `0 < lba_start < lba_end <= 0x10000`, `lba_end - lba_start <= 0x4000`,
  both RAM bounds in `[0x80000000, 0x80800000)` and `load_start < load_end`
  (lines 134-140). **The fifth word (`entry_point`) and sixth word are not validated.**
* Deduplicates by `(lba_start, lba_end, load_start, load_end)` — two records differing
  only in entry point collapse to the first.
* Clusters hits whose file offsets are within `0x800` of the previous hit; keeps only
  clusters with **≥ 2 hits**; if no cluster qualifies, keeps just the first raw hit
  (lines 152-161). A lone hit can therefore still become a manifest entry.
* `file_name` is the nearest 6-48 character ASCII run in the 512 bytes **before** the
  record (`find_nearby_label`, lines 53-63), filtered against `DELETED/NULL/NONE/BREAKPOINT`,
  else `load_table_<offset>`. This is a guess from adjacent bytes, not a name field.
* `entry_point` in the manifest is **synthesized** when the record's value is outside
  `[load_start, load_end)`: `safe_entry = entry_point if load_start <= entry_point < load_end else load_start`
  (line 170). A manifest `entry_point` equal to `load_address` therefore cannot be
  distinguished from a missing entry point.
* The docstring states the record layout is what "Mario Artist titles keep … inside the
  disk image". Generality to SimCity 64 is exactly what Phase 2 must test.

### 2. DOL fallback (`find_dol_candidates`, lines 272-311)

* Scans every sector-aligned 4-byte step for a **GameCube DOL executable header**
  (`parse_dol_header`, lines 66-110: 7 text + 11 data sections, bss, entry point).
* DOL is a GameCube format. On an N64DD `.ndd` this detector can only produce chance
  matches. Any manifest entry named `file_NN.dol` from this tool is a red flag, not a
  discovery, until proven otherwise against the bytes.

### 3. Metadata fallback (`find_ndd_metadata_entries`, lines 187-269)

* Hard-coded to scan from `0x1CE30` in `0xE8`-byte records for the tokens
  `STW`, `SVR`, `BUUCTF`, `BUUIDX`, `NRMID` — described as "Mario Artist 64DD metadata".
* Emits **placeholders**, not ranges: `lba_start=0`, `lba_length=0`,
  `load_address=0x80000000`, `entry_point=0x80000000`, `size=0`.
* So `0x80000000` and `lba_length 0` in a manifest mean "this fallback fired"; they are
  sentinel values, not evidence of a load address. Entries from this path cannot be
  extracted (`extract_files` rejects `lba_length <= 0`).

### Output format

`sector_size` (default 2048), `source_file`, `file_count`, and per file: `file_id`,
`file_name`, `lba_start`, `lba_length`, `load_address`, `entry_point` (hex strings).
No byte size, no file offset, no confidence, no record offset. The manifestor never
consults the zone LBA map; it records LBA numbers only.

## What `leosplit-extract` does with LBA numbers

Source: `src/leosplit/extractor/leosplit_extract.py`.

* `NDD_LBA_ZONES` (lines 30-47) is a 16-entry table of `(zone, lba_count, block_size)`
  with block sizes from 9,520 to 19,720 bytes. Its counts sum to **4,292 LBAs (0-4291)**
  and its sizes sum to exactly **64,458,560 bytes = `NDD_IMAGE_SIZE`** (verified
  numerically).
* That map is used **only when `len(data) == 64_458_560`** (`get_lba_info`, lines 179-188;
  `read_segment_data` in `leosplit_asm.py:516-528`). For any other image size the tool
  assumes fixed 2,048-byte sectors at `offset = lba * 2048`.
* `leosplit-extract` with no manifest performs MFS carving: it looks for the ASCII ID
  `64dd-Multi` + `02` (ROM) or `01` (RAM) at LBA starts and walks 48-byte directory
  entries (`find_mfs_volumes`, lines 240-285). Extraction from a manifest does not
  require MFS.

### Size discrepancy that matters for this target

| Quantity | Bytes | Status |
|---|---|---|
| LeoSplit full `.ndd` size (zone-map total) | 64,458,560 | CONFIRMED from source |
| MAME `n64dd.xml` image size for `simcity` (and several other 64DD titles) | 70,627,520 | CONFIRMED from upstream `hash/n64dd.xml` |
| `.ndd` logical range LBA 0-4315 described in the brief (LuigiBlood wiki) | 4,316 blocks | SUPPORTED (cited in brief, not re-derived here) |
| LeoSplit zone map coverage | 4,292 blocks (LBA 0-4291) | CONFIRMED from source |

Two open questions follow, both **HYPOTHESIS** until a real image is in hand:

1. A 70,627,520-byte image would take LeoSplit's fixed-2048 branch, where LBA→offset
   arithmetic differs from the zone map beyond LBA 0. Whether that is correct for MAME's
   representation is unverified.
2. LeoSplit's map covers 24 fewer blocks than the 0-4315 range the brief attributes to a
   logical `.ndd` dump. Whether those blocks exist in a given dump, and where, is
   unverified.

## What `leosplit-asm` and `leosplit-build` do

* `leosplit-asm` carves each manifest entry at the LBA offset computed above and writes
  `bin/`, `asm/`, `symbols/`, `macro.inc`, `<basename>.ld`, `Makefile`, and
  `leosplit_workspace.json`. Disassembly is a **hand-written big-endian MIPS subset**
  (`decode_instruction`, lines 288-380): integer ALU, loads/stores, branches/jumps,
  `lui`, `mult/div/mfhi/mflo`, `mfc0/mtc0`, `lwc1/swc1`. COP1/COP2 arithmetic and
  everything else is emitted as `.word 0x…` with a comment. By default the **entire**
  segment is disassembled as code (`normalized_code_ranges`, lines 438-442) unless
  `--code-range` restricts it; data regions are only annotated with "possible ASCII/string
  data" or "zero/data run" hints from `find_data_hints`.
* Compiler inference (`detect_compiler`, lines 227-241) searches the first 4 MiB for
  `SN Systems`, `SN64`, `egcs`, `GCC:`, `gcc version`, `CodeWarrior`; otherwise it returns
  `IDO` with reason "assumed N64/N64DD default; no compiler marker found". `--compiler`
  overrides and records "provided by --compiler". **A compiler named in LeoSplit output
  is never evidence of the real toolchain.**
* `leosplit-build` (`builder/leosplit_build.py`) loads the base image (a byte copy),
  patches each `bin/*.bin` back at its recorded `rom_offset`, writes a new image and
  optionally compares SHA-1 with the original. A pass is expected by construction when
  the bins are unchanged copies; it verifies the carve→patch pipeline does not corrupt
  bytes, **not** that all code was found or that the load map is right.

## Local control experiments (no game data)

Run on synthetic zero-filled files in the audit venv:

| Input | Command | Result | Interpretation |
|---|---|---|---|
| 70,627,520 zero bytes | `leosplit-manifest zero_70MB.bin` | `file_count: 0` | No candidates fabricated from empty data |
| 64,458,560 zero bytes | `leosplit-manifest zero_64MB.bin --verbose` | `Parsed 0 candidate file(s)` | Same |
| 70,627,520 zero bytes | `leosplit-extract zero_70MB.bin --list` | `"lba_map": "fixed"`, `file_count: 0` | CONFIRMED: MAME-sized images take the fixed-2048 branch, not the zone map |

These confirm negative behaviour only; they say nothing about a real disk.

## Audit rules for reading any future SimCity 64 manifest

1. Every entry must name the detector that produced it (load-table, DOL, metadata).
   The manifest does not record this — derive it from `file_name` shape and record it in
   the evidence ledger.
2. Treat an `entry_point` equal to `load_address` as "not recovered" unless the raw
   24-byte record proves otherwise.
3. Treat `file_name` derived from a nearby ASCII string as provisional until the string is
   located and its relationship explained.
4. Any `file_NN.dol` entry or any `0x80000000` placeholder is rejected until proven.
5. Records must be checked against raw disk bytes at the recorded offset, and the scan
   must be repeated manually past offset 0x800000 before concluding "no load table".
6. Do not reuse the tool's compiler field as evidence.
7. Verify the image size branch before trusting any extracted offset.

## Sources

* PyPI JSON: `https://pypi.org/pypi/leosplit/json` (captured 2026-12-30).
* sdist `leosplit-1.2.0a1.tar.gz` (SHA-256 above) — all source line numbers refer to it.
* MAME `hash/n64dd.xml`, `mamedev/mame` master commit `97f2dd1179d9`.
