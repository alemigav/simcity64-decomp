# Public-source recheck — existing SimCity 64 reverse-engineering work

**Task:** brief §11 task 1.
**Date:** 2026-12-30 (UTC).
**Method:** GitHub repository search (`gh api search/repositories`), GitHub code search
(`gh search code`), PyPI JSON API, and direct reads of upstream files. Read-only; nothing
was cloned or downloaded except public text metadata.

**Bottom line:** no dedicated SimCity 64 disassembly, decompilation, static-recompilation
or native-port project was found in the sources searched. One related artifact was
found and classified: a **translation patch** for the Japanese disk, which is not a
decompilation. This matches the brief's snapshot and does not change the project plan.

## Queries and results

### GitHub repository search

| Query | Total hits | Relevant hits |
|---|---|---|
| `simcity 64` | 4 | none — `mfidder2026/C64City` (Commodore 64), `SankalpKrish/Mini-City-64` (8×8 toy city builder), `kolim4801/sc3k-open-port` (SimCity 3000), `mixy1/cityssembly` (x86-64 toy) |
| `simcity64` | 0 | — |
| `sim city 64 decomp` | 0 | — |
| `DSCJ 64DD` | 0 | — |
| `simcity 64 recomp` | 0 | — |
| `leosplit` | 0 | — (LeoSplit has no GitHub-hosted repository under this name; see below) |
| `64dd decomp` | 0 | — |
| `DSCJ0` | 0 | — |
| `simcity 64 n64` | 0 | — |
| `64dd recomp` | 0 | — |

### GitHub code search

| Query | Result |
|---|---|
| `simcity64.json` | no hits |
| `DSCJ0` | only unrelated substring matches (base64 in Hackintool plists, a URL slug) |
| `NUD-DSCJ-JPN` | **relevant** — see "Prior art found" below; plus MAME metadata mirrors |
| `simcity64 decomp` | no hits |

### PyPI

`https://pypi.org/pypi/leosplit/json` reports no `project_urls` and no `home_page`, so
the package does not advertise a public source repository. All LeoSplit knowledge below
comes from the published sdist itself (see [leosplit_report.md](leosplit_report.md)).

## Prior art found — `PeterLemon/N64`, `Translate/SimCity-64`

* Repository: <https://github.com/PeterLemon/N64> ("N64 Bare Metal Mips Assembly
  Programming", default branch `master`, last push `2026-02-01T11:04:35Z` at the time of
  this check).
* Path inspected: `Translate/SimCity-64` (files: `README.md`,
  `NUD-DSCJ-JPN-DISK.asm` 47,815 bytes, `NUD-DSCJ-JPN-CART.asm` 47,825 bytes,
  `NUD-DSCJ-JPN.ndd.xdelta3` 8,914 bytes, `NUD-DSCJ-JPN.n64.xdelta3` 8,994 bytes,
  `FontSwapCHR.bin`, `FontSwapGFX.bin`, `Text/`, and bass build scripts).
* What its README states: "N64 DD Japanese To English Translation … Translation by krom
  (Peter Lemon)". It requires the original Japanese `.ndd` (big-endian) in the patch
  directory (or Zoinkity's converted `.n64` cart ROM for the cart variant), compiles with
  the `bass` assembler, and also ships xdelta3 patches.

**Classification**

| Claim | Status | Evidence |
|---|---|---|
| `PeterLemon/N64` contains SimCity 64 translation patch sources for the `.ndd` disk and a cart `.n64` conversion | CONFIRMED | Directory listing and raw `README.md` / `.asm` fetched 2026-12-30 |
| It is translation/text-replacement work, not a disassembly, decompilation, or native port | CONFIRMED for the parts read | `NUD-DSCJ-JPN-DISK.asm` consists of `origin`/`db` text writes and `insert` of the original image plus two font-swap binaries; no functions, symbols, or recovered C |
| It establishes game code layout, function boundaries, or load addresses | DISPROVEN as a source for that | The `origin` values are patch insertion offsets for text replacement; they are not evidence of code structure |
| It is the same translation the brief attributes to ozidual and krom | HYPOTHESIS | Brief §2 credits "ozidual and krom"; this repo credits only krom. Whether it is the same release, a fork, or a separate effort is not established here |

**Use for this project:** prior art only. It shows the disk is patchable by absolute file
offset, which is consistent with a flat logical image, but no offset from that patch is
adopted as evidence. If later phases want to correlate translated text offsets with the
disk, that must be verified against the researcher's own image and recorded as its own
ledger entry.

## Reference metadata re-verified upstream

* MAME `hash/n64dd.xml` on `mamedev/mame` `master` (commit `97f2dd1179d9`, fetched
  2026-12-30, SHA-256 of the file `0bbe1c9cff050d52e39358c2f162aaea8b85d20dbe16626795a260a378abadfb`)
  contains the software entry `simcity` ("Sim City 64", 2000, Nintendo, serial
  `NUD-DSCJ-JPN`, release `20000223`, alt title `シムシティー64`) with rom
  `sim city 64 [nud-dscj-jpn].bin`, size `70627520`, crc `0b253f8f`, sha1
  `ebac4aaa4737f1fa58453fbb7bfb05b8012c5d3d`. **CONFIRMED** — matches brief §2.
* Observation (CONFIRMED from the same file): several unrelated 64DD entries in
  `n64dd.xml` (e.g. the Randnet browser and a Super Mario 64 disk entry) also carry
  `size="70627520"`. The size is therefore a property of MAME's 64DD image
  representation, not of SimCity 64. It must not be used as a per-title identifier.
* The English translation v0.6.38 by ozidual and krom on 64DD.org (brief S1/S4) was not
  independently re-verified in this pass; treat it as SUPPORTED from the brief.

## Limits of this recheck

* Only GitHub (repository + code search), PyPI, and the two upstream files above were
  searched. **GitLab, sourcehut, romhacking.net forums, 64DD.org forums, Discord, and
  archive.org were not searched.** Absence of results is not proof that no private or
  unindexed work exists — consistent with brief §1.
* GitHub search only indexes public repositories and its own default branches; a
  disassembly hosted elsewhere or in a non-default branch would not appear.
* Search results were date-stamped 2026-12-30; re-run the queries before publishing any
  "no prior work exists" claim.

## Next test

Repeat the code searches for `simcity 64 decomp`, `シムシティー64 逆アセンブリ` and
`DSCJ` on GitLab and romhacking.net; pass criterion: a hit is relevant only if it
contains function/symbol-level output rather than translation text.
