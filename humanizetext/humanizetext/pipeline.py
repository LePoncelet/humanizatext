"""Orquestación: divide, reescribe fragmento a fragmento, valida y une en orden."""
import re
from dataclasses import dataclass, field
from typing import Callable, Optional

from .chunker import Block, segment, make_chunks, join_blocks
from .engine import LLMError
from .prompts import build_system_prompt, build_user_prompt
from .settings import Settings
from .validator import validate

TAG = re.compile(r"<<P(\d+)>>\s*(.*?)(?=<<P\d+>>|\Z)", re.DOTALL)
MAX_PARAGRAPH_RETRIES = 2


@dataclass
class Result:
    blocks: list[Block]
    complete: bool = True
    error: str = ""
    warnings: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return join_blocks(self.blocks)

    def count(self, status: str) -> int:
        return sum(1 for b in self.blocks if b.status == status)


def _clean_output(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```\w*\n|\n```$", "", text)
    return text.strip()


class Humanizer:
    def __init__(self, client, settings: Settings):
        self.client = client
        self.s = settings
        self.system = build_system_prompt(settings)

    # --- llamada al modelo -------------------------------------------------
    def _rewrite(self, blocks: list[Block], topic: str, before: str, after: str, feedback: str = "") -> dict[int, str]:
        user = build_user_prompt([b.original for b in blocks], topic, before, after, feedback)
        raw = self.client.complete(self.system, user, self.s.temperature)
        found = {int(n): _clean_output(t) for n, t in TAG.findall(raw)}
        if not found and len(blocks) == 1:  # el modelo respondió sin marcas
            found = {1: _clean_output(raw)}
        return found

    # --- proceso principal -------------------------------------------------
    def run(self, text: str, progress: Optional[Callable[[int, int, str], None]] = None) -> Result:
        blocks = segment(text, self.s.chunk_chars)
        result = Result(blocks=blocks)
        for b in blocks:
            if b.kind == "keep":
                b.status, b.note = "kept", f"Se conservó sin cambios ({b.keep_reason})"
        chunks = make_chunks(blocks, self.s.chunk_chars)
        total = sum(len(c) for c in chunks)
        if total == 0:
            result.error = "No se encontró texto para reescribir."
            result.complete = False
            return result

        topic = next((b.original[:300] for b in blocks if b.kind == "text"), "")
        done, last_output = 0, ""
        text_blocks = [b for b in blocks if b.kind == "text"]

        try:
            for ci, chunk in enumerate(chunks, 1):
                if progress:
                    progress(done, total, f"Reescribiendo fragmento {ci} de {len(chunks)}…")
                nxt_idx = text_blocks.index(chunk[-1]) + 1
                after = text_blocks[nxt_idx].original[:300] if nxt_idx < len(text_blocks) else ""
                outs = self._rewrite(chunk, topic, last_output[-600:], after)
                for i, b in enumerate(chunk, 1):
                    self._settle(b, outs.get(i), topic, last_output[-600:], after, result)
                    if b.status == "ok":
                        last_output = b.final
                    done += 1
                    if progress:
                        progress(done, total, f"Fragmento {ci} de {len(chunks)} listo")
        except LLMError as e:
            result.complete = False
            result.error = str(e)
        return result

    def _settle(self, b: Block, candidate: Optional[str], topic: str, before: str, after: str, result: Result):
        """Valida un párrafo; reintenta de forma individual si hace falta."""
        errors, weak, warns = validate(b.original, candidate, self.s)
        attempts = 0
        while (errors or weak) and attempts < MAX_PARAGRAPH_RETRIES:
            attempts += 1
            feedback = " ".join(errors + weak)
            retry = self._rewrite([b], topic, before, after, feedback)
            new = retry.get(1)
            n_err, n_weak, n_warn = validate(b.original, new, self.s)
            if new is not None and (not n_err or len(n_err) < len(errors)):
                candidate, errors, weak, warns = new, n_err, n_weak, n_warn
            if not errors and not weak:
                break
        if errors:
            b.status, b.output = "fallback", None
            b.note = "No se pudo reescribir sin perder información; se dejó el original. Motivo: " + " ".join(errors)
            result.warnings.append(f"Párrafo conservado sin cambios: «{b.original[:60]}…» — {' '.join(errors)}")
        else:
            b.status, b.output = "ok", candidate
            if weak:
                b.note = "Cambios leves: el modelo mantuvo una estructura muy parecida."
            for w in warns:
                result.warnings.append(f"«{b.original[:50]}…» — {w}")
