"""Lectura de archivos TXT, DOCX y PDF."""
import io
import re


class FileReadError(Exception):
    pass


def read_file(name: str, data: bytes) -> str:
    ext = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    if ext == "txt":
        return _read_txt(data)
    if ext == "docx":
        return _read_docx(data)
    if ext == "pdf":
        return _read_pdf(data)
    raise FileReadError(f"Formato .{ext} no compatible. Usa PDF, DOCX o TXT.")


def _read_txt(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise FileReadError("No se pudo leer la codificación del archivo TXT.")


def _read_docx(data: bytes) -> str:
    try:
        from docx import Document
        from docx.table import Table
        from docx.text.paragraph import Paragraph
        doc = Document(io.BytesIO(data))
    except Exception as e:
        raise FileReadError(f"No se pudo abrir el DOCX ({e}).")
    out = []
    for child in doc.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            out.append(Paragraph(child, doc).text.strip())
        elif tag == "tbl":
            table = Table(child, doc)
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                out.append(" | ".join(cells))
    text = "\n\n".join(p for p in out if p)
    if not text.strip():
        raise FileReadError("El DOCX no contiene texto.")
    return text


def _read_pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise FileReadError("El PDF está protegido con contraseña.")
        pages = [(p.extract_text() or "") for p in reader.pages]
    except FileReadError:
        raise
    except Exception as e:
        raise FileReadError(f"No se pudo abrir el PDF ({e}).")
    text = "\n\n".join(_reflow(p) for p in pages if p.strip())
    if len(text.strip()) < 20:
        raise FileReadError(
            "El PDF no tiene texto seleccionable (parece escaneado, es decir, imágenes). "
            "Este programa no incluye OCR: convierte el PDF a Word/TXT con un OCR o copia el texto."
        )
    return text


def _reflow(page_text: str) -> str:
    """Los PDF cortan las líneas a mitad de frase. Une las líneas de cada párrafo."""
    page_text = page_text.replace("\r", "")
    page_text = re.sub(r"(\w)-\n(\w)", r"\1\2", page_text)  # palabras partidas con guion
    lines = [l.strip() for l in page_text.split("\n")]
    max_len = max((len(l) for l in lines), default=0)
    paragraphs, current = [], []
    for line in lines:
        if not line:
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        current.append(line)
        # Línea corta que termina en punto => fin probable de párrafo
        if line[-1] in ".?!:" and len(line) < 0.6 * max_len:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\n\n".join(paragraphs)
