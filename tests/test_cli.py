import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args, raw=None):
    return subprocess.run(
        [sys.executable, "-B", "-m", "header_path_audit", *map(str, args)],
        input=raw, cwd=ROOT, capture_output=True, timeout=10, check=False,
    )


class CliTest(unittest.TestCase):
    def test_demo_stdout_matches_readme(self):
        result = cli("examples/merged-collisions.json")
        example = (ROOT / "README.md").read_text().split("~~~text\n")[1].split("~~~")[0]
        self.assertEqual((result.returncode, result.stdout.decode(), result.stderr),
                         (1, example, b""))

    def test_file_stdin_and_versioned_coordinates(self):
        path = ROOT / "examples/merged-collisions.json"
        aa = cli("--json", path)
        bb = cli("-", "--json", raw=path.read_bytes())
        self.assertEqual((aa.returncode, bb.returncode, aa.stdout), (1, 1, bb.stdout))
        result = json.loads(aa.stdout)
        self.assertEqual(result["schema_version"], 1)
        self.assertFalse(result["unambiguous"])
        self.assertEqual(result["columns"][4], {"column": 5, "path": ["Fee", None], "flat_name": None})
        self.assertEqual(result["delimiter_aliases"][0]["flat_name"], "Net / paid / value")

    def test_clean_model_exit_zero(self):
        result = cli("examples/clean.json")
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, b"unambiguous: 3 column(s)\n", b""))

    def test_invalid_inputs_no_manifest_echo(self):
        for raw in (b'{"opaque-value":42}', b" " * 262_145):
            result = cli("--json", "-", raw=raw)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertNotIn(b"opaque-value", result.stderr)
        with TemporaryDirectory() as folder:
            base = Path(folder)
            fifo, link = base / "fifo", base / "link"
            os.mkfifo(fifo)
            link.symlink_to(ROOT / "examples/clean.json")
            for path in (base, fifo, link, base / "absent"):
                result = cli(path)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertNotIn(folder.encode(), result.stderr)
