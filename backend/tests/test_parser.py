import os

import pymupdf as pdf
import pytest
from app.services.parser import extract, validate
from docx import Document


def test_parsing(tmp_path):
    p = tmp_path / "raw"
    doc = Document()
    doc.add_paragraph("Hello")
    doc.add_table(1, 1).cell(0, 0).text = "World"
    doc.save(str(p))
    assert extract(p, validate("a.docx", p.read_bytes(), 100000)) == [("Hello\nWorld", False)]
    with pdf.open() as f:
        f.new_page().insert_text((60, 80), "Hello PDF")
        f.new_page().insert_text((60, 80), "Second")
        p.write_bytes(f.tobytes())
    assert extract(p, validate("a.pdf", p.read_bytes(), 100000))[1][0] == "Second"
    with pytest.raises(ValueError):
        extract(p, ".pdf", 1)
    p.write_text("hello")
    assert extract(p, ".txt")[0][0] == "hello"


@pytest.mark.parametrize(
    "name,data",
    [
        ("../bad.txt", b"hi"),
        ("bad.pdf", b"hi"),
        ("a.docx", b"bad"),
        ("a.jpg", b"hi"),
        ("a.txt", b"\0"),
        ("a.exe", b"a"),
        ("a.txt", b"123456"),
    ],
)
def test_invalid(name, data):
    with pytest.raises(ValueError):
        validate(name, data, 5)


@pytest.mark.skipif(not os.getenv("TESSDATA_PREFIX"), reason="English OCR data required")
@pytest.mark.parametrize("ext", [".png", ".jpg", ".pdf"])
def test_scan(tmp_path, ext):
    with pdf.open() as f:
        page = f.new_page(width=450, height=130)
        page.insert_text((20, 70), "INVOICE 4826", fontsize=32)
        data = page.get_pixmap(matrix=pdf.Matrix(2, 2)).tobytes("jpg" if ext == ".jpg" else "png")
    if ext == ".pdf":
        with pdf.open() as f:
            page = f.new_page(width=450, height=130)
            page.insert_image(page.rect, stream=data)
            data = f.tobytes()
    p = tmp_path / "blob"
    p.write_bytes(data)
    assert "4826" in extract(p, validate("scan" + ext, data, 1000000))[0][0]
