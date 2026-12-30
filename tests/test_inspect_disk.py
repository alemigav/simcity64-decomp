#!/usr/bin/env python3
"""Tests for scripts/inspect_disk.py (stdlib unittest; pytest also collects it)."""

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import inspect_disk  # noqa: E402


class InspectDiskTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def make_file(self, name, content):
        path = self.tmp / name
        path.write_bytes(content)
        return path

    def make_sparse(self, name, size):
        path = self.tmp / name
        with path.open("wb") as handle:
            handle.truncate(size)
        return path


class FingerprintTests(InspectDiskTestCase):
    def test_hashes_match_stdlib_on_known_bytes(self):
        content = b"simcity64-test-vector\n" * 1000
        path = self.make_file("known.bin", content)
        fp = inspect_disk.fingerprint_file(path)
        self.assertEqual(fp["size_bytes"], len(content))
        self.assertEqual(fp["sha256"], hashlib.sha256(content).hexdigest())
        self.assertEqual(fp["sha1"], hashlib.sha1(content).hexdigest())
        self.assertEqual(fp["crc32"], f"{zlib.crc32(content) & 0xFFFFFFFF:08x}")

    def test_leading_bytes_hex_capped_at_16(self):
        path = self.make_file("lead.bin", bytes(range(64)))
        fp = inspect_disk.fingerprint_file(path)
        self.assertEqual(fp["leading_bytes_hex"], bytes(range(16)).hex())

    def test_short_file_leading_bytes_not_padded(self):
        path = self.make_file("short.bin", b"\x01\x02\x03")
        fp = inspect_disk.fingerprint_file(path)
        self.assertEqual(fp["leading_bytes_hex"], "010203")

    def test_report_is_deterministic(self):
        path = self.make_file("stable.bin", b"\xAA" * 4096)
        first = inspect_disk.build_report(path)
        second = inspect_disk.build_report(path)
        self.assertEqual(first, second)

    def test_input_is_not_modified(self):
        content = bytes(range(256)) * 8
        path = self.make_file("untouched.bin", content)
        inspect_disk.build_report(path)
        self.assertEqual(path.read_bytes(), content)


class InputValidationTests(InspectDiskTestCase):
    def test_missing_file_is_rejected(self):
        with self.assertRaises(ValueError):
            inspect_disk.fingerprint_file(self.tmp / "absent.ndd")

    def test_directory_is_rejected(self):
        with self.assertRaises(ValueError):
            inspect_disk.fingerprint_file(self.tmp)

    def test_empty_file_is_rejected(self):
        path = self.make_file("empty.bin", b"")
        with self.assertRaises(ValueError):
            inspect_disk.fingerprint_file(path)

    def test_cli_returns_1_for_missing_input(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = inspect_disk.main([str(self.tmp / "absent.ndd"), "--quiet"])
        self.assertEqual(code, 1)
        self.assertIn("not found", err.getvalue())


class FormatHintTests(unittest.TestCase):
    def test_leosplit_size_hint_is_hypothesis(self):
        hint = inspect_disk.size_based_format_hint(64_458_560)
        self.assertEqual(hint["label"], "leosplit-full-ndd-size")
        self.assertEqual(hint["status"], "HYPOTHESIS")

    def test_mame_size_hint_is_hypothesis(self):
        hint = inspect_disk.size_based_format_hint(70_627_520)
        self.assertEqual(hint["label"], "mame-n64dd-bin-size")
        self.assertEqual(hint["status"], "HYPOTHESIS")

    def test_unknown_size_is_unknown(self):
        hint = inspect_disk.size_based_format_hint(12345)
        self.assertEqual(hint["label"], "unrecognised-size")
        self.assertEqual(hint["status"], "UNKNOWN")


class MameComparisonTests(InspectDiskTestCase):
    def test_full_match_verdict(self):
        ref = inspect_disk.MAME_REFERENCE
        fp = {"size_bytes": ref["size_bytes"], "crc32": ref["crc32"], "sha1": ref["sha1"]}
        result = inspect_disk.compare_with_mame(fp)
        self.assertEqual(result["verdict"], "matches-mame-reference")
        self.assertTrue(all(check["match"] for check in result["checks"]))

    def test_no_match_verdict(self):
        fp = {"size_bytes": 1, "crc32": "00000000", "sha1": "0" * 40}
        result = inspect_disk.compare_with_mame(fp)
        self.assertEqual(result["verdict"], "no-match")
        self.assertTrue(any("not by itself evidence" in note for note in result["notes"]))

    def test_mame_sized_zero_image_is_partial_match_only(self):
        path = self.make_sparse("zeros_mame_size.bin", 70_627_520)
        report = inspect_disk.build_report(path)
        self.assertEqual(report["size_bytes"], 70_627_520)
        self.assertEqual(report["format_hint"]["label"], "mame-n64dd-bin-size")
        self.assertEqual(report["mame_reference"]["verdict"], "partial-match")
        checks = {c["field"]: c["match"] for c in report["mame_reference"]["checks"]}
        self.assertEqual(checks, {"size_bytes": True, "crc32": False, "sha1": False})
        self.assertEqual(len(report["hashes"]["sha256"]), 64)

    def test_leosplit_sized_zero_image_does_not_match_mame(self):
        path = self.make_sparse("zeros_leosplit_size.bin", 64_458_560)
        report = inspect_disk.build_report(path)
        self.assertEqual(report["format_hint"]["label"], "leosplit-full-ndd-size")
        self.assertEqual(report["mame_reference"]["verdict"], "no-match")


class CliOutputTests(InspectDiskTestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = inspect_disk.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_json_stdout_is_valid_and_quiet_suppresses_summary(self):
        path = self.make_file("img.bin", b"abc123")
        code, out, _ = self.run_cli([str(path), "--json", "-", "--quiet"])
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["schema"], "simcity64.disk_identity.v1")
        self.assertEqual(report["input"]["filename"], "img.bin")
        self.assertTrue(report["input"]["read_only"])

    def test_json_file_refuses_overwrite_without_force(self):
        path = self.make_file("img.bin", b"abc123")
        out_path = self.tmp / "report.json"
        code, _, err = self.run_cli([str(path), "--json", str(out_path), "--quiet"])
        self.assertEqual(code, 0)
        original = out_path.read_text()

        changed = self.make_file("img.bin", b"different bytes")
        code, _, err = self.run_cli([str(changed), "--json", str(out_path), "--quiet"])
        self.assertEqual(code, 1)
        self.assertIn("refusing to overwrite", err)
        self.assertEqual(out_path.read_text(), original)

        code, _, _ = self.run_cli([str(changed), "--json", str(out_path), "--quiet", "--force"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out_path.read_text())["size_bytes"], len(b"different bytes"))

    def test_json_refuses_to_overwrite_input_image(self):
        path = self.make_file("img.bin", b"abc123")
        code, _, err = self.run_cli([str(path), "--json", str(path), "--force", "--quiet"])
        self.assertEqual(code, 1)
        self.assertIn("over the input image", err)
        self.assertEqual(path.read_bytes(), b"abc123")

    def test_require_mame_match_returns_3_on_mismatch(self):
        path = self.make_file("img.bin", b"abc123")
        code, _, _ = self.run_cli([str(path), "--require-mame-match", "--quiet"])
        self.assertEqual(code, 3)

    def test_summary_lists_all_measured_fields(self):
        path = self.make_file("img.bin", b"abc123")
        code, out, _ = self.run_cli([str(path)])
        self.assertEqual(code, 0)
        for label in ("length:", "sha256:", "sha1:", "crc32:", "format:", "mame:"):
            self.assertIn(label, out)


if __name__ == "__main__":
    unittest.main()
