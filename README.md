# header-path-audit

**Catch column names that will collide before exporting a sheet with
multi-row or merged headings.**

One column reads “Net / paid” then “value”. Another reads “Net” then
“paid / value”. Both become **Net / paid / value** when joined with “ / ”,
even though they are distinct columns. This tool points to both original
columns and the label boundaries. It also distinguishes actual duplicate
paths and columns with missing headings.

## Try it

From the project root with Python 3.13+ on macOS or Linux. No installation.

~~~sh
python3 -B -m header_path_audit examples/merged-collisions.json
~~~

~~~text
heading issues: 6 column(s)
  uncovered: column 5, bands 2
  duplicate path: columns 3, 4: ["Gross", "tax"]
  delimiter alias: "Net / paid / value"
    columns 1: ["Net / paid", "value"]
    columns 2: ["Net", "paid / value"]
~~~

~~~sh
python3 -B -m header_path_audit --json - < examples/merged-collisions.json
python3 -B -m header_path_audit examples/clean.json
~~~

Use [merged-collisions.json](examples/merged-collisions.json) for the three
diagnostics, [clean.json](examples/clean.json) for an unambiguous example.
Exit **0** means every path in the supplied layout is complete and the
proposed names are distinct. Exit **1** means missing labels, duplicate
paths or delimiter collisions; exit **2** means invalid input or usage.

## Describe a heading layout

~~~json
{
  "width": 2,
  "delimiter": " / ",
  "bands": [
    [{"start": 1, "width": 2, "label": "Net"}],
    [{"start": 1, "width": 1, "label": "count"}, {"start": 2, "width": 1, "label": "value"}]
  ]
}
~~~

Each band is one heading row, top to bottom. A span covers its declared
columns; column positions and diagnostic band numbers start at 1. Empty
bands and uncovered cells are allowed and reported. Out-of-grid and
overlapping spans are rejected; there is no automatic fill rule. String
equality and the separator are exact, with no trimming or case folding.

JSON reports include the ordered path of every column (null for an
uncovered cell), its exact proposed flat name when complete, and grouped
diagnostics. A complete collision-free result only concerns this layout;
it does **not** make delimiter splitting generally reversible. Prefer the
path arrays when preserving boundaries, and resolve genuine duplicate paths
with distinct labels or a separate column ID.

The input is one UTF-8 JSON file or stdin: up to 256 KiB, 128 columns,
eight bands, 120 characters per nonblank label and 16 per separator.
The tool does not open spreadsheets, read their data cells, change files,
rename headings or reproduce any spreadsheet reader's merge semantics.
Do not share logs containing real header text unless allowed.

## Verify

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
git diff --check HEAD
~~~

[Architecture](docs/architecture.md) · [Related work](docs/related-work.md) ·
[Agent handoff](AGENTS.md) · [Provenance](NOTICE.md) · [MIT](LICENSE)
