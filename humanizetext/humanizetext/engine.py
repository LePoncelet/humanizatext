"""Cliente de modelos de lenguaje con API compatible con OpenAI.

Con un único código se puede usar: Groq, Google Gemini, OpenRouter (todos con capa gratuita)
o Ollama (modelo local en tu propio ordenador).
"""
import time
import requests

PROVIDERS = {
    "Groq (gratis, recomendado)": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "needs_key": True,
        "key_url": "https://console.groq.com/keys",
    },
    "Google Gemini (gratis)": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-2.5-flash",
        "needs_key": True,
        "key_url": "https://aistudio.google.com/apikey",
    },
    "OpenRouter (modelos gratuitos)": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "meta-llama/llama-3.3-70b-instruct:free",
        "needs_key": True,
        "key_url": "https://openrouter.ai/keys",
    },
    "Ollama (local, en tu ordenador)": {
        "base_url": "http://localhost:11434/v1",
        "model": "qwen2.5:7b",
        "needs_key": False,
        "key_url": "https://ollama.com/download",
    },
}


class LLMError(Exception):
    """Error del motor de lenguaje, con un mensaje pensado para mostrar al usuario."""


class LLMClient:
    def __init__(self, base_url: str, model: str, api_key: str = "",
                 timeout: int = 120, max_retries: int = 5):
        self.base_url = base_url.rstrip("/")
        self.model = model.strip()
        self.api_key = api_key.strip()
        self.timeout = timeout
        self.max_retries = max_retries

    def complete(self, system: str, user: str, temperature: float = 0.7) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "temperature": temperature,
            "max_tokens": 4096,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        last_error = "error desconocido"
        for attempt in range(self.max_retries):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
            except requests.exceptions.ConnectionError:
                if "localhost" in self.base_url:
                    raise LLMError("No se pudo conectar con Ollama. ¿Está instalado y abierto en tu ordenador?")
                last_error = "sin conexión con el servicio"
                time.sleep(2 * (attempt + 1))
                continue
            except requests.exceptions.Timeout:
                last_error = "el servicio tardó demasiado en responder"
                time.sleep(2 * (attempt + 1))
                continue
            except requests.exceptions.RequestException as e:
                raise LLMError(f"Error de red: {e}")

            if r.status_code == 200:
                try:
                    content = r.json()["choices"][0]["message"]["content"]
                except (KeyError, IndexError, ValueError, TypeError):
                    last_error = "respuesta inesperada del servicio"
                    time.sleep(2)
                    continue
                if content and content.strip():
                    return content.strip()
                last_error = "el modelo devolvió una respuesta vacía"
                continue
            if r.status_code in (401, 403):
                raise LLMError("La clave API no es válida o no tiene permiso. Revisa que la hayas copiado completa.")
            if r.status_code == 404:
                raise LLMError(f"No se encontró el modelo «{self.model}». Puede que haya cambiado de nombre: revisa el campo «Modelo».")
            if r.status_code == 429:
                wait = _retry_after(r) or min(15 * (attempt + 1), 60)
                last_error = "límite de uso gratuito alcanzado (se espera y se reintenta)"
                time.sleep(wait)
                continue
            if r.status_code >= 500:
                last_error = f"el servicio falló (código {r.status_code})"
                time.sleep(3 * (attempt + 1))
                continue
            raise LLMError(f"El servicio rechazó la petición (código {r.status_code}): {r.text[:200]}")
        raise LLMError(f"No se pudo completar la petición tras varios intentos: {last_error}.")

    def test(self) -> str:
        return self.complete("Responde solo con la palabra OK.", "Di OK.", temperature=0)


def _retry_after(r):
    try:
        return min(float(r.headers.get("retry-after", "")), 90)
    except (TypeError, ValueError):
        return None
