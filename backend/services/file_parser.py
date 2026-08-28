import io
from pathlib import Path

import fitz
from docx import Document

from config import settings


ALLOWED_MIME = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
}


def detect_extension(filename: str, content_type: str | None) -> str:
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext in ("pdf", "docx"):
        return ext
    if content_type and content_type in ALLOWED_MIME:
        return ALLOWED_MIME[content_type]
    raise ValueError(f"Type de fichier non supporté: {filename}")


def extract_pdf(file_bytes: bytes) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    return "\n".join(page.get_text() for page in doc)


def extract_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(file_bytes: bytes, ext: str) -> str:
    if ext == "pdf":
        return extract_pdf(file_bytes)
    if ext == "docx":
        return extract_docx(file_bytes)
    raise ValueError(f"Extension non supportée: {ext}")


def pdf_to_images(file_bytes: bytes, dpi: int | None = None) -> list[bytes]:
    dpi = dpi or settings.document_to_image_dpi
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    images: list[bytes] = []
    for page in doc:
        pix = page.get_pixmap(matrix=matrix)
        images.append(pix.tobytes("png"))
    return images


def docx_to_images(file_bytes: bytes, dpi: int | None = None) -> list[bytes]:
    """Convert DOCX to text-based PDF pages via paragraph layout, then rasterize."""
    text = extract_docx(file_bytes)
    pdf_doc = fitz.open()
    page = pdf_doc.new_page(width=595, height=842)
    rect = fitz.Rect(50, 50, 545, 792)
    page.insert_textbox(rect, text or "(document vide)", fontsize=11)
    dpi = dpi or settings.document_to_image_dpi
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    images: list[bytes] = []
    for p in pdf_doc:
        pix = p.get_pixmap(matrix=matrix)
        images.append(pix.tobytes("png"))
    pdf_doc.close()
    return images


def document_to_images(file_bytes: bytes, ext: str) -> list[bytes]:
    if ext == "pdf":
        return pdf_to_images(file_bytes)
    return docx_to_images(file_bytes)
