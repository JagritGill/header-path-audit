"""Affirm a precise public text tree before shipping this tool."""

from pathlib import Path
import re
import stat
import sys
from urllib.parse import unquote, urlsplit

PUBLIC = frozenset({
    ".github/workflows/verify.yml", ".gitignore", "AGENTS.md", "LICENSE", "NOTICE.md", "README.md",
    "docs/architecture.md", "docs/related-work.md", "examples/clean.json",
    "examples/merged-collisions.json", "header_path_audit/__init__.py",
    "header_path_audit/__main__.py", "header_path_audit/model.py", "scripts/check_release.py",
    "tests/test_cli.py", "tests/test_model.py", "tests/test_release.py",
})
BAD = re.compile("|".join((
    r"-----BEGIN [A-Z ]+" + "PRIVATE KEY-----",
    r"\bgh" + r"[pousr]_[A-Za-z0-9]{30,}", r"\bgithub" + r"_pat_[A-Za-z0-9_]{35,}",
    r"\b(?:AK" + r"IA|AS" + r"IA)[A-Z0-9]{16}\b",
    r"https?://[^\s/@]+:[^\s/@]+@", r"(?:/" + r"Users/|/" + r"home/)[A-Za-z0-9_.-]+/",
)))
LINKS = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")


def verify(root: Path) -> tuple[int, int, int]:
    root = root.resolve()
    seen = set()
    links = evaluated = 0
    for member in sorted(root.rglob("*")):
        rel = member.relative_to(root)
        if rel.parts[0] == ".git":
            continue
        mode = member.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        label = rel.as_posix()
        if not stat.S_ISREG(mode) or mode & 0o111:
            raise ValueError(f"unexpected file type or mode: {label}")
        if label not in PUBLIC:
            raise ValueError(f"unexpected path: {label}")
        seen.add(label)
        with member.open("rb") as f:
            raw = f.read(65_537)
        if len(raw) > 65_536 or any(b not in (9, 10) and (b < 32 or b == 127) for b in raw):
            raise ValueError(f"oversized or non-text file: {label}")
        body = raw.decode("utf-8")
        if not body.endswith("\n") or any(line.endswith((" ", "\t")) for line in body.split("\n")):
            raise ValueError(f"unexpected whitespace: {label}")
        if BAD.search(body):
            raise ValueError(f"possible secret or local path: {label}")
        if rel.suffix == ".py":
            compile(body, label, "exec")
            evaluated += 1
        if rel.suffix == ".md":
            for line in LINKS.findall(body):
                link = urlsplit(line)
                if link.scheme or link.netloc or not link.path:
                    continue
                target = (member.parent / unquote(link.path)).resolve()
                if not target.is_relative_to(root) or not target.is_file():
                    raise ValueError(f"broken local link in {label}")
                links += 1
    if seen != PUBLIC:
        raise ValueError(f"missing paths: {sorted(PUBLIC - seen)}")
    return len(seen), links, evaluated


if __name__ == "__main__":
    try:
        count, links, syntax = verify(Path(__file__).resolve().parents[1])
    except (ValueError, OSError, SyntaxError) as error:
        print(f"Release check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    print(f"Release check passed: {count} public files, {links} local links, {syntax} Python syntax checks.")
