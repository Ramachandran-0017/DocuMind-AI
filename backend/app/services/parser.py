"""Signature checks happen before storage. Parsing happens in a worker."""

import io
import re
import unicodedata
import zipfile
from pathlib import Path

import pymupdf as pdf
from docx import Document
from PIL import Image, ImageOps

TYPES = {
    ".txt": "text/plain",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
PIXELS = 20_000_000


def validate(name: str, data: bytes, limit: int) -> str:
    ext = Path(name).suffix.lower()
    if (
        not data
        or len(data) > limit
        or ext not in TYPES
        or re.search(r"[/\\:\x00-\x1f]", name)
        or len(name) > 180
    ):
        raise ValueError("Empty, oversized or unsupported file")
    try:
        if ext == ".txt":
            if "\0" in data.decode("utf-8-sig"):
                raise ValueError
        elif ext == ".pdf":
            if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
                raise ValueError
        elif ext == ".docx":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if (
                    len(z.filelist) > 2000
                    or sum(i.file_size for i in z.filelist) > 50_000_000
                    or "word/document.xml" not in z.namelist()
                    or "[Content_Types].xml" not in z.namelist()
                    or any(i.filename.endswith("vbaProject.bin") for i in z.filelist)
                ):
                    raise ValueError
        else:
            with Image.open(io.BytesIO(data)) as im:
                if im.width * im.height > PIXELS or im.format != (
                    "PNG" if ext == ".png" else "JPEG"
                ):
                    raise ValueError
                im.verify()
    except Exception as exc:
        raise ValueError("Invalid file signature or unsafe contents") from exc
    return ext


def ocr(image: Image.Image) -> str:
    buf = io.BytesIO()
    ImageOps.autocontrast(ImageOps.grayscale(image)).convert("RGB").save(buf, format="PNG")
    pix = pdf.Pixmap(buf.getvalue())
    with pdf.open(stream=pix.pdfocr_tobytes(language="eng"), filetype="pdf") as scan:
        return scan[0].get_text()


def extract(
    path: Path, ext: str, max_pages: int = 100, enable_ocr: bool = True, max_chars: int = 1_000_000
) -> list[tuple[str, bool]]:
    pages = []
    remaining = max_chars

    def add(text, used=False):
        nonlocal remaining
        text = unicodedata.normalize("NFKC", text).replace("\0", "").strip()
        text = re.sub(r"[ \t]+", " ", text)
        remaining -= len(text)
        if remaining < 0:
            raise ValueError("Text limit exceeded")
        pages.append((text, used))

    if ext == ".pdf":
        with pdf.open(stream=path.read_bytes(), filetype="pdf") as doc:
            if doc.needs_pass or len(doc) > max_pages:
                raise ValueError("Locked PDF or page limit exceeded")
            for page in doc:
                text = page.get_text(sort=True)
                if enable_ocr and (
                    not text.strip() or (len(text.strip()) < 25 and page.get_images())
                ):
                    if page.rect.get_area() * 9 > PIXELS:
                        raise ValueError("Page too large")
                    pix = page.get_pixmap(matrix=pdf.Matrix(3, 3))
                    add(ocr(Image.frombytes("RGB", (pix.width, pix.height), pix.samples)), True)
                else:
                    add(text)
    elif ext == ".docx":
        doc = Document(str(path))
        add(
            "\n".join(
                [p.text for p in doc.paragraphs]
                + [
                    " | ".join(c.text for c in row.cells)
                    for table in doc.tables
                    for row in table.rows
                ]
            )
        )
    elif ext == ".txt":
        add(path.read_text(encoding="utf-8-sig"))
    elif enable_ocr:
        with Image.open(path) as im:
            add(ocr(ImageOps.exif_transpose(im)), True)
    if not any(t for t, _ in pages):
        raise ValueError("No readable text. Check OCR preferences.")
    return pages
