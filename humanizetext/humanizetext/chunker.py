"""División del documento en bloques y fragmentos, respetando párrafos y oraciones."""
import re
from dataclasses import dataclass

SENTENCE_SPLIT = re.compile(r'(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑ¿¡"“(\d])')
LIST_LINE = re.compile(r"^\s*(?:[-•*–]|\d+[.)])\s+")
REFERENCES_HEADING = re.compile(
    r"^\W*(?:\d+[.)]?\s*)?(referencias|bibliograf[ií]a|fuentes consultadas|references|bibliography|works cited)\b",
    re.IGNORECASE,
)


@dataclass
class Block:
    original: str
    kind: str = "text"          # "text" (se reescribe) o "keep" (se conserva tal cual)
    keep_reason: str = ""
    is_heading: bool = False
    joiner: str = "\n\n"        # separador con el bloque anterior
    output: str | None = None
    status: str = "pending"     # pending | ok | kept | fallback
    note: str = ""

    @property
    def final(self) -> str:
        return self.output if self.output is not None else self.original


def _is_heading(p: str) -> bool:
    if "\n" in p:
        return False
    words = p.split()
    return len(p) <= 90 and len(words) <= 14 and p[-1] not in ".;,:" and not LIST_LINE.match(p)


def _split_long(paragraph: str, max_chars: int) -> list[str]:
    if len(paragraph) <= max_chars:
        return [paragraph]
    sentences = SENTENCE_SPLIT.split(paragraph)
    pieces, cur = [], ""
    for s in sentences:
        # Una oración gigante (sin puntuación) se corta por espacios como último recurso
        while len(s) > max_chars:
            cut = s.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            if cur:
                pieces.append(cur)
                cur = ""
            pieces.append(s[:cut])
            s = s[cut:].lstrip()
        if cur and len(cur) + 1 + len(s) > max_chars:
            pieces.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip() if cur else s
    if cur:
        pieces.append(cur)
    return pieces


def segment(text: str, max_chars: int = 3500) -> list[Block]:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    raw = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    blocks: list[Block] = []
    in_references = False
    for p in raw:
        lines = [l.strip() for l in p.split("\n") if l.strip()]
        is_list = len(lines) > 1 and sum(bool(LIST_LINE.match(l)) for l in lines) >= len(lines) / 2
        p = "\n".join(lines) if is_list else " ".join(lines)

        if _is_heading(p):
            in_references = bool(REFERENCES_HEADING.match(p))
            blocks.append(Block(p, kind="keep", keep_reason="título", is_heading=True))
        elif in_references:
            blocks.append(Block(p, kind="keep", keep_reason="bibliografía"))
        elif " | " in p:
            blocks.append(Block(p, kind="keep", keep_reason="tabla"))
        else:
            for i, piece in enumerate(_split_long(p, max_chars)):
                blocks.append(Block(piece, joiner="\n\n" if i == 0 else " "))
    return blocks


def make_chunks(blocks: list[Block], max_chars: int) -> list[list[Block]]:
    """Agrupa bloques de texto consecutivos en fragmentos de hasta max_chars."""
    chunks, cur, size = [], [], 0
    for b in blocks:
        if b.kind != "text":
            continue
        if cur and size + len(b.original) > max_chars:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(b)
        size += len(b.original)
    if cur:
        chunks.append(cur)
    return chunks


def join_blocks(blocks: list[Block]) -> str:
    out = ""
    for i, b in enumerate(blocks):
        out += (b.joiner if i else "") + b.final
    return out
