"""Pruebas sin internet: usan un motor simulado en lugar del modelo real."""
import io, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from humanizetext.chunker import segment, make_chunks, join_blocks
from humanizetext.pipeline import Humanizer, TAG
from humanizetext.settings import Settings
from humanizetext.engine import LLMError
from humanizetext.file_reader import read_file, FileReadError
from humanizetext.exporter import to_docx


class MockClient:
    """Simula un modelo: reescribe cada párrafo cambiando el orden de las oraciones y respeta las marcas."""
    def __init__(self, drop_p=None, fail_after=None, lose_number=False):
        self.calls, self.drop_p, self.fail_after, self.lose_number = 0, drop_p, fail_after, lose_number

    def complete(self, system, user, temperature=0.7):
        self.calls += 1
        if self.fail_after is not None and self.calls > self.fail_after:
            raise LLMError("límite alcanzado")
        body = user.split("PÁRRAFOS A REESCRIBIR:\n")[1]
        out = []
        for n, t in TAG.findall(body):
            if self.drop_p and int(n) == self.drop_p and self.calls == 1:
                continue  # el modelo "olvida" un párrafo
            sents = re.split(r"(?<=\.)\s+", t.strip())
            new = " ".join(reversed(sents)).replace("Además,", "").replace("muy", "bastante")
            new = "Reformulado: " + new
            if self.lose_number:
                new = re.sub(r"\d+", "", new)
            out.append(f"<<P{n}>>\n{new}")
        return "\n\n".join(out)


def make_doc(n_paragraphs=40):
    paras = ["Introducción"]
    for i in range(n_paragraphs):
        paras.append(f"Párrafo número {i}. Es muy importante el tema. Además, en 2020 hubo {i+10} casos (García, 2020). "
                     f"La ONU lo confirmó. Esto es muy relevante para todos los casos del estudio {i}.")
    paras += ["Referencias", "García, J. (2020). Un libro. Editorial X."]
    return "\n\n".join(paras)


def test_chunking_keeps_everything_in_order():
    doc = make_doc(200)
    blocks = segment(doc, 3500)
    chunks = make_chunks(blocks, 3500)
    flat = [b for c in chunks for b in c]
    assert all(len(c) >= 1 for c in chunks) and len(chunks) > 5
    assert join_blocks(blocks) == doc
    assert [b.original for b in blocks if b.kind == "text"] == [b.original for b in flat]
    assert blocks[0].is_heading and blocks[-1].keep_reason == "bibliografía"


def test_long_paragraph_is_split_and_rejoined():
    para = " ".join(f"Esta es la oración número {i} del párrafo gigante." for i in range(400))
    blocks = segment(para, 1000)
    assert len(blocks) > 5 and all(len(b.original) <= 1000 for b in blocks)
    assert join_blocks(blocks) == para


def test_full_pipeline_no_loss():
    doc = make_doc(40)
    h = Humanizer(MockClient(), Settings(chunk_chars=1500, intervention="Ligera"))
    res = h.run(doc)
    assert res.complete and not res.error
    assert res.count("fallback") == 0 and res.count("pending") == 0
    out = res.text
    for i in range(40):
        assert f"Párrafo número {i}" in out or f"número {i}" in out
        assert "(García, 2020)" in out
    assert out.startswith("Introducción") and out.rstrip().endswith("Editorial X.")


def test_missing_paragraph_is_recovered():
    h = Humanizer(MockClient(drop_p=2), Settings(chunk_chars=1500))
    res = h.run(make_doc(6))
    assert res.count("fallback") == 0 and res.count("pending") == 0


def test_lost_numbers_fall_back_to_original():
    h = Humanizer(MockClient(lose_number=True), Settings(chunk_chars=1500))
    res = h.run(make_doc(3))
    assert res.count("fallback") == 3
    assert "(García, 2020)" in res.text and "2020" in res.text  # original preservado


def test_interrupted_run_is_reported_honestly():
    h = Humanizer(MockClient(fail_after=2), Settings(chunk_chars=1500))
    res = h.run(make_doc(40))
    assert not res.complete and res.error
    assert res.count("pending") > 0
    assert "Párrafo número 39" in res.text  # nada se pierde: lo pendiente queda como original


def test_files():
    from docx import Document
    d = Document(); d.add_paragraph("Hola mundo, esto es una prueba."); d.add_paragraph("Segundo párrafo.")
    buf = io.BytesIO(); d.save(buf)
    assert "Segundo párrafo." in read_file("a.docx", buf.getvalue())
    assert read_file("a.txt", "canción ñ".encode("cp1252")) == "canción ñ"
    try:
        read_file("a.xyz", b"x"); assert False
    except FileReadError:
        pass
    # PDF
    from reportlab.pdfgen import canvas
    b = io.BytesIO(); c = canvas.Canvas(b)
    c.drawString(72, 750, "Texto de prueba en un PDF con suficiente contenido para leer."); c.save()
    assert "Texto de prueba" in read_file("a.pdf", b.getvalue())


def test_docx_export():
    res = Humanizer(MockClient(), Settings(chunk_chars=1500)).run(make_doc(3))
    assert len(to_docx(res)) > 1000


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("OK  ", name)
