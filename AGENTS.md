# Agent handoff: header-path-audit

Keep this tool focused on inspecting a declared multi-row heading layout
before choosing a flat export schema.

- [Model](header_path_audit/model.py): validate finite layout, expand spans
  and report missing bands, true path duplicates, delimiter aliases.
- [CLI](header_path_audit/__main__.py): one regular file or stdin, stable
  text/JSON and exit codes 0/1/2.
- [Architecture](docs/architecture.md), [fixtures](examples/merged-collisions.json),
  [model tests](tests/test_model.py), [CLI tests](tests/test_cli.py).
- [Release gate](scripts/check_release.py) owns the public allowlist.

Verified from the root on Mac Python 3.13.5/3.15.0, no install:
~~~sh
python3 --version
python3 -B -m header_path_audit examples/merged-collisions.json
python3 -B -m header_path_audit examples/clean.json
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
git diff --check HEAD
~~~
The conflict demo intentionally exits 1; clean exits 0. No full lint or
static typechecker is configured.

Do not implicitly fill gaps, silently resolve overlap or equate equal
joined strings with equal paths. Preserve stable source coordinates and
exact string equality. Only complete paths have flat names. Keep tests
synthetic and add an oracle case or CLI fixture with each contract change.
Keep file writes, network access, workbook loading, and automatic repair
out of the application. Update [README](README.md) and check the release
allowlist when shipping changes.
