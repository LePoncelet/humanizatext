# ✍️ HUMANIZATEXT

Programa que reescribe textos rígidos o artificiales para que suenen naturales, claros y fluidos. Usa un **modelo de lenguaje real** (no cambia palabras por sinónimos) y **no tiene límite de palabras**: los documentos largos se dividen solos en fragmentos y se vuelven a unir en el orden original.

---

## 1. ¿Cómo funciona por dentro? (en pocas palabras)

1. Lees un texto (pegado o desde PDF / DOCX / TXT).
2. El programa lo separa en párrafos. **Títulos, tablas y la sección de Referencias/Bibliografía no se tocan.**
3. Agrupa los párrafos en fragmentos de ~3.500 caracteres y se los envía al modelo con instrucciones de estilo. A cada fragmento le pasa también el final de lo ya reescrito (para mantener la continuidad y no repetir).
4. **Cada párrafo se revisa automáticamente**: números, fechas, citas `(García, 2020)` / `[3]`, citas entre comillas y longitud. Si el modelo pierde algo, se le pide que lo corrija; si aun así falla, **se deja el párrafo original** y se avisa. Nunca se descarta nada.
5. Si el servicio se interrumpe (por ejemplo, límite gratuito), el programa lo dice claramente e indica cuántos párrafos quedaron sin procesar. No finge haber terminado.

## 2. El motor de IA gratuito

La app necesita un modelo de lenguaje. **No se incluye uno dentro de la app** porque Streamlit Community Cloud solo da ~1 GB de memoria y no tiene tarjeta gráfica: un modelo local de calidad no cabe ahí. Opciones gratuitas:

| Opción | Coste | Calidad | Funciona en Streamlit Cloud | Requisitos y límites |
|---|---|---|---|---|
| **Groq** (recomendada) | Gratis, con clave | Muy buena (modelos Llama 70B) | ✅ Sí | Clave gratuita. Tiene límites por minuto y por día: un documento muy largo puede tardar o pausarse; el programa espera y reintenta solo. |
| **Google Gemini** | Gratis, con clave | Muy buena | ✅ Sí | Clave gratuita de Google AI Studio. Límites diarios; los datos enviados pueden usarse para mejorar sus servicios en la capa gratuita. |
| **OpenRouter** (modelos `:free`) | Gratis, con clave | Variable | ✅ Sí | Límites bajos y cambian a menudo. |
| **Ollama** (local) | Totalmente gratis, sin clave ni internet | Depende de tu PC (modelo 7B: aceptable; 14B+: mejor) | ❌ Solo en tu ordenador | Modelo 7B: unos 8 GB de RAM (mejor con 16 GB o tarjeta gráfica); sin GPU es lento (puede tardar minutos por página). Sin límites de uso. |

> ⚠️ Los nombres de modelos gratuitos cambian con el tiempo. Si aparece el error «No se encontró el modelo», escribe el nombre nuevo en el campo **Modelo** del panel izquierdo (lo encuentras en la web del servicio).
>
> ⚠️ Privacidad: con Groq/Gemini/OpenRouter tu texto se envía a sus servidores. Si es confidencial, usa Ollama.

### Cómo conseguir la clave gratuita de Groq (2 minutos)
1. Entra en https://console.groq.com e inicia sesión (con Google, por ejemplo).
2. Ve a **API Keys** → **Create API Key**.
3. Copia la clave (empieza por `gsk_`). **Es secreta: no la publiques ni la subas a GitHub.**
4. Cuando uses la app, pégala en el panel izquierdo, en «Clave API».

## 3. Subir el proyecto a GitHub (sin instalar nada)

1. Crea una cuenta en https://github.com (gratis).
2. Pulsa el botón **+** (arriba a la derecha) → **New repository**.
3. En *Repository name* escribe `humanizatext`. Déjalo en **Public**. Pulsa **Create repository**.
4. En la página nueva pulsa **uploading an existing file**.
5. Descomprime el ZIP que te he dado y **arrastra todo su contenido** (`app.py`, `requirements.txt`, `README.md`, la carpeta `humanizetext`, la carpeta `.streamlit`, etc.) a la ventana. Si tu navegador no deja arrastrar carpetas, puedes subir primero los archivos sueltos y luego crear las carpetas con **Add file → Create new file** escribiendo en el nombre `humanizetext/engine.py` (la barra `/` crea la carpeta) y pegando el contenido.
6. Abajo pulsa **Commit changes**.

> No subas `.streamlit/secrets.toml` (tu clave). El archivo `.gitignore` ya lo evita; el ZIP solo incluye `secrets.toml.example`, que es un ejemplo sin clave real.

## 4. Publicarlo en Streamlit Community Cloud (gratis)

1. Entra en https://share.streamlit.io e inicia sesión con tu cuenta de GitHub.
2. Pulsa **Create app** → **Deploy a public app from GitHub**.
3. Elige tu repositorio `humanizatext`, rama `main`, y en *Main file path* escribe `app.py`.
4. Pulsa **Deploy**. Tarda 2-3 minutos. Al terminar tendrás un enlace público.
5. Abre la app, pega tu clave de Groq en el panel izquierdo y pulsa **Probar conexión**.

**¿Necesito configurar algo más?** Solo la clave gratuita. Por defecto cada persona que usa la app pone la suya. Si quieres que funcione sin pedir clave, en Streamlit Cloud ve a *Manage app → Settings → Secrets* y pega `API_KEY = "tu_clave"` (pero entonces todos los visitantes gastarán TU cuota gratuita, y puedes hacer la app privada desde *Share*).

## 5. Usarlo en tu ordenador (opcional)

1. Instala Python desde https://www.python.org/downloads (marca «Add Python to PATH» en Windows).
2. Abre una terminal en la carpeta del proyecto y ejecuta:
   ```
   pip install -r requirements.txt
   streamlit run app.py
   ```
3. Se abrirá en el navegador. Para el modo local sin clave, instala Ollama (https://ollama.com/download), ejecuta `ollama pull qwen2.5:7b` y elige «Ollama» en el panel izquierdo.

## 6. Uso

1. Pega el texto o sube un archivo (PDF, DOCX, TXT).
2. Elige el estilo y, si quieres, ajusta formalidad, vocabulario, extensión, grado de intervención y conservación de términos técnicos.
3. Pulsa **HUMANIZAR TEXTO**. Verás el progreso por párrafos.
4. Compara original y resultado, copia o descarga (.txt / .docx). **Volver a humanizar** genera otra versión; **Limpiar** empieza de cero.
5. Abre el **Informe de calidad** para ver qué se reescribió, qué se conservó y qué conviene revisar.

## 7. Limitaciones (importante conocerlas)

- **PDF escaneados** (imágenes de páginas) no se pueden leer: no incluye OCR. Convierte antes el PDF a Word/TXT.
- Del PDF/DOCX se extrae **solo el texto**: el formato original (tablas complejas, imágenes, pies de página) no se reproduce en el resultado.
- La calidad depende del modelo elegido. Un modelo pequeño local (7B) puede cometer más errores que uno grande; por eso existen las comprobaciones automáticas.
- Las comprobaciones vigilan números, fechas, citas, textos entre comillas y longitud; **no pueden garantizar que el sentido se mantenga al 100 %**. Lee el resultado antes de usarlo.
- Los nombres propios y siglas que desaparezcan se avisan en el informe, pero no bloquean el párrafo.
- Los títulos cortos (sin punto final) y todo lo que viene después de un título «Referencias» o «Bibliografía» se conservan sin cambios.
- No se promete que ningún detector de IA clasifique el resultado como humano: el objetivo es mejorar la redacción. Si es un trabajo académico, revisa las normas de tu institución sobre el uso de herramientas de IA.

## 8. Estructura

```
app.py                   Interfaz Streamlit
requirements.txt         Dependencias (solo 4)
humanizetext/
  settings.py            Estilos y opciones
  prompts.py             Instrucciones al modelo
  engine.py              Conexión con Groq / Gemini / OpenRouter / Ollama
  file_reader.py         Lectura de PDF, DOCX, TXT
  chunker.py             División en fragmentos y unión en orden
  validator.py           Comprobaciones para no perder información
  pipeline.py            Proceso completo con reintentos
  exporter.py            Descarga TXT / DOCX
tests/test_core.py       Pruebas automáticas (python tests/test_core.py)
```
