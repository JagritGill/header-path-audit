"""Pure manifest validation and loss-of-identity reporting."""

import json
from typing import Literal, TypedDict, cast

MAX_BYTES = 262_144
MAX_COLUMNS = 128
MAX_BANDS = 8


class ManifestError(ValueError):
    """Invalid input. Errors don't echo header labels."""


class Column(TypedDict):
    column: int
    path: list[str | None]
    flat_name: str | None


class Gap(TypedDict):
    column: int
    missing_bands: list[int]


class PathGroup(TypedDict):
    columns: list[int]
    path: list[str]


class Alias(TypedDict):
    flat_name: str
    paths: list[PathGroup]


class Report(TypedDict):
    schema_version: Literal[1]
    unambiguous: bool
    columns: list[Column]
    uncovered: list[Gap]
    duplicate_paths: list[PathGroup]
    delimiter_aliases: list[Alias]


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in pairs:
        if key in out:
            raise ManifestError("duplicate JSON object key")
        out[key] = value
    return out


def _exact(data: object, keys: set[str], where: str) -> dict[str, object]:
    if not isinstance(data, dict) or data.keys() != keys:
        raise ManifestError(f"{where} must contain exactly: {', '.join(sorted(keys))}")
    return cast(dict[str, object], data)


def _integer(value: object, max_value: int, where: str) -> int:
    if type(value) is not int or not 1 <= value <= max_value:
        raise ManifestError(f"{where} must be an integer from 1 to {max_value}")
    return value


def _string(value: object, bound: int, where: str) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= bound:
        raise ManifestError(f"{where} must be a string with 1 to {bound} characters")
    if any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ManifestError(f"{where} contains a control character or surrogate")
    return value


def _bands(raw: object, width: int) -> list[list[str | None]]:
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_BANDS:
        raise ManifestError(f"bands must contain 1 to {MAX_BANDS} rows")
    allocated: list[list[str | None]] = []
    for band_i, raw_band in enumerate(raw, 1):
        where = f"band {band_i}"
        if not isinstance(raw_band, list) or len(raw_band) > width:
            raise ManifestError(f"{where} must contain at most {width} spans")
        row: list[str | None] = [None] * width
        for span_i, item in enumerate(raw_band, 1):
            spot = f"{where}, span {span_i}"
            span = _exact(item, {"start", "width", "label"}, spot)
            start = _integer(span["start"], width, f"{spot} start") - 1
            length = _integer(span["width"], width, f"{spot} width")
            label = _string(span["label"], 120, f"{spot} label")
            if not label.strip():
                raise ManifestError(f"{spot} label cannot be blank")
            if start + length > width:
                raise ManifestError(f"{spot} crosses the edge of the grid")
            for j in range(start, start + length):
                if row[j] is not None:
                    raise ManifestError(f"{spot} overlaps another span at column {j + 1}")
                row[j] = label
        allocated.append(row)
    return allocated


def audit(raw: bytes) -> Report:
    """Return column identity, missing labels and collisions under one separator."""
    if len(raw) > MAX_BYTES:
        raise ManifestError(f"manifest exceeds {MAX_BYTES} bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
    except ManifestError:
        raise
    except (ValueError, RecursionError):
        raise ManifestError("expected a UTF-8 JSON object") from None
    doc = _exact(data, {"width", "delimiter", "bands"}, "manifest")
    width = _integer(doc["width"], MAX_COLUMNS, "width")
    delimiter = _string(doc["delimiter"], 16, "delimiter")
    grid = _bands(doc["bands"], width)

    columns: list[Column] = []
    uncovered: list[Gap] = []
    paths: dict[tuple[str, ...], list[int]] = {}
    for i, parts in enumerate(zip(*grid, strict=True), 1):
        missing = [j for j, name in enumerate(parts, 1) if name is None]
        joined = None
        if missing:
            uncovered.append({"column": i, "missing_bands": missing})
        else:
            key = cast(tuple[str, ...], parts)
            joined = delimiter.join(key)
            paths.setdefault(key, []).append(i)
        columns.append({"column": i, "path": list(parts), "flat_name": joined})

    flat: dict[str, list[PathGroup]] = {}
    duplicates: list[PathGroup] = []
    for path, members in paths.items():
        group: PathGroup = {"path": list(path), "columns": members}
        if len(members) > 1:
            duplicates.append(group)
        flat.setdefault(delimiter.join(path), []).append(group)
    aliases: list[Alias] = [
        {"flat_name": name, "paths": groups} for name, groups in flat.items() if len(groups) > 1
    ]
    return {
        "schema_version": 1, "unambiguous": not (uncovered or duplicates or aliases),
        "columns": columns, "uncovered": uncovered, "duplicate_paths": duplicates,
        "delimiter_aliases": aliases,
    }
