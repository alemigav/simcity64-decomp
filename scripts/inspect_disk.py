#!/usr/bin/env python3
"""Read-only fingerprint of a 64DD disk image (Phase 0 evidence baseline).

Opens the input in binary read mode only, records its byte length, SHA-256, SHA-1 and
CRC32, a size-based format hint, and a comparison against the MAME software-list entry
for Sim City 64 (NUD-DSCJ-JPN). It never writes to, moves, or modifies the input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, Optional

TOOL_NAME = "scripts/inspect_disk.py"
SCHEMA = "simcity64.disk_identity.v1"
CHUNK_SIZE = 1024 * 1024
LEADING_BYTES = 16

# MAME n64dd.xml, software "simcity". Verified upstream 2026-12-30 at mamedev/mame
# master commit 97f2dd1179d9 (file SHA-256 0bbe1c9cff050d52e39358c2f162aaea8b85d20dbe16626795a260a378abadfb).
MAME_REFERENCE: Dict[str, Any] = {
    "software": "simcity",
    "title": "Sim City 64",
    "serial": "NUD-DSCJ-JPN",
    "release": "20000223",
    "rom_name": "sim city 64 [nud-dscj-jpn].bin",
    "size_bytes": 70_627_520,
    "crc32": "0b253f8f",
    "sha1": "ebac4aaa4737f1fa58453fbb7bfb05b8012c5d3d",
    "source": "mamedev/mame hash/n64dd.xml @ 97f2dd1179d9",
}

# Sum of leosplit 1.2.0a1 extractor.NDD_LBA_ZONES: 4,292 variable-size blocks (LBA 0-4291).
LEOSPLIT_NDD_IMAGE_SIZE = 64_458_560


def size_based_format_hint(size_bytes: int) -> Dict[str, str]:
    """Classify an image by byte length alone. Always a heuristic, never proof."""
    if size_bytes == LEOSPLIT_NDD_IMAGE_SIZE:
        return {
            "label": "leosplit-full-ndd-size",
            "basis": "byte length only",
            "status": "HYPOTHESIS",
            "notes": (
                "Length equals the sum of LeoSplit 1.2.0a1's variable NDD_LBA_ZONES map "
                "(64,458,560 bytes, 4,292 blocks). LeoSplit only applies that map when the "
                "image length is exactly this value. Confirm by inspecting raw bytes."
            ),
        }
    if size_bytes == MAME_REFERENCE["size_bytes"]:
        return {
            "label": "mame-n64dd-bin-size",
            "basis": "byte length only",
            "status": "HYPOTHESIS",
            "notes": (
                "Length equals MAME's n64dd dataarea size. That size is shared by several "
                "64DD titles, so it does not identify this title. LeoSplit would fall back "
                "to fixed 2,048-byte sectors for this length instead of its zone map."
            ),
        }
    return {
        "label": "unrecognised-size",
        "basis": "byte length only",
        "status": "UNKNOWN",
        "notes": "Length matches neither the LeoSplit full-.ndd size nor the MAME n64dd size.",
    }


def fingerprint_file(image_path: Path) -> Dict[str, Any]:
    """Hash and measure a regular file without modifying it."""
    try:
        st = image_path.stat()
    except FileNotFoundError:
        raise ValueError(f"input image not found: {image_path}") from None
    except OSError as exc:
        raise ValueError(f"cannot stat input image: {exc}") from None

    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"input is not a regular file: {image_path}")
    if st.st_size == 0:
        raise ValueError(f"input is empty (0 bytes): {image_path}")

    sha256 = hashlib.sha256()
    sha1 = hashlib.sha1()
    crc32 = 0
    leading = b""
    total = 0

    with image_path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            if len(leading) < LEADING_BYTES:
                leading += chunk[: LEADING_BYTES - len(leading)]
            sha256.update(chunk)
            sha1.update(chunk)
            crc32 = zlib.crc32(chunk, crc32)
            total += len(chunk)

    if total != st.st_size:
        raise ValueError(
            f"size changed while reading ({st.st_size} -> {total} bytes); image is not stable"
        )

    return {
        "size_bytes": total,
        "leading_bytes_hex": leading.hex(),
        "sha256": sha256.hexdigest(),
        "sha1": sha1.hexdigest(),
        "crc32": f"{crc32 & 0xFFFFFFFF:08x}",
    }


def compare_with_mame(fingerprint: Dict[str, Any]) -> Dict[str, Any]:
    """Compare measured values with the MAME reference metadata."""
    checks = []
    for field, measured in (
        ("size_bytes", fingerprint["size_bytes"]),
        ("crc32", fingerprint["crc32"]),
        ("sha1", fingerprint["sha1"]),
    ):
        expected = MAME_REFERENCE[field]
        checks.append(
            {"field": field, "expected": expected, "measured": measured, "match": measured == expected}
        )

    matches = [check["match"] for check in checks]
    if all(matches):
        verdict = "matches-mame-reference"
    elif any(matches):
        verdict = "partial-match"
    else:
        verdict = "no-match"

    notes = []
    if verdict == "partial-match" and checks[0]["match"] and not any(matches[1:]):
        notes.append(
            "Only the byte length matches the MAME entry; that length is common to several "
            "64DD titles and is not a title identifier."
        )
    if verdict != "matches-mame-reference":
        notes.append(
            "A mismatch is not by itself evidence of a bad dump: the image may be a different "
            "representation (.ndd, .d64, converted, patched or translated). Record the format."
        )

    return {
        "reference": dict(MAME_REFERENCE),
        "checks": checks,
        "verdict": verdict,
        "notes": notes,
    }


def build_report(image_path: Path) -> Dict[str, Any]:
    fingerprint = fingerprint_file(image_path)
    return {
        "schema": SCHEMA,
        "tool": TOOL_NAME,
        "input": {
            "path": str(image_path.resolve()),
            "filename": image_path.name,
            "read_only": True,
        },
        "size_bytes": fingerprint["size_bytes"],
        "hashes": {
            "sha256": fingerprint["sha256"],
            "sha1": fingerprint["sha1"],
            "crc32": fingerprint["crc32"],
        },
        "leading_bytes_hex": fingerprint["leading_bytes_hex"],
        "format_hint": size_based_format_hint(fingerprint["size_bytes"]),
        "mame_reference": compare_with_mame(fingerprint),
    }


def print_summary(report: Dict[str, Any]) -> None:
    hashes = report["hashes"]
    print(f"input:   {report['input']['path']}")
    print(f"length:  {report['size_bytes']} bytes")
    print(f"sha256:  {hashes['sha256']}")
    print(f"sha1:    {hashes['sha1']}")
    print(f"crc32:   {hashes['crc32']}")
    print(f"leading: {report['leading_bytes_hex']}")
    hint = report["format_hint"]
    print(f"format:  {hint['label']} ({hint['status']}) - {hint['notes']}")
    print(f"mame:    {report['mame_reference']['verdict']}")
    for check in report["mame_reference"]["checks"]:
        mark = "ok" if check["match"] else "MISMATCH"
        print(f"  {check['field']}: {mark}")
    for note in report["mame_reference"]["notes"]:
        print(f"  note: {note}")


def parse_arguments(argv: Optional[list] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only fingerprint of a 64DD disk image (Phase 0 evidence baseline)."
    )
    parser.add_argument("image", help="Path to the disk image to inspect (never modified)")
    parser.add_argument(
        "--json",
        dest="json_out",
        metavar="PATH",
        help="Write the JSON report to PATH ('-' for stdout). Refuses to overwrite an existing file unless --force.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow --json to overwrite an existing output file (never the input image)",
    )
    parser.add_argument(
        "--require-mame-match",
        action="store_true",
        help="Exit with status 3 unless size, CRC32 and SHA-1 all match the MAME reference",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress the human-readable summary")
    return parser.parse_args(argv)


def write_json_output(report: Dict[str, Any], json_out: str, image_path: Path, force: bool) -> Optional[str]:
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if json_out == "-":
        sys.stdout.write(text)
        return None

    out_path = Path(json_out)
    if out_path.exists():
        try:
            if out_path.samefile(image_path):
                raise ValueError("refusing to write the report over the input image")
        except OSError:
            pass
        if not force:
            raise ValueError(f"refusing to overwrite existing report: {out_path} (use --force)")
    with out_path.open("w", encoding="utf-8") as handle:
        handle.write(text)
    return str(out_path)


def main(argv: Optional[list] = None) -> int:
    args = parse_arguments(argv)
    image_path = Path(args.image)
    try:
        report = build_report(image_path)
        if args.json_out:
            written = write_json_output(report, args.json_out, image_path, args.force)
            if written and not args.quiet:
                print(f"Wrote JSON report to {written}", file=sys.stderr)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not args.quiet:
        print_summary(report)

    if args.require_mame_match and report["mame_reference"]["verdict"] != "matches-mame-reference":
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
