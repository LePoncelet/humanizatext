"""Comprobaciones automáticas para no perder información al reescribir."""
import re
import difflib
from .settings import Settings, LENGTH_RANGES

NUM = re.compile(r"\d+(?:[.,]\d+)*")
CITE = re.compile(
    r"\([^()]{0,120}?\b(?:1[5-9]|20)\d{2}[a-z]?[^()]{0,60}\)"  # (García, 2020)
    r"|\[\d+(?:\s*[,–-]\s*\d+)*\]"                              # [3] [1-4]
)
QUOTE = re.compile(r"[\"“«]([^\"”»]{12,})[\"”»]")
CAPITAL = re.compile(r"(?<=[a-záéíóúñ,;:] )([A-ZÁÉÍÓÚÑ][\wáéíóúñü]{2,})")
ACRONYM = re.compile(r"\b[A-ZÁÉÍÓÚÑ]{2,6}\b")


def _norm_num(s: str) -> str:
    return re.sub(r"\D", "", s)


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def validate(original: str, new: str | None, s: Settings) -> tuple[list[str], list[str], list[str]]:
    """Devuelve (errores, débiles, avisos).

    errores: se perdió contenido => se reintenta y, si persiste, se conserva el original.
    débiles: el resultado es demasiado parecido al original => se reintenta, pero se acepta.
    avisos:  cosas que conviene revisar (se muestran al usuario).
    """
    if not new or not new.strip():
        return ["El modelo no devolvió este párrafo."], [], []

    errors, weak, warns = [], [], []
    n_orig, n_new = _squash(original), _squash(new)

    missing_nums = sorted({_norm_num(x) for x in NUM.findall(original)} - {_norm_num(x) for x in NUM.findall(new)})
    missing_nums = [m for m in missing_nums if m]
    if missing_nums:
        errors.append("Faltan o cambiaron estos números/fechas: " + ", ".join(missing_nums[:8]) + ". Deben aparecer igual.")

    miss_cites = [c for c in CITE.findall(original) if _squash(c) not in n_new]
    if miss_cites:
        errors.append("Faltan estas citas, que deben aparecer idénticas: " + "; ".join(miss_cites[:5]))

    miss_quotes = [q for q in QUOTE.findall(original) if _squash(q) not in n_new]
    if miss_quotes:
        errors.append("Cambiaste una cita textual entre comillas; debe quedar idéntica: «" + miss_quotes[0][:80] + "…»")

    w_orig, w_new = len(n_orig.split()), len(n_new.split())
    if w_orig >= 12:
        lo, hi = LENGTH_RANGES[s.length]
        ratio = w_new / w_orig
        if ratio < lo:
            errors.append(f"Tu versión es demasiado corta ({w_new} palabras frente a {w_orig}): parece que omitiste ideas.")
        elif ratio > hi:
            errors.append(f"Tu versión es demasiado larga ({w_new} palabras frente a {w_orig}): parece que añadiste contenido.")

    if "<<P" in new or new.lower().startswith(("aquí tienes", "claro,", "por supuesto")):
        errors.append("Incluiste comentarios o marcas que no pertenecen al texto.")

    if w_orig >= 15:
        sim = difflib.SequenceMatcher(None, n_orig.lower(), n_new.lower()).ratio()
        limit = 0.995 if s.intervention == "Ligera" else 0.93
        if sim >= limit:
            weak.append("Quedó casi idéntico al original; reescribe con más profundidad la construcción de las oraciones.")

    names = set(CAPITAL.findall(original)) | set(ACRONYM.findall(original))
    lost = sorted(n for n in names if n not in new)
    if lost:
        warns.append("Revisa estos nombres/siglas que no aparecen en la versión nueva: " + ", ".join(lost[:6]))

    return errors, weak, warns
