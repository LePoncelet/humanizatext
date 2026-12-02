"""Configuración de la reescritura (lo que el usuario elige en la interfaz)."""
from dataclasses import dataclass

STYLES = {
    "Universitario natural": (
        "Lenguaje claro, sencillo y propio de un estudiante universitario que escribe con cuidado: "
        "frases directas, vocabulario correcto sin sonar pomposo, algo de variedad en el ritmo."
    ),
    "Formal académico": (
        "Registro académico adecuado para informes, investigaciones y monografías: precisión, "
        "tono impersonal o de primera persona del plural cuando encaje, argumentación ordenada, "
        "sin rigidez ni frases infladas."
    ),
    "Natural sencillo": (
        "Lenguaje cotidiano, directo y fácil de entender. Frases cortas y medias, vocabulario común, "
        "como si se lo explicaras a alguien con claridad."
    ),
    "Explicativo": (
        "Desarrolla las ideas de forma clara y ordenada, avanzando paso a paso. Puede aclarar "
        "relaciones entre ideas ya presentes en el texto, sin añadir datos nuevos."
    ),
    "Profesional": (
        "Redacción seria, fluida y bien estructurada, propia de un documento de trabajo o un informe "
        "empresarial: precisa, sobria y fácil de leer."
    ),
}

LENGTHS = {
    "Más breve": "Puedes condensar ligeramente (aprox. 85-95 % de la extensión original), sin perder ninguna idea.",
    "Similar": "Mantén una extensión parecida a la original (entre 90 % y 110 %).",
    "Más desarrollado": "Puedes desarrollar un poco más la redacción (aprox. 105-125 %), solo con claridad, sin añadir información nueva.",
}
# Rango aceptado de (palabras salida / palabras entrada) según la extensión elegida
LENGTH_RANGES = {
    "Más breve": (0.45, 1.15),
    "Similar": (0.6, 1.35),
    "Más desarrollado": (0.8, 1.8),
}

INTERVENTIONS = {
    "Ligera": "Corrige lo que suene rígido o repetitivo pero conserva la mayor parte de la estructura original de las oraciones.",
    "Media": "Reestructura las oraciones que lo necesiten, cambia el orden de las ideas dentro del párrafo cuando mejore la lectura y reduce repeticiones.",
    "Profunda": "Reescribe con libertad la construcción de oraciones y párrafos: une, divide y reordena ideas para que el texto fluya como escrito de cero, siempre con el mismo contenido.",
}


@dataclass
class Settings:
    style: str = "Universitario natural"
    formality: int = 3          # 1 = muy coloquial ... 5 = muy formal
    vocabulary: int = 3         # 1 = muy sencillo ... 5 = muy elaborado
    length: str = "Similar"
    intervention: str = "Media"
    keep_technical: bool = True
    chunk_chars: int = 3500     # tamaño máximo de cada fragmento enviado al modelo
    temperature: float = 0.7
