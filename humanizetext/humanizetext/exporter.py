"""Exportación del resultado a TXT y DOCX."""
import io
from .pipeline import Result


def to_txt(text: str) -> bytes:
    return text.encode("utf-8")


def to_docx(result: Result) -> bytes:
    from docx import Document
    doc = Document()
    current = None
    for b in result.blocks:
        if b.is_heading:
            doc.add_heading(b.final, level=2)
            current = None
        elif b.joiner == " " and current is not None:
            current.add_run(" " + b.final)
        else:
            current = doc.add_paragraph(b.final)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
