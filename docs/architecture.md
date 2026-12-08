# Architecture and decisions

[The model](../header_path_audit/model.py) parses one bounded, strict JSON
manifest, assigns every declared horizontal span to one row of a dense
grid, then reads each column top-to-bottom. A cell has either one owner
or no label; a second owner is a geometry error, even with the same label.
[The CLI](../header_path_audit/__main__.py) merely reads and renders; it
uses a regular POSIX file or byte-bounded stdin and never writes the input.

Complete paths group first by the tuple of labels, then by the proposed
joined name. An exact-path group with multiple columns is one true
duplicate. A joined-name group with multiple different tuples is one
delimiter alias, with all of its path groups retained. Both findings can
occur together. Incomplete paths are reported by missing band and left
out of both groups because this tool does not guess their names.

The grid has O(columns × bands) bounded cells. Valid spans in each band
cannot touch more cells than there are columns; a conflict exits early.
Grouping is expected linear in complete paths, ignoring per-string
hashing, construction and output costs. Rows and groups use first-column
order independent of JSON object-key or non-overlapping span order.

Equality is case-sensitive Unicode string equality. Encodings which
fold case, normalize, truncate, or change separator rules can introduce
their own collisions, and this project does not model those transformations.
It does not flatten workbook rows, handle vertical merges, or make a claim
about decoding a flat name back to its original path. Stdin can still wait
for bytes or EOF. Reports contain labels; the tool isn't a redaction system.
