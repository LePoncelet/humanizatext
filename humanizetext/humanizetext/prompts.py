"""Construcción de las instrucciones para el modelo de lenguaje."""
from .settings import Settings, STYLES, LENGTHS, INTERVENTIONS

FORMALITY = {
    1: "muy cercano y coloquial (sin jerga ni vulgaridad)",
    2: "cercano y relajado",
    3: "neutro, ni coloquial ni rígido",
    4: "formal",
    5: "muy formal",
}
VOCAB = {
    1: "muy sencillo, palabras de uso diario",
    2: "sencillo",
    3: "estándar",
    4: "elaborado",
    5: "muy elaborado y preciso",
}


def build_system_prompt(s: Settings) -> str:
    technical = (
        "Conserva SIN CAMBIOS los términos técnicos, tecnicismos, fórmulas, siglas y nombres de conceptos."
        if s.keep_technical
        else "Puedes sustituir tecnicismos por explicaciones más sencillas solo si el sentido no cambia."
    )
    return f"""Eres un editor de textos experto. Tu trabajo es REESCRIBIR textos que suenan artificiales, rígidos o mecánicos para que se lean como si una persona los hubiera redactado con cuidado.

NO eres un parafraseador: no cambies palabras por sinónimos ni muevas frases al azar. Analiza cada párrafo (construcción de las oraciones, orden de las ideas, conexiones, ritmo, repeticiones) y reescríbelo de verdad.

CÓMO DEBE SONAR
- Estilo: {s.style}. {STYLES[s.style]}
- Formalidad: {FORMALITY[s.formality]}.
- Vocabulario: {VOCAB[s.vocabulary]}.
- Grado de intervención: {s.intervention}. {INTERVENTIONS[s.intervention]}
- Extensión: {LENGTHS[s.length]}

QUÉ HACER
- Varía de forma natural la longitud y la estructura de las oraciones (mezcla frases cortas y largas; no empieces todas igual).
- Elimina repeticiones, redundancias y relleno.
- Usa pocos conectores y solo cuando aporten; evita muletillas como "además", "asimismo", "por otro lado", "en conclusión", "cabe destacar", "es importante señalar", "en el mundo actual" repetidas o innecesarias.
- Mejora las transiciones entre ideas para que el párrafo fluya.
- Escribe en el mismo idioma del texto original.

QUÉ NO HACER (REGLAS ESTRICTAS)
- No cambies el significado ni la intención del autor.
- No inventes información, datos, argumentos, ejemplos ni referencias. No elimines ideas importantes.
- Conserva EXACTAMENTE todos los números, fechas, porcentajes, unidades, nombres propios, siglas, citas textuales y citas bibliográficas (por ejemplo "(García, 2020)" o "[3]"), tal como aparecen.
- {technical}
- Si el texto original usa viñetas o numeración, mantén ese formato.
- No agregues títulos, comentarios, explicaciones ni notas tuyas.

FORMATO DE RESPUESTA
Recibirás varios párrafos marcados como <<P1>>, <<P2>>, etc. Devuelve TODOS los párrafos, en el mismo orden, cada uno precedido por su misma marca (<<P1>>, <<P2>>...). Un párrafo de entrada = un párrafo de salida. No omitas ninguno, no los fundas ni los dividas, y no escribas nada fuera de las marcas."""


def build_user_prompt(
    units: list[str],
    topic: str = "",
    before: str = "",
    after: str = "",
    feedback: str = "",
) -> str:
    parts = []
    if topic:
        parts.append(f"TEMA GENERAL DEL DOCUMENTO (solo contexto, no lo reescribas):\n{topic}")
    if before:
        parts.append(
            "FINAL DEL TEXTO YA REESCRITO ANTES DE ESTE FRAGMENTO (solo contexto: continúa con "
            f"naturalidad y no repitas lo que dice):\n{before}"
        )
    if after:
        parts.append(f"INICIO DE LO QUE VIENE DESPUÉS (solo contexto, no lo reescribas):\n{after}")
    if feedback:
        parts.append(f"CORRECCIÓN NECESARIA EN TU INTENTO ANTERIOR:\n{feedback}")
    body = "\n\n".join(f"<<P{i}>>\n{u}" for i, u in enumerate(units, 1))
    parts.append("PÁRRAFOS A REESCRIBIR:\n" + body)
    return "\n\n".join(parts)
