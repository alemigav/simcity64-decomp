# SimCity 64 (Nintendo 64DD)
## Reverse-Engineering, Decompilation, Static-Recompilation, and Native-Port Foundation Brief

**Research snapshot:** 2026-12-30  
**Project status:** exploratory; no verified game-specific decompilation or native recompilation project identified in the public-source review summarized here.  
**Primary target:** the Japanese retail 64DD release of *Sim City 64* (シムシティー64), disk code **DSCJ0**.  
**Intended audience:** an LLM acting as a careful reverse-engineering research assistant, documentation analyst, and engineering copilot.

---

# 0. Instructions to the LLM using this document

You are assisting with the investigation and possible reconstruction of *Sim City 64* for the Nintendo 64 Disk Drive (64DD). Treat this document as a **starting knowledge base**, not as a complete technical specification.

Your highest priorities are:

1. **Establish facts from artifacts.** Prefer the actual disk image, raw bytes, reproducible tool output, source code, emulator traces, and primary technical documentation over unsourced summaries.
2. **Separate evidence from inference.** Label every significant statement as one of:
   - `CONFIRMED`: directly established by an artifact, reproducible test, or reliable documentation.
   - `SUPPORTED`: strong evidence, but not yet directly verified against the target disk/game.
   - `HYPOTHESIS`: plausible interpretation requiring testing.
   - `UNKNOWN`: not yet investigated or not established.
   - `DISPROVEN`: contradicted by evidence; retain the reason and source.
3. **Never invent offsets, addresses, symbols, file names, data structures, APIs, compiler settings, or game subsystems.** A plausible-looking value is still fabricated if it has not been measured.
4. **Preserve original evidence.** Never modify the user's only disk image. Work on verified copies, record hashes, and make extraction/rebuild steps reproducible.
5. **Keep a chain of evidence.** Every discovered code/data segment should have its source disk location, length, load address (if known), entry point (if known), extraction method, and confidence level.
6. **Distinguish the project paths.** Matching decompilation, static recompilation, and a new native implementation are related but different engineering outcomes. Do not call one another by the wrong name.
7. **Do not assume generic 64DD tools apply to this title.** In particular, available MFS documentation does not currently list *Sim City 64* among its known MFS-using titles. Test the target disk before relying on MFS extraction.
8. **Do not assume the LeoSplit sample manifest exists.** Its documentation demonstrates a command using `simcity64.json`; it does not establish that a complete SimCity 64 manifest ships with the package.
9. **Verify tool capabilities against the installed version.** LeoSplit is published as an alpha pre-release. N64Recomp's interface and requirements may change. Pin versions and archive help output/source commit identifiers.
10. **Make the next action concrete.** Prefer small experiments with explicit inputs, commands, expected outputs, and pass/fail criteria over speculative architectural essays.

When reporting technical results, use this format:

```text
Claim:
Status: CONFIRMED | SUPPORTED | HYPOTHESIS | UNKNOWN | DISPROVEN
Evidence:
Artifact / file:
Disk offset or LBA:
RDRAM address / range:
Tool and version:
Reproduction steps:
Alternative explanations:
Next test:
```

If asked to write code, first state which artifact and behavior the code is intended to process. Include input validation, bounds checks, deterministic output, and tests. Do not silently reinterpret unknown fields or bytes.

---

# 1. Executive summary

*Sim City 64* is a Japanese Nintendo 64DD game released on **2000-02-23**. The 64DD community database identifies the retail disk as **DSCJ0**; MAME's N64DD software-list metadata identifies the product serial as **NUD-DSCJ-JPN**. The game was developed by HAL Laboratory and is a fully 3D city-building entry related to the earlier SNES *SimCity*. Its distinctive features include exploring one's own city on foot and interacting with citizens. The 64DD community's game notes also describe importing custom citizen animations from *Mario Artist Paint Studio*.

The public-source review for this brief did **not** identify a dedicated, established *Sim City 64* C decompilation, matching decompilation, or N64Recomp-based native port. This is a finding about the sources searched, not proof that no private, obscure, or newly created work exists.

The most immediately relevant tool is **LeoSplit**, a Splat-like toolkit for 64DD disk images. Its published documentation explicitly demonstrates a SimCity 64-flavoured invocation, with disk name `NUD-DSCJ-JPN.ndd`, manifest name `simcity64.json`, and compiler guess `IDO`. LeoSplit can detect 64DD load-table records, extract mapped segments, emit big-endian MIPS assembly and rough symbol hints, generate a rebuild workspace, and compare a rebuilt disk image with the original using SHA-1. It is still an **alpha pre-release**, and the example command does not prove that a verified SimCity 64 manifest is already available.

Recommended strategy:

1. Acquire or use a legally obtained, clean dump of the retail disk.
2. Record its cryptographic hashes and compare them to available preservation-database metadata.
3. Inspect the disk format and run LeoSplit's manifest-generation workflow.
4. Determine how this specific game stores and loads executable code and data. Do not presume it uses MFS.
5. Build an evidence-backed disk/LBA-to-RDRAM map.
6. Only then choose between a matching decompilation project, a static-recompilation pipeline, or both.

The first deliverable should be a **reproducible disk inventory and executable-load map**, not a premature C codebase.

---

# 2. Target identification and verified metadata

| Field | Current value | Evidence status / notes |
|---|---|---|
| Title | *Sim City 64* / シムシティー64 | Confirmed by 64DD database and MAME software list. |
| Platform | Nintendo 64 Disk Drive (64DD) | Confirmed. This is a disk title, not a standard N64 cartridge release. |
| Developer | HAL Laboratory | Supported by the 64DD community explainer. Verify against packaging/manual if a primary source is found. |
| Japanese retail release date | 2000-02-23 | Listed by the 64DD database and games page. |
| Disk ID | `DSCJ0` | Listed by the 64DD database for the retail disk. |
| Product serial | `NUD-DSCJ-JPN` | Listed by MAME's N64DD software metadata. |
| MAME software-list filename | `sim city 64 [nud-dscj-jpn].bin` | Metadata label; not necessarily the filename a local dump uses. |
| MAME-listed image size | `70,627,520` bytes | One MAME software-list entry. Use as a cross-check, not as the only test of dump validity. |
| MAME-listed CRC32 | `0b253f8f` | One MAME software-list entry. |
| MAME-listed SHA-1 | `ebac4aaa4737f1fa58453fbb7bfb05b8012c5d3d` | One MAME software-list entry. Confirm against the same dump format before treating as canonical. |
| English translation | Version `0.6.38`, credited to ozidual and krom on 64DD.org | The 64DD database lists it; the 2026 explainer describes the translation as unfinished. A translation patch is not a decompilation. |
| Public dedicated decomp/recomp project | Not identified in the reviewed public sources | Absence from this search is not proof of nonexistence. Recheck repositories and community forums before publishing a definitive claim. |

## Gameplay and design context

The game is described as a fully 3D *SimCity* title, drawing on *SimCity 2000* while retaining a more approachable structure associated with the SNES game. The player can walk around the city and speak with citizens. The 64DD community explainer also notes that custom citizen animations can be imported from *Mario Artist Paint Studio*.

Treat these descriptions as high-level gameplay context. They do **not** establish the engine architecture, simulation algorithms, data layouts, file formats, or exact runtime dependencies.

## Dump identity and integrity

A retail disk dump reported as `NUD-DSCJ-JPN` should be checked against the metadata above. Do not assume that all files named `.ndd`, `.bin`, or `simcity64` contain the same representation. The 64DD ecosystem includes multiple image formats and conversions.

Before analysis, record at least:

- Original filename and source/provenance.
- Exact byte length.
- SHA-256 and SHA-1 of the complete file.
- CRC32 if convenient.
- Detected image format (`.ndd`, `.d64`, MAME `.disk`, or another representation).
- Tool and version used to identify/convert it.
- Whether the image is a clean dump, used dump, normalized image, patched image, or translated image.

Keep the untouched input read-only. Never overwrite it with a translated, normalized, split, or rebuilt output.

---

# 3. Do not conflate the four possible project outcomes

These goals overlap, but they are not interchangeable.

## 3.1 Reverse engineering / disassembly

Goal: understand the original program and data structures.

Typical outputs:

- Disk layout and executable inventory.
- MIPS disassembly.
- Function boundaries and cross-references.
- Memory maps and overlay/load information.
- Asset and compression format documentation.
- Named symbols supported by evidence.

A disassembly is not recovered original C source.

## 3.2 Matching decompilation

Goal: reconstruct human-readable C and assembly source that can be compiled to reproduce the original executable bytes, ideally byte-for-byte.

Typical outputs:

- A function-by-function C reconstruction.
- Original or compatible toolchain configuration.
- Linker scripts and segment definitions.
- Matching-build tests and binary-diff reports.
- Documentation of compiler quirks, libraries, and assembly substitutions.

This is the strongest route for understanding and maintaining the original program as source, but it requires much more than disassembling it.

## 3.3 Static recompilation

Goal: translate original MIPS instructions into host-compiled C functions while preserving their behavior through a compatibility runtime.

The N64: Recompiled project is an existing general-purpose framework for this class of work. Its current README says it consumes an ELF file plus symbol/metadata information, translates instructions into C, and expects a runtime to supply required behavior. It documents support for statically linked and relocatable overlays, while some relocation and RSP-overlay details remain limitations or future work.

Static recompilation is not the same as reconstructing original C source. It can be a much shorter path to a native executable, but it still requires a sound account of code segments, symbols, memory, hardware-facing calls, and disk/runtime behavior.

## 3.4 Native port / reimplementation

Goal: reproduce the game on a modern host with an intentionally designed platform layer.

Potential modern platform services include:

- Rendering and presentation.
- Input and controller mapping.
- Audio output.
- Save and persistent storage.
- Timing and real-time clock behavior.
- 64DD-specific reads/writes and inter-title data exchange.
- Debugging, logging, and asset inspection.

A native port may use statically recompiled game code, manually reconstructed systems, or a hybrid. Replacing the renderer or rewriting the simulation is a separate scope decision and should not be silently mixed into an initial preservation effort.

**Recommended project policy:** first establish a faithful baseline and characterize behavior. Consider enhancements only after an original-game-compatible build or runtime is functioning.

---

# 4. What is known about 64DD storage and why it matters

The 64DD is a disk peripheral for the Nintendo 64. The 64DD community explainer describes the disks as proprietary media with a nominal 64 MB capacity and a substantial rewritable region. The system also uses an IPL and disk-specific structures. A 64DD dump is not automatically equivalent to a cartridge ROM image.

LuigiBlood's 64DD disk-format documentation distinguishes at least two relevant image forms:

- **`.d64` master-disk image:** produced by the official SDK's `n64mdisk`; a compact representation with system data and disk identification information, followed by user ROM and user RAM areas. Some formatting details are absent or zero-filled in this master representation.
- **`.ndd` disk-dumper image:** a logical dump containing contiguous user blocks from LBA 0 through LBA 4315, including system-area LBAs, but not the physical error-correction representation. It is a logical disk image, not a raw physical-order image.

Implications:

1. Record the exact image format before interpreting offsets.
2. Do not apply `.d64` offset assumptions to `.ndd` images without an explicit conversion or format specification.
3. Keep **file offset**, **LBA**, **physical track/block concepts**, and **RDRAM virtual address** as separate coordinate systems.
4. A file's location on disk does not by itself reveal where or whether it is loaded in memory.
5. Do not assume a sample sector size or LBA mapping from another 64DD title applies unchanged to this game.

## 4.1 MFS is not established for Sim City 64

LuigiBlood's 64DD MFS Manager documentation names the known MFS-using titles as:

- Mario Artist Paint Studio
- Mario Artist Talent Studio
- Mario Artist Communication Kit
- Mario Artist Polygon Studio
- Japan Pro Golf Tour 64
- F-Zero X Expansion Kit
- Randnet Disk

*Sim City 64* is not in that list. This is not proof that the game contains no MFS-like structures or related filesystem code, but it is a strong reason **not to assume MFS is its main executable/data container**.

The MFS Manager may still be useful as a general 64DD reference or for understanding other titles. Do not use it as the primary extraction strategy for this target unless the target disk itself demonstrates MFS structures.

## 4.2 Distinguish ROM area and RAM area

64DD disk formats can distinguish a user ROM area from a user RAM area. Do not assume that all writable game state is stored in an MFS directory. Determine how Sim City 64 uses disk RAM, disk sectors, save data, or other persistent-storage mechanisms by inspecting the disk and observing game behavior.

Questions to answer:

- Does the game write to the disk's user RAM area?
- Is there a proprietary save layout?
- Is any file table or directory format used?
- Does the game import external data from a companion 64DD title?
- What happens when the disk is write-protected, blank, or contains different save contents?

These are investigation questions, not established facts.

---

# 5. Current tools and their proper roles

## 5.1 LeoSplit — first tool to evaluate

Project page: <https://pypi.org/project/leosplit/>

At the time of this research snapshot, PyPI lists version **1.2.0a1**, released **2026-06-01**, as a pre-release / alpha. The package describes itself as a binary-splitting tool for 64DD `.ndd` images, intended to fill a role similar to Splat for 64DD workflows.

Published capabilities include:

- 64DD load-table detection, pairing LBA ranges with RDRAM load/entry addresses.
- Manifest generation in JSON or YAML.
- Extraction of binaries described by a manifest.
- Big-endian MIPS assembly listings using manifest VRAM addresses.
- Entry-point and branch/jump label hints.
- Rough data-boundary hints such as string regions and long zero runs.
- A Splat-like segment skeleton, linker-script scaffold, macro include, and Makefile.
- Rebuilding a disk image by patching split segments back into a base image.
- SHA-1 comparison of a rebuilt image with the original.

The documentation explicitly demonstrates this SimCity 64-flavoured example:

```bash
leosplit-asm NUD-DSCJ-JPN.ndd simcity64.json -o split-simcity --overwrite \
  --name "SimCity 64" --basename simcity64 --compiler IDO
```

Important interpretation:

- The example confirms that the package author considered a SimCity 64 workflow and used the product's disk code/name as an example.
- It does **not** establish that `simcity64.json` is distributed, verified, complete, or generated automatically by the package.
- `IDO` is an example/guess in the command, not independently verified compiler identification for the game.
- A successful rebuild of the unchanged disk is an important extraction-integrity check, but does not prove that the disassembly is semantically correct or that all code has been found.

The normal documented workflow begins with manifest generation:

```bash
leosplit-manifest path/to/SimCity64.ndd -o manifest.json
```

Then extract or generate the assembly workspace from the resulting manifest using the installed version's documented commands. Consult `--help` and the package documentation before assuming optional flags.

LeoSplit's documentation gives this rebuild/compare form:

```bash
leosplit-build split-simcity -o split-simcity/build/rebuilt.ndd \
  --base path/to/SimCity64.ndd --compare path/to/SimCity64.ndd
```

Use this only after confirming the workspace directory structure and options for the installed release. Keep the original disk image read-only.

## 5.2 N64: Recompiled — static-recompilation candidate

Repository: <https://github.com/N64Recomp/N64Recomp>

The project translates N64 MIPS instructions into C functions that can be compiled for a host platform. Its README explains that it expects function/symbol metadata and currently takes an ELF file as the means of supplying that metadata. Its documentation describes support for statically linked and relocatable overlays, along with runtime-mediated function lookups.

Practical implication for this project:

- LeoSplit output (raw segment binaries, assembly, hints, and a linker scaffold) is useful analysis material.
- LeoSplit's output is **not automatically a ready-to-use N64Recomp ELF input**.
- A real pipeline must establish function boundaries, symbols, section layout, entry points, relocations/overlays, and then produce a valid ELF or another supported metadata route if N64Recomp changes.
- The N64Recomp README notes that support for some TLB-related relocation behavior is future work. Review the current upstream README and source before relying on a feature.
- The framework's RSP support and RSP-overlay limitations must be checked against the actual Sim City 64 workload.

Do not choose N64Recomp as the only route before understanding the target's executable layout and hardware dependencies.

## 5.3 64DD image-format and management utilities

Useful reference/tools page: <https://64dd.org/tools.html>

Candidates include:

- **leo64dd-python** by LuigiBlood: a Python 64DD disk-image management library that can convert between disk-image formats.
- **64DD MFS Manager**: general MFS directory/save management, but its published list of known MFS-using titles does not include Sim City 64.
- **64DD Dump Tool**: hardware-side dumping utility for disks and other 64DD-related ROM/EEPROM/register data.
- **leotools**: older 64DD utilities, including disk-dump information and MFS extraction.

These tools are not substitutes for a validated understanding of the target disk format. Preserve originals and record every conversion.

## 5.4 Ghidra and general reverse-engineering tools

Ghidra is a suitable candidate for interactive MIPS analysis once executable segments and load addresses have been established. Before trusting an auto-analysis result:

- Confirm the correct MIPS endianness and processor variant for the extracted code.
- Load each segment at the address supported by the evidence, not an arbitrary base address.
- Distinguish code from jump tables, pointers, compressed data, graphics data, and embedded tables.
- Preserve a mapping from Ghidra address ranges back to source disk offsets/LBAs.
- Keep auto-generated functions and symbols marked as provisional until manually reviewed.

Other tools may include Python for deterministic parsers and reports, a hex editor, a disassembler, an assembler/linker compatible with the original compiler conventions, and an emulator with debugging/logging support.

## 5.5 Emulation as a behavioral reference

A correctly configured N64DD emulator can provide a behavioral oracle for selected experiments. The 64DD.org guide and Batocera's N64DD documentation describe emulator configurations and the required 64DD IPL/disk setup. Examples include Mupen64Plus-Next and Parallel N64 in supported front ends.

Emulator output is not a perfect hardware specification. Record the emulator, core, version, graphics plugin/backend, IPL image, disk image, settings, and save-state context for each test. Prefer repeatable cold boots over opaque save states when tracing initialization.

---

# 6. Technical unknowns to resolve before designing an architecture

The following list is deliberately framed as questions. Do not turn them into assumed design facts.

## 6.1 Disk and boot path

- Which exact 64DD image representation is being analyzed?
- Which system-data copy / LBA mapping is authoritative for this retail disk?
- How does the 64DD IPL hand control to the game?
- Is there a load table that LeoSplit can detect?
- Which disk LBA ranges are loaded into RDRAM, and at what addresses?
- Are there multiple executables, overlays, modules, or dynamically loaded code segments?
- Does the game use custom disk reads/writes or SDK routines?
- What disk regions are read during boot, gameplay, save/load, and shutdown?

## 6.2 CPU and memory model

- What is the game's actual RDRAM map at runtime?
- What parts of the 8 MB expansion-memory configuration are used, and when?
- Which MIPS instructions, CP0 features, exceptions, or timing assumptions matter to the game?
- Does the program use TLB mappings or relocatable overlays?
- How are function pointers, jump tables, callbacks, and indirect calls implemented?
- Does code execute from disk-loaded RAM only, or are there other execution sources?

## 6.3 Graphics and audio

- Which RSP microcode is used, and is it standard or title-specific?
- Does the game use standard graphics microcode, custom microcode, or a combination?
- Which RDP features, display-list patterns, texture formats, and framebuffer arrangements are present?
- What are the display-list submission and synchronization assumptions?
- Which audio engine, sample formats, and AI-interface patterns are used?
- Can rendering/audio initially be delegated to an existing N64 runtime, or does the title require specific hardware emulation?

## 6.4 Game systems and data

- How is the city map represented?
- How are roads, zones, buildings, terrain, water, utilities, and city grids stored?
- What are the simulation update steps and timing model?
- How are citizens represented and scheduled?
- How are citizen conversations and animation states represented?
- How does first-person city exploration interact with the simulation state?
- What is the relationship between the game's citizen-animation importer and *Mario Artist Paint Studio* data?
- Are maps/assets compressed? If so, what algorithms and container formats are used?
- Which data is immutable game content and which is user-created or persistent?

## 6.5 64DD-specific behavior

- Does the game require or merely support any writable disk area?
- Does it use the RTC or another 64DD peripheral feature?
- Is there inter-disk import/export functionality?
- Does it contain MFS, a custom filesystem, fixed-address records, or a simpler sector layout?
- How does it respond to absent, write-protected, or inconsistent disk data?

---

# 7. Recommended investigation plan

Work in phases. Each phase should produce an artifact that can be reviewed independently.

## Phase 0 — Establish the evidence baseline

**Goal:** make the input reproducible and protect the source artifact.

Tasks:

1. Identify the exact dump format and provenance.
2. Copy the input to a read-only evidence directory.
3. Compute SHA-256, SHA-1, CRC32, byte length, and file metadata.
4. Compare the relevant values with the MAME metadata and note any format-related discrepancy.
5. Record whether the dump is clean, used, translated, patched, or converted.
6. Store tool versions and command outputs.

**Deliverable:** `evidence/disk_identity.md` plus `evidence/disk_hashes.json`.

**Acceptance criteria:** another person can identify the exact tested disk image and reproduce its hashes.

## Phase 1 — Understand the disk image before carving it

**Goal:** establish the image's structure and coordinate systems.

Tasks:

1. Read the relevant 64DD format documentation.
2. Determine whether the input is `.ndd`, `.d64`, MAME `.disk`, or another representation.
3. Parse the system area conservatively; retain both possible system-data copies if present.
4. Identify disk ID and key system/LBA boundary metadata.
5. Build a mapping between file offsets and logical block addresses.
6. Do not infer physical track locations unless the format and metadata support that calculation.

**Deliverable:** `analysis/disk_layout.md` and a machine-readable LBA map.

**Acceptance criteria:** every reported range has a source offset, length, and interpretation; uncertain values are explicitly marked.

## Phase 2 — Test LeoSplit against the real Sim City 64 disk

**Goal:** determine whether the tool can identify the game's executable load metadata.

Tasks:

1. Install LeoSplit in an isolated Python environment; pin the exact pre-release version used.
2. Save `leosplit-manifest --help`, `leosplit-extract --help`, and `leosplit-asm --help` output.
3. Generate a manifest from the target disk.
4. Inspect every detected record manually against raw disk bytes and the format documentation.
5. Determine whether load-table detection succeeded, fell back to metadata heuristics, or failed.
6. Check whether a generated record provides LBA start/length, RDRAM load address, and entry point.
7. Do not use MFS extraction as the assumed default; test for MFS evidence separately.
8. If the manifest is valid, extract to a new directory and retain logs/hashes.
9. Attempt a rebuild comparison only after confirming the workspace and command options.

**Deliverable:** `analysis/leosplit_report.md`, original manifest, extracted segment inventory, and logs.

**Acceptance criteria:** each extracted segment is traceable to an exact source range; any round-trip comparison is documented with its exact hash result.

## Phase 3 — Build the initial code/data map

**Goal:** discover where executable code, data, and dynamically loaded components live.

Tasks:

1. Identify boot code and initial entry points from evidence.
2. Disassemble candidate code regions as big-endian MIPS only after checking the target's actual instruction mode/endianness.
3. Identify function boundaries using control flow, prologues/epilogues, call sites, and cross-references; never rely only on a heuristic.
4. Find likely jump tables, pointer tables, relocation-like structures, and function-pointer dispatch.
5. Identify code loaded after boot by tracing disk reads and emulator behavior.
6. Create a disk-offset/LBA/RDRAM-address cross-reference table.
7. Separate executable code from compressed/resource data before running broad disassembly.

**Deliverable:** `analysis/segment_map.csv`, `analysis/function_catalog.csv`, and a Ghidra project with provenance notes.

**Acceptance criteria:** a reviewer can navigate from a candidate function to the exact source bytes and understand why it is believed to be code.

## Phase 4 — Characterize runtime behavior

**Goal:** understand the program's external dependencies before selecting a porting strategy.

Tasks:

1. Establish repeatable cold-boot and save/load test scenarios in an emulator.
2. Record disk reads/writes if the emulator exposes them; otherwise design controlled disk-image-diff experiments.
3. Observe initialization order, memory usage, and game-state transitions.
4. Identify calls or command streams to graphics, audio, and disk subsystems.
5. Identify whether RSP microcode is title-specific and how much behavior is delegated to it.
6. Test key gameplay paths: city load, city simulation, first-person exploration, citizen interactions, asset import, save/load.

**Deliverable:** `analysis/runtime_behavior.md` and repeatable test cases.

**Acceptance criteria:** each behavioral claim is associated with a test scenario, emulator configuration, and observed result.

## Phase 5 — Choose and prototype the implementation route

Do not decide based on tool popularity. Decide based on what the first four phases reveal.

### Route A: matching decompilation

Prototype one small, well-understood function or segment. Establish an original-compatible toolchain, section layout, linker script, and binary-diff harness. Determine whether the original compiler is IDO or something else through evidence, not the LeoSplit example flag.

### Route B: static recompilation

Prototype a minimal segment through N64Recomp only after creating valid function/section metadata and an ELF that accurately describes the target. Identify runtime dependencies and test whether the code can execute in a host runtime. Verify support for any overlays, relocations, TLB usage, and RSP dependencies found in the game.

### Route C: hybrid/native reimplementation

Use static recompilation for suitable game code and manually implement hardware-dependent or poorly supported services. Alternatively, reconstruct selected systems in C while preserving original game data. Define exactly which game behavior remains original and which is replaced.

**Deliverable:** a short architecture decision record (`docs/adr-0001-implementation-route.md`) with evidence, risks, and a prototype result.

## Phase 6 — Build a preservation-grade project

Once a route is selected:

- Version control scripts, manifests, symbol maps, disassembly metadata, and original-independent source code.
- Keep original copyrighted game data out of public repositories unless distribution is explicitly authorized.
- Use patches/deltas or scripts that operate on a user's own legally obtained dump where appropriate.
- Track tool versions and source commits.
- Add automated integrity, extraction, rebuild, and behavioral tests.
- Keep reverse-engineering notes available even if generated source or metadata later changes.

---

# 8. Suggested repository layout

This is a proposed structure, not an assertion about an existing project.

```text
simcity64-re/
├── README.md
├── docs/
│   ├── project_brief.md
│   ├── evidence_ledger.md
│   ├── disk_layout.md
│   ├── memory_map.md
│   ├── runtime_behavior.md
│   └── adr-0001-implementation-route.md
├── evidence/
│   ├── disk_identity.md
│   ├── disk_hashes.json
│   └── tool_versions.txt
├── manifests/
│   ├── leosplit_manifest.json
│   └── segment_map.csv
├── scripts/
│   ├── inspect_disk.py
│   ├── extract_segments.py
│   └── verify_rebuild.py
├── analysis/
│   ├── function_catalog.csv
│   ├── symbol_map.csv
│   ├── asset_inventory.csv
│   └── experiments/
├── asm/
│   └── [generated disassembly; do not hand-edit without documenting]
├── src/
│   └── [reconstructed or host-side source, once justified]
├── tests/
│   ├── test_disk_parser.py
│   ├── test_segment_extraction.py
│   └── test_behavioral_cases/
└── third_party/
    └── README.md
```

Do not put copyrighted disk contents, full ROM images, proprietary assets, or extracted game data in a public repository. Keep local evidence directories separate from shareable project code.

---

# 9. Evidence ledger and data schemas

## 9.1 Segment inventory

Every candidate segment should have at least these fields:

```json
{
  "segment_id": "seg_0001",
  "source_image_sha256": "<sha256>",
  "image_format": "ndd|d64|disk|unknown",
  "file_offset_start": null,
  "file_offset_end_exclusive": null,
  "lba_start": null,
  "lba_length": null,
  "rdram_load_address": null,
  "rdram_end_exclusive": null,
  "entry_point": null,
  "byte_order": "big-endian|unknown",
  "classification": "code|data|mixed|unknown",
  "extraction_tool": "<name/version/commit>",
  "sha256": "<sha256>",
  "confidence": "confirmed|supported|hypothesis|unknown",
  "evidence": [],
  "notes": ""
}
```

Use `null` for unknown values. Do not fill unknown addresses with guesses.

## 9.2 Function catalog

Recommended fields:

- Function ID / provisional name.
- RDRAM start and end addresses.
- Source segment ID and disk location.
- Entry-point evidence.
- Callers and callees.
- Register/stack observations.
- Likely role (only if evidence supports it).
- Ghidra function ID or label.
- Recompilation/decompilation status.
- Confidence and unresolved questions.

## 9.3 Evidence ledger

For every discovery, record:

- Date and investigator/LLM.
- Claim.
- Status.
- Artifact and SHA-256.
- Tool/version/commit.
- Exact command or test procedure.
- Output path and hash.
- Interpretation.
- Alternative explanations.
- Next test.

A summary generated by an LLM is not evidence unless it points to a reproducible artifact or source.

---

# 10. LLM-specific working protocol

Use this workflow for each new task:

1. **Restate the exact question** in technical terms.
2. **List the artifacts available** and their hashes/versions. If the necessary disk image or output is missing, say so instead of inventing results.
3. **Inspect existing project notes first.** Do not redo completed work without a reason.
4. **Search authoritative or primary sources** when the answer depends on evolving tool behavior, SDK details, or current repository state.
5. **Design the smallest experiment** that can distinguish the competing hypotheses.
6. **Execute or provide reproducible commands.** Be explicit about paths, prerequisites, and expected outputs.
7. **Interpret only what the evidence supports.** Flag unexpected, ambiguous, and negative results.
8. **Update the evidence ledger and documentation.** Never overwrite prior conclusions; amend them with dated evidence.
9. **Propose the next experiment** with a concrete pass/fail criterion.

### Anti-hallucination rules

- Do not infer that a game uses MFS because another 64DD title does.
- Do not infer that a disk's executable is one contiguous block.
- Do not assume the first detected MIPS-looking region is the only executable.
- Do not assume every pointer is a RAM pointer or every aligned word is an address.
- Do not assume a compiler from a tool's default or example flag.
- Do not infer function names from nearby strings without cross-reference evidence.
- Do not equate exact disk rebuild with complete executable discovery.
- Do not equate a successful emulator boot with correct simulation behavior.
- Do not claim a native port is practical until disk I/O, graphics, audio, timing, and memory dependencies are scoped.
- Do not treat translation work, cartridge conversion, or save-file editing as source-level decompilation.

### Preferred response style

Use concise engineering notes, tables, pseudocode, and commands. When discussing a hypothesis, state what observation would confirm or reject it. When writing scripts, include tests and avoid destructive defaults. When presenting findings, distinguish direct observations from interpretation.

---

# 11. Initial prioritized task list

The next LLM session should begin with these tasks, in this order:

1. **Repository/status recheck:** search public GitHub, GitLab, ROM-hacking forums, and 64DD community sources for any *Sim City 64* disassembly, decompilation, static recompilation, native port, or reverse-engineering notes newer than this brief. Record project URLs, commits, and actual deliverables; do not report search snippets as proof.
2. **Inspect LeoSplit upstream package/source:** determine exactly what version 1.2.0a1 detects, how it handles the disk's load table, whether it includes any SimCity-specific manifest, and what assumptions the `IDO` example makes.
3. **Obtain and fingerprint a clean target image:** use a legally obtained dump. Check identity against the listed MAME metadata, taking format differences into account.
4. **Run LeoSplit manifest generation:** preserve complete stdout/stderr, manifest, package version, and input hash.
5. **Audit the manifest manually:** verify every detected file/segment against raw bytes and the 64DD format.
6. **Determine the MFS question empirically:** look for evidence of MFS structures in the actual game image; do not rely only on another title's tools.
7. **Produce the first disk-to-RDRAM map:** include exact disk offsets/LBAs, load addresses, entry points, sizes, and confidence.
8. **Select one small code region for Ghidra validation:** confirm endianness, code boundaries, plausible control flow, and references.
9. **Create a reproducible emulator baseline:** document cold boot, city load, save/load, and one first-person exploration scenario.
10. **Only then prototype decompilation or static recompilation.**

The first milestone is complete when a second researcher can take the same verified disk image, run the documented tools, reproduce the manifest and segment extraction, and understand the evidence behind the initial memory map.

---

# 12. Source register

The URLs below were reviewed for this 2026-12-30 snapshot. They are starting points for verification, not substitutes for checking the current content or underlying source code.

| ID | Source | What it supports | Reliability note |
|---|---|---|---|
| S1 | [64DD.org — Database](https://www.64dd.org/database.html) | Sim City 64 retail disk ID `DSCJ0`, release date, dump listing, English patch listing and version | Specialist 64DD community database. |
| S2 | [MAME N64DD software-list metadata (`n64dd.xml`)](https://sources.debian.org/src/mame/0.251%2Bdfsg.1-1/hash/n64dd.xml) | Serial `NUD-DSCJ-JPN`, image size and checksum metadata | MAME preservation metadata, viewed via Debian source mirror; version 0.251 package snapshot. |
| S3 | [64DD.org — Games](https://64dd.org/games.html) | Game description and English patch availability | Specialist community reference. |
| S4 | [64DD.org — 64DD: An Explainer (2026-05-31)](https://64dd.org/feature/2026-05-31-64DDExplainer.html) | General 64DD hardware/history and Sim City 64 gameplay/developer context; notes unfinished English translation | Community explainer, not Nintendo technical documentation. |
| S5 | [LeoSplit on PyPI](https://pypi.org/project/leosplit/) | Feature list, Sim City 64 example command, version, release date, alpha status, output/workspace behavior | Package's published documentation; inspect source and verify locally. |
| S6 | [LuigiBlood — 64DD MFS Manager](https://github.com/LuigiBlood/mfs_manager) | MFS tooling and the list of known MFS-using titles | Tool author documentation; absence from list is not proof of impossibility. |
| S7 | [LuigiBlood 64DD Wiki — Disk Image Formats](https://github.com/LuigiBlood/64dd/wiki/Disk-Image-Formats) | `.d64` and `.ndd` format distinctions, LBA-related notes | Technical community documentation; verify parser behavior against artifacts. |
| S8 | [64DD.org — Tools](https://64dd.org/tools.html) | 64DD tooling ecosystem, including leo64dd-python, MFS Manager, dump tools | Community tools index. |
| S9 | [N64Recomp — GitHub](https://github.com/N64Recomp/N64Recomp) | Static recompilation model, ELF metadata requirement, overlay/runtime design and current limitations | Upstream project README/source; check current commit before implementation. |
| S10 | [Batocera — Nintendo 64DD documentation](https://wiki.batocera.org/systems:n64dd) | Example 64DD emulator/core setup and IPL/disk requirements | Emulator distribution documentation; verify against the emulator/core used. |

## Source-use caveat

The specialist community sources are valuable because 64DD development information is scarce, but they are not all primary Nintendo documentation. Any claim affecting binary layout, disk semantics, CPU behavior, or the matching compiler should ideally be confirmed from the actual disk, SDK documentation, original hardware/emulator traces, or implementation source code.

---

# 13. Project scope statement

The project begins as a **preservation-oriented reverse-engineering effort** for the Japanese retail *Sim City 64* 64DD disk. The initial aim is not to redesign the game. It is to understand the disk, identify and map the executable code and data, document runtime dependencies, and establish a reproducible basis for either matching decompilation or static recompilation.

A native PC build is a possible long-term outcome, not an assumed immediate result. Higher resolution, higher frame rates, modern controls, improved simulation, asset replacement, and other enhancements should be treated as later, separately scoped work after the original program's behavior and dependencies are understood.

**The first engineering question is not “How do we port Sim City 64?” It is “What exactly is on this disk, how does the N64DD load it, and can we reproduce that mapping from evidence?”**
