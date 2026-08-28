from services.file_parser import extract_docx, extract_pdf, extract_text


def extract_from_bytes(file_bytes: bytes, ext: str) -> str:
    return extract_text(file_bytes, ext)


__all__ = ["extract_pdf", "extract_docx", "extract_from_bytes"]
