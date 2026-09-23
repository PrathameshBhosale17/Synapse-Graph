from io import BytesIO

import pytest
from pypdf import PdfWriter
from synapse.ingest.reader import read, read_file


def test_blank_pdf_and_oversized_file(tmp_path):
    doc = PdfWriter()
    doc.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    doc.write(buffer)
    with pytest.raises(ValueError, match="OCR"):
        read("blank.pdf", buffer.getvalue())
    file = tmp_path / "too-big.txt"
    file.write_bytes(b"a" * (5 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="5 MiB"):
        read_file(file)
