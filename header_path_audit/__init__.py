"""Audit declared multi-band column headings before flattening them."""

from .model import ManifestError, audit

__all__ = ["ManifestError", "audit"]
