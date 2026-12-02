"""HUMANIZATEXT – interfaz Streamlit."""
import html
import json

import streamlit as st
import streamlit.components.v1 as components

from humanizetext.engine import PROVIDERS, LLMClient, LLMError
from humanizetext.exporter import to_docx, to_txt
from humanizetext.file_reader import FileReadError, read_file
from humanizetext.pipeline import Humanizer
from humanizetext.settings import INTERVENTIONS, LENGTHS, STYLES, Settings

st.set_page_config(page_title="HUMANIZATEXT", page_icon="✍️", layout="wide")

st.markdown(
    """
    <style>
      .block-container {max-width: 1250px; padding-top: 2rem;}
      h1.ht-title {font-weight: 800; letter-spacing: .04em; margin-bottom: 0;}
      p.ht-sub {color: #6b7280; margin-top: .2rem; margin-bottom: 1.2rem;}
      div.stButton > button[kind="primary"] {font-weight: 700; letter-spacing: .05em;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- estado
for key, default in {
    "input_text": "",
    "uploader_n": 0,
    "loaded_file": None,
    "result": None,
    "source_text": "",
    "runs": 0,
}.items():
    st.session_state.setdefault(key, default)


def _secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


# ---------------------------------------------------------------- callbacks
def on_file_change():
    f = st.session_state.get(f"uploader_{st.session_state.uploader_n}")
    if f is None:
        return
    try:
        st.session_state.input_text = read_file(f.name, f.getvalue())
        st.session_state.loaded_file = f.name
        st.session_state.file_error = ""
    except FileReadError as e:
        st.session_state.file_error = str(e)


def clear_all():
    st.session_state.input_text = ""
    st.session_state.result = None
    st.session_state.source_text = ""
    st.session_state.loaded_file = None
    st.session_state.file_error = ""
    st.session_state.uploader_n += 1


# ---------------------------------------------------------------- barra lateral: motor de IA
with st.sidebar:
    st.header("⚙️ Motor de IA")
    provider_names = list(PROVIDERS)
    default_provider = _secret("PROVIDER", provider_names[0])
    provider = st.selectbox(
        "Servicio",
        provider_names,
        index=provider_names.index(default_provider) if default_provider in provider_names else 0,
    )
    cfg = PROVIDERS[provider]
    model = st.text_input("Modelo", value=_secret("MODEL", cfg["model"]), key=f"model_{provider}",
                          help="Si el servicio cambia el nombre del modelo, escribe aquí el nuevo.")
    base_url = cfg["base_url"]
    api_key = ""
    if cfg["needs_key"]:
        secret_key = _secret("API_KEY")
        if secret_key:
            api_key = secret_key
            st.caption("🔑 Usando la clave configurada por el administrador de la app.")
        else:
            api_key = st.text_input("Clave API (gratuita)", type="password")
            st.caption(f"Consíguela gratis en: {cfg['key_url']}")
    else:
        st.caption("Ollama funciona solo en tu ordenador. Instálalo desde ollama.com y ejecuta: "
                   f"`ollama pull {cfg['model']}`")
        base_url = st.text_input("Dirección de Ollama", value=base_url)

    if st.button("Probar conexión", use_container_width=True):
        if cfg["needs_key"] and not api_key:
            st.error("Falta la clave API.")
        else:
            try:
                with st.spinner("Probando…"):
                    LLMClient(base_url, model, api_key, max_retries=2).test()
                st.success("Conexión correcta ✅")
            except LLMError as e:
                st.error(str(e))

# ---------------------------------------------------------------- cabecera
st.markdown('<h1 class="ht-title">HUMANIZATEXT</h1>', unsafe_allow_html=True)
st.markdown('<p class="ht-sub">Convierte textos rígidos o artificiales en una redacción natural, clara y fluida. '
            'Sin límite de palabras: los documentos largos se dividen solos.</p>', unsafe_allow_html=True)

# ---------------------------------------------------------------- entrada
st.file_uploader(
    "Sube un archivo (PDF, DOCX o TXT) o pega el texto abajo",
    type=["pdf", "docx", "txt"],
    key=f"uploader_{st.session_state.uploader_n}",
    on_change=on_file_change,
)
if st.session_state.get("file_error"):
    st.error(st.session_state.file_error)
elif st.session_state.loaded_file:
    st.info(f"Archivo cargado: **{st.session_state.loaded_file}**. El texto aparece abajo y puedes editarlo.")

st.text_area("Texto original", key="input_text", height=300,
             placeholder="Pega aquí tu texto, o sube un archivo arriba…")
words = len(st.session_state.input_text.split())
st.caption(f"{words:,} palabras · {len(st.session_state.input_text):,} caracteres".replace(",", "."))

# ---------------------------------------------------------------- personalización
c1, c2 = st.columns([1, 2])
with c1:
    style = st.selectbox("Estilo de redacción", list(STYLES))
    st.caption(STYLES[style])
with c2:
    with st.expander("Opciones de personalización", expanded=True):
        a, b = st.columns(2)
        formality = a.slider("Nivel de formalidad", 1, 5, 3, help="1 = muy cercano · 5 = muy formal")
        vocabulary = b.slider("Complejidad del vocabulario", 1, 5, 3, help="1 = muy sencillo · 5 = muy elaborado")
        length = a.select_slider("Extensión del resultado", list(LENGTHS), value="Similar")
        intervention = b.select_slider("Grado de intervención", list(INTERVENTIONS), value="Media")
        keep_technical = st.checkbox("Conservar términos técnicos tal cual", value=True)

settings = Settings(style=style, formality=formality, vocabulary=vocabulary, length=length,
                    intervention=intervention, keep_technical=keep_technical)


# ---------------------------------------------------------------- ejecución
def run_humanize(source: str, variation: bool = False):
    if not source.strip():
        st.warning("Escribe o sube un texto primero.")
        return
    if cfg["needs_key"] and not api_key:
        st.warning("Falta la clave API gratuita. Pégala en el panel de la izquierda (⚙️ Motor de IA).")
        return
    s = Settings(**{**settings.__dict__, "temperature": 0.9 if variation else 0.7})
    engine = Humanizer(LLMClient(base_url, model, api_key), s)
    bar = st.progress(0.0, text="Preparando…")

    def on_progress(done, total, msg):
        bar.progress(min(done / total, 1.0), text=f"{msg} ({done}/{total} párrafos)")

    result = engine.run(source, on_progress)
    bar.empty()
    st.session_state.result = result
    st.session_state.source_text = source
    st.session_state.runs += 1


b1, b2, b3, _ = st.columns([2, 2, 1, 3])
if b1.button("HUMANIZAR TEXTO", type="primary", use_container_width=True):
    run_humanize(st.session_state.input_text)
if b2.button("🔄 Volver a humanizar", use_container_width=True,
             disabled=st.session_state.result is None,
             help="Genera otra versión distinta a partir del mismo texto original."):
    run_humanize(st.session_state.source_text or st.session_state.input_text, variation=True)
b3.button("🧹 Limpiar", on_click=clear_all, use_container_width=True)

# ---------------------------------------------------------------- resultados
res = st.session_state.result
if res is not None:
    st.divider()
    if res.error:
        st.error(f"⚠️ El proceso se detuvo antes de terminar: {res.error}")
        pend = res.count("pending")
        st.warning(f"Quedaron **{pend} párrafos sin procesar**. En el resultado aparecen con su texto original. "
                   "Cuando se resuelva el problema, pulsa «HUMANIZAR TEXTO» otra vez.")
    elif res.count("fallback"):
        st.warning(f"Texto procesado. **{res.count('fallback')} párrafo(s)** se dejaron sin cambios porque al "
                   "reescribirlos se perdía información (revisa el informe de abajo).")
    else:
        st.success("Texto humanizado completo ✅")

    left, right = st.columns(2)
    final_text = res.text
    with left:
        st.subheader("Original")
        st.text_area("original", value=st.session_state.source_text, height=420,
                     disabled=True, label_visibility="collapsed")
    with right:
        st.subheader("Resultado")
        st.text_area("resultado", value=final_text, height=420,
                     key=f"result_{st.session_state.runs}", label_visibility="collapsed")

    d1, d2, d3 = st.columns([1, 1, 1])
    with d1:
        components.html(
            f"""
            <button id="c" style="width:100%;padding:.55rem;border:1px solid #d1d5db;border-radius:.5rem;
              background:#fff;cursor:pointer;font:600 14px sans-serif">📋 Copiar resultado</button>
            <textarea id="t" style="position:fixed;left:-9999px">{html.escape(final_text)}</textarea>
            <script>
              const b=document.getElementById('c'), t=document.getElementById('t');
              b.onclick=async()=>{{
                try {{ await navigator.clipboard.writeText(t.value); }}
                catch(e) {{ t.select(); document.execCommand('copy'); }}
                b.textContent='✅ ¡Copiado!'; setTimeout(()=>b.textContent='📋 Copiar resultado',1800);
              }};
            </script>
            """,
            height=48,
        )
    d2.download_button("⬇️ Descargar .txt", to_txt(final_text), "humanizatext.txt",
                       mime="text/plain", use_container_width=True)
    d3.download_button("⬇️ Descargar .docx", to_docx(res), "humanizatext.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                       use_container_width=True)

    with st.expander("📊 Informe de calidad"):
        st.write(
            f"- Párrafos reescritos: **{res.count('ok')}**\n"
            f"- Títulos, tablas y bibliografía conservados tal cual: **{res.count('kept')}**\n"
            f"- Párrafos dejados sin cambios por seguridad: **{res.count('fallback')}**\n"
            f"- Párrafos pendientes (proceso interrumpido): **{res.count('pending')}**"
        )
        if res.warnings:
            st.markdown("**Para revisar:**")
            for w in res.warnings:
                st.write(f"- {w}")
        st.caption("Las comprobaciones automáticas vigilan números, fechas, citas y longitud. "
                   "Aun así, lee siempre el resultado final antes de entregarlo.")
