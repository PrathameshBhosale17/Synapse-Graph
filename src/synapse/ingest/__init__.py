"""Document intake for files, text and upload streams."""

from .reader import read_file
from .resume import ingest

__all__ = ["read_file", "ingest"]
