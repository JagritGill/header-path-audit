"""Bounded POSIX file/stdin reader and diagnostic renderer."""

import argparse
import json
import os
import stat
import sys

from .model import MAX_BYTES, ManifestError, Report, audit


def _input(path: str) -> bytes:
    if path == "-":
        return sys.stdin.buffer.read(MAX_BYTES + 1)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ManifestError("manifest must be a regular file")
        return stream.read(MAX_BYTES + 1)


def _text(report: Report) -> str:
    def numbers(values: list[int]) -> str:
        return ", ".join(map(str, values))

    verdict = "unambiguous" if report["unambiguous"] else "heading issues"
    lines = [f"{verdict}: {len(report['columns'])} column(s)"]
    for gap in report["uncovered"]:
        lines.append(f"  uncovered: column {gap['column']}, bands {numbers(gap['missing_bands'])}")
    for path in report["duplicate_paths"]:
        lines.append(f"  duplicate path: columns {numbers(path['columns'])}: {json.dumps(path['path'])}")
    for alias in report["delimiter_aliases"]:
        lines.append(f"  delimiter alias: {json.dumps(alias['flat_name'])}")
        for path in alias["paths"]:
            lines.append(f"    columns {numbers(path['columns'])}: {json.dumps(path['path'])}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a proposed flattening of multi-band headers.")
    parser.add_argument("manifest", help="UTF-8 JSON regular file, or - for stdin")
    parser.add_argument("--json", action="store_true", help="emit report schema v1")
    args = parser.parse_args()
    try:
        report = audit(_input(args.manifest))
    except OSError:
        print("header-path-audit: could not read a regular manifest file", file=sys.stderr)
        return 2
    except ManifestError as exc:
        print(f"header-path-audit: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else _text(report))
    return 0 if report["unambiguous"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
