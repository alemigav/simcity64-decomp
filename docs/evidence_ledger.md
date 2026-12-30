# Evidence ledger

Every discovery gets a dated entry. Status labels are the brief's: `CONFIRMED`,
`SUPPORTED`, `HYPOTHESIS`, `UNKNOWN`, `DISPROVEN`. Rules:

* A claim is only as good as the artifact it cites. Link the artifact, its hash, the
  exact command, and the output.
* Never edit a past entry to change its conclusion. Supersede it with a new dated entry
  that says what changed and why.
* Entries about the game itself require the game's own bytes. Entries about a tool may
  cite the tool's source, which is what most of the current ledger does.
* Local artifacts (the dump, extracted segments, disassembly) stay out of git. Record
  their hashes and paths under `evidence/local/`.

## Ledger — 2026-12-30

Investigator: MiMo agent (session 2026-12-30), for user `alemigav`.

### E-001 — MAME metadata for SimCity 64 matches the brief

* **Claim:** MAME's `n64dd.xml` lists software `simcity` ("Sim City 64"), serial
  `NUD-DSCJ-JPN`, release `20000223`, alternates title `シムシティー64`, rom
  `sim city 64 [nud-dscj-jpn].bin` with size 70,627,520, CRC32 `0b253f8f`, SHA-1
  `ebac4aaa4737f1fa58453fbb7bfb05b8012c5d3d`.
* **Status:** CONFIRMED (upstream file read directly).
* **Artifact:** `mamedev/mame` `hash/n64dd.xml` at master commit `97f2dd1179d9`
  (2026-12-30T10:46:49Z); file SHA-256 `0bbe1c9cff050d52e39358c2f162aaea8b85d20dbe16626795a260a378abadfb`.
* **Reproduction:** `curl -L https://raw.githubusercontent.com/mamedev/mame/master/hash/n64dd.xml`
  then read the `<software name="simcity">` block.
* **Interpretation:** brief §2 table is accurate as of today.
* **Alternative explanations:** none apparent; values matched verbatim.
* **Next test:** compare a user-supplied dump with `scripts/inspect_disk.py`.

### E-002 — The MAME image size 70,627,520 is not SimCity-specific

* **Claim:** the same `size="70627520"` dataarea appears for unrelated 64DD entries in
  `n64dd.xml` (e.g. the Randnet browser `nud-drdj-jpn`, and an `sm64` disk entry).
* **Status:** CONFIRMED (same artifact as E-001).
* **Interpretation:** a dump whose only match is the byte length has **not** been
  identified. `inspect_disk.py` reports such a file as `partial-match` and says so.
* **Next test:** none needed.

### E-003 — LeoSplit 1.2.0a1 is the current PyPI release and installs cleanly

* **Claim:** PyPI serves `leosplit` 1.2.0a1 (sdist SHA-256
  `29f94e5f6d4275734a8a0493969cfddf8f07230b7d1dce3b830856d6ed525cce`, 29,469 bytes;
  wheel 25,465 bytes), uploaded 2026-06-01, with `1.1.0a1` the only other release.
  It declares no runtime dependencies and `>=3.9`. Installed into a fresh venv, its
  bundled suite passes 23/23.
* **Status:** CONFIRMED.
* **Artifact:** `https://pypi.org/pypi/leosplit/json`; sdist `leosplit-1.2.0a1.tar.gz`.
* **Reproduction:** `python3 -m venv venv && venv/bin/python -m pip install ./leosplit-1.2.0a1.tar.gz pytest && venv/bin/python -m pytest tests`.
* **Interpretation:** brief §5.1 version and date are accurate. Alpha package, no public
  source repo advertised, `simcity64.json` is not shipped (see E-004).

### E-004 — LeoSplit contains no SimCity 64 manifest and no SimCity-specific detector

* **Claim:** the sdist ships only source, tests, README and packaging. `DSCJ` occurs only
  in `KNOWN_DISK_TITLES` / `KNOWN_DISK_BASENAMES` and the embedded-title pattern list in
  `disassembler/leosplit_asm.py`; `simcity64.json` occurs only in the README example
  command, which also passes `--name`, `--basename`, `--compiler` explicitly. The one
  SimCity test asserts project-metadata naming only.
* **Status:** CONFIRMED (source + file listing read).
* **Artifact:** sdist, `src/leosplit/disassembler/leosplit_asm.py:55-64,214-224`,
  `tests/test_asm.py:189-207`.
* **Interpretation:** the manifest must be generated from a real image; nothing is
  pre-validated for this title.

### E-005 — Load-table detection is a single 24-byte signature, Mario Artist-derived, first 8 MiB only

* **Claim:** `find_n64dd_load_table_entries` scans bytes `[0, 0x800000)` in 4-byte steps
  for six big-endian u32 `lba_start, lba_end, load_start, load_end, entry_point,
  ram_end_again`; validates fields 1-4 only; dedupes ignoring entry point; keeps clusters
  (gap ≤ 0x800) of ≥ 2 hits, or the first raw hit if none; names entries from a nearby
  ASCII string or `load_table_<offset>`; and **replaces** an out-of-range entry point
  with `load_start`.
* **Status:** CONFIRMED for the code behaviour. Whether this signature finds anything in
  SimCity 64 is UNKNOWN (needs the disk).
* **Artifact:** `src/leosplit/manifestor/leosplit_manifest.py:19,113-184`
  (`safe_entry` at line 170).
* **Interpretation:** a future manifest's `entry_point` equal to `load_address` must be
  logged as "not recovered". Absence of entries would only rule out this signature in
  the first 8 MiB, not rule out a load table existing elsewhere or in another layout.
* **Next test:** run on the dump; independently scan the whole image for the same
  signature and for plausible LBA/RDRAM pairings; compare with raw bytes.

### E-006 — The DOL and metadata fallbacks cannot produce trustworthy SimCity entries

* **Claim:** fallback 2 parses GameCube DOL headers at sector-aligned offsets; fallback 3
  scans fixed offset `0x1CE30` in `0xE8` records for `STW/SVR/BUUCTF/BUUIDX/NRMID`
  (Mario Artist tokens) and emits placeholder entries (`lba_start=0`, `lba_length=0`,
  `load_address=entry_point=0x80000000`, `size=0`).
* **Status:** CONFIRMED (code). DOL is a GameCube format, so on N64DD data its hits can
  only be coincidental (SUPPORTED reasoning from format definition).
* **Artifact:** `leosplit_manifest.py:66-110,187-311`; `leosplit_extract.py:406-407`
  (rejects `lba_length <= 0`, so placeholder entries cannot be extracted).
* **Interpretation:** any `file_NN.dol` or `0x80000000` entry is a detector artefact.

### E-007 — LeoSplit's zone LBA map is used only at exactly 64,458,560 bytes

* **Claim:** `NDD_LBA_ZONES` (16 zones, block sizes 9,520-19,720) sums to 64,458,560 bytes
  over 4,292 LBAs (0-4291) — computed independently and equal to `NDD_IMAGE_SIZE`.
  `get_lba_info()` returns zone entries only when `image_size == 64_458_560`, otherwise
  `offset = lba * sector_size` (default 2,048). The manifestor never consults the map.
  Confirmed behaviourally: a 70,627,520-byte zero file reported `"lba_map": "fixed"` from
  `leosplit-extract --list`.
* **Status:** CONFIRMED.
* **Artifact:** `leosplit_extract.py:15,24-47,91-103,179-188,510`; `leosplit_asm.py:516-528`.
* **Interpretation:** offset correctness for the real dump hinges on which size class it
  falls into.

### E-008 — Two unresolved size/coverage mismatches between the brief, MAME, and LeoSplit

* **Claim:** MAME's listed SimCity image is 70,627,520 bytes (E-001); LeoSplit's variable
  map covers 64,458,560 bytes / 4,292 blocks (E-007); the brief (§4) describes an `.ndd`
  logical dump as covering LBA 0-4315, i.e. 4,316 blocks.
* **Status:** the three numbers: CONFIRMED. The consequences: HYPOTHESIS.
* **Hypotheses:**
  1. On a 70,627,520-byte image, LeoSplit's fixed-2048 branch would mislocate any LBA
     whose real block size differs from 2,048 (all of them in the zone model).
  2. LeoSplit's map is 24 blocks short of the 0-4315 range the brief cites.
* **Alternative explanations:** MAME's `.bin` may include data outside the logical LBA
  space; the brief's 4315 figure may describe a different dump revision; LeoSplit's map
  may be a different disk layout variant.
* **Next test:** with a verified dump, check size first; if not 64,458,560, do not use
  LeoSplit extraction offsets until the LBA layout is independently derived. Record
  which blocks fall in 4292-4315 if present.

### E-009 — LeoSplit's SHA-1 rebuild comparison passes by construction for unchanged bins

* **Claim:** `leosplit-build` copies the base image into a bytearray, writes each
  `bin/*.bin` back at its recorded `rom_offset`, writes the result and SHA-1-compares it
  to `--compare` (normally the original). With unmodified bins taken from that same base
  the comparison is tautologically equal.
* **Status:** CONFIRMED (code read; not yet run on game data).
* **Artifact:** `builder/leosplit_build.py:23-41,44-73,84-100,148-157`.
* **Interpretation:** a pass demonstrates the carve→patch path does not corrupt bytes.
  It does not show discovery is complete or the load map is correct — consistent with
  brief §5.1.

### E-010 — LeoSplit's compiler field is an assumption unless overridden

* **Claim:** `detect_compiler` searches the first 4 MiB for `SN Systems`, `SN64`, `egcs`,
  `GCC:`, `gcc version`, `CodeWarrior`; with no marker it returns `IDO` with reason
  "assumed N64/N64DD default; no compiler marker found". `--compiler` overrides and
  records "provided by --compiler".
* **Status:** CONFIRMED.
* **Artifact:** `disassembler/leosplit_asm.py:227-241,271-275`.
* **Interpretation:** `--compiler IDO` in the README example is a flag value, not
  evidence. The real toolchain remains UNKNOWN.

### E-011 — LeoSplit's disassembly is a provisional MIPS subset that defaults to code-everywhere

* **Claim:** `decode_instruction` decodes a hand-written subset of big-endian MIPS
  (integer ALU, loads/stores incl. `lwc1/swc1`, branches/jumps, `lui`, mult/div, `mfc0/mtc0`);
  COP1/COP2 and other encodings become `.word`. Without `--code-range` a segment is
  disassembled in full as code; data is only hinted by ASCII-run and zero-run heuristics.
* **Status:** CONFIRMED.
* **Artifact:** `disassembler/leosplit_asm.py:288-380,406-442`.
* **Interpretation:** listings are analysis material, not semantically validated code.
  Undecoded `.word` lines in an FPU/VU-heavy title are decoder gaps, not proof of data.

### E-012 — No prior SimCity 64 decompilation / recompilation / native port found in indexed sources

* **Claim:** GitHub repository and code searches plus PyPI turned up no such project.
  One related artifact exists: `PeterLemon/N64` → `Translate/SimCity-64` (krom's
  Japanese-to-English translation patch, bass sources + xdelta3 for `.ndd` and cart
  `.n64`), which is translation work, not a decompilation.
* **Status:** SUPPORTED (absence in sources searched); existence and nature of the
  translation patch: CONFIRMED from its README and asm.
* **Artifact:** [analysis/source_recheck.md](../analysis/source_recheck.md) lists every
  query and result.
* **Alternative explanations / limits:** GitLab, sourcehut, romhacking.net, 64DD.org
  forums, Discord, archive.org were not searched; private work is invisible to search.

### E-013 — No target disk image is available in the workspace

* **Claim:** as of 2026-12-30 the project workspace and the user's home directory
  (excluding system libraries) contain no `.ndd`, `.d64`, `DSCJ`, or `NUD-DSCJ-JPN`
  image. Only the brief `.md` was supplied.
* **Status:** CONFIRMED (filesystem search).
* **Interpretation:** Phases 1-5 and the disk-executing parts of Phase 0/2 are blocked.
  Nothing in this repository may claim to describe the real disk's contents yet.
* **Next step:** user supplies a legally obtained dump locally; run
  `scripts/inspect_disk.py` and open the Phase 0 / Phase 1 issues.

### E-014 — LeoSplit fabricates no candidates from empty data (negative controls)

* **Claim:** zero-filled files of 70,627,520 and 64,458,560 bytes yield `file_count: 0`
  from `leosplit-manifest`; `leosplit-extract --list` on the first reports
  `"lba_map": "fixed"` and zero MFS entries.
* **Status:** CONFIRMED (run in the audit venv on synthetic files; no game data).
* **Interpretation:** the tool is silent rather than speculative on empty input; says
  nothing about real data.

## How to add an entry

Copy this block into a new dated section, numbered next:

```text
### E-NNN — short claim title
* Claim:
* Status: CONFIRMED | SUPPORTED | HYPOTHESIS | UNKNOWN | DISPROVEN
* Artifact / file (+ SHA-256):
* Disk offset / LBA (if applicable):
* RDRAM address / range (if applicable):
* Tool and version:
* Reproduction steps / exact command:
* Output path and hash:
* Interpretation:
* Alternative explanations:
* Next test (+ pass/fail criterion):
```
