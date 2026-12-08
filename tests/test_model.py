import itertools
import json
import unittest

from header_path_audit import ManifestError, audit


def span(start, width, label):
    return {"start": start, "width": width, "label": label}


def run(width, bands, delimiter="/"):
    return audit(json.dumps({"width": width, "delimiter": delimiter, "bands": bands}).encode())


def pairs(groups):
    return {
        pair for group in groups for pair in itertools.combinations(sorted(group), 2)
    }


class ModelTest(unittest.TestCase):
    def test_4096_small_grids_against_pairwise_oracle(self):
        checked = 0
        for cells in itertools.product((None, "a", "b", "a/a"), repeat=6):
            reference = [(cells[i], cells[3 + i]) for i in range(3)]
            bands = [
                [span(i + 1, 1, label) for i, label in enumerate(row) if label is not None]
                for row in (cells[:3], cells[3:])
            ]
            result = run(3, bands)
            self.assertEqual([tuple(c["path"]) for c in result["columns"]], reference)
            complete = [(i, p) for i, p in enumerate(reference, 1) if None not in p]
            duplicates = set()
            aliases = set()
            for (i, p), (j, q) in itertools.combinations(complete, 2):
                if p == q:
                    duplicates.add((i, j))
                elif "/".join(p) == "/".join(q):
                    aliases.add((i, j))
            self.assertEqual(pairs(g["columns"] for g in result["duplicate_paths"]), duplicates)
            actual_aliases = {
                tuple(sorted((i, j)))
                for alias in result["delimiter_aliases"]
                for a, b in itertools.combinations(alias["paths"], 2)
                for i in a["columns"] for j in b["columns"]
            }
            self.assertEqual(actual_aliases, aliases)
            gaps = {i for i, p in enumerate(reference, 1) if None in p}
            self.assertEqual(gaps, {g["column"] for g in result["uncovered"]})
            self.assertEqual(result["unambiguous"], not (gaps or duplicates or aliases))
            checked += 1
        self.assertEqual(checked, 4096)

    def test_merged_scan_and_reordered_disjoint_spans(self):
        bands = [[span(1, 2, "Alpha"), span(3, 1, "Beta")],
                 [span(2, 1, "leaf"), span(3, 1, "twig")], []]
        first = run(3, bands)
        self.assertEqual(first, run(3, [list(reversed(row)) for row in bands]))
        self.assertEqual(first["columns"][1]["path"], ["Alpha", "leaf", None])
        self.assertEqual(first["uncovered"][0], {"column": 1, "missing_bands": [2, 3]})

    def test_duplicate_and_alias_can_overlap_as_findings(self):
        result = run(3, [[span(1, 2, "a"), span(3, 1, "a/a")],
                         [span(1, 2, "a/a"), span(3, 1, "a")]])
        self.assertEqual(result["duplicate_paths"], [{"columns": [1, 2], "path": ["a", "a/a"]}])
        self.assertEqual(result["delimiter_aliases"], [{
            "flat_name": "a/a/a",
            "paths": [{"columns": [1, 2], "path": ["a", "a/a"]},
                      {"columns": [3], "path": ["a/a", "a"]}],
        }])

    def test_labels_are_not_normalized_or_trimmed(self):
        result = run(4, [[span(1, 1, "A"), span(2, 1, " A"),
                          span(3, 1, "é"), span(4, 1, "e\u0301")]], " ")
        self.assertTrue(result["unambiguous"])
        self.assertEqual([c["flat_name"] for c in result["columns"]], ["A", " A", "é", "e\u0301"])

    def test_limit_is_inclusive(self):
        result = run(128, [[span(1, 128, str(i))] for i in range(8)])
        self.assertEqual(result["duplicate_paths"][0]["columns"], list(range(1, 129)))

    def test_invalid_geometry_and_labels(self):
        for w, bands, delim in (
            (0, [[]], "/"), (True, [[]], "/"), (129, [[]], "/"), (1, [], "/"),
            (1, [[]] * 9, "/"), (1, [[span(0, 1, "a")]], "/"),
            (2, [[span(2, 2, "a")]], "/"),
            (2, [[span(1, 2, "a"), span(2, 1, "a")]], "/"),
            (1, [[span(1, 1, " ")]], "/"), (1, [[span(1, 1, "\x1b")]], "/"),
            (1, [[span(1, 1, "\ud800")]], "/"), (1, [[span(1, 1, "x" * 121)]], "/"),
            (1, [[dict(span(1, 1, "a"), height=1)]], "/"), (1, [[]], "\n"),
        ):
            with self.subTest(w=w, bands=bands), self.assertRaises(ManifestError):
                run(w, bands, delim)

    def test_invalid_data_limits_and_duplicate_keys(self):
        for raw in (b"\xff", b"{}", b"[]", b" " * 262_145,
                    b'{"width":1,"width":2,"delimiter":"/","bands":[[]]}',
                    b"[" * 6000 + b"]" * 6000):
            with self.assertRaises(ManifestError):
                audit(raw)
