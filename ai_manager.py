"""Optionale KI-Metadaten (Beschreibung, Schlagworte) über Gemini/Vertex AI.

Standardmäßig aus. Eingeschaltet nur mit GALLERY_AI_KEY_FILE (Pfad zu einem
Service-Account-JSON, als Secretdatei eingebunden, nie im Image). Readiness und
Galerie funktionieren unabhängig davon; Fehler des Dienstes führen nur dazu, dass
keine Vorschläge kommen.
"""
import json
import mimetypes
import os
import time


class AIManager:
    def __init__(self):
        self.client = None
        self.model_name = "gemini-2.5-flash"
        self.max_retries = int(os.environ.get("GEMINI_MAX_RETRIES", "5"))
        self.base_retry_delay = float(os.environ.get("GEMINI_RETRY_DELAY", "2"))
        self._key_file = ""
        self._initialised = False

    def init_app(self, app):
        self._key_file = app.config.get("AI_KEY_FILE", "")
        self.location = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")
        self._logger = app.logger

    @property
    def enabled(self):
        return bool(self._key_file)

    def _client(self):
        """Erst beim ersten Gebrauch verbinden; ohne Schlüsseldatei nie."""
        if self._initialised:
            return self.client
        self._initialised = True
        if not self._key_file:
            return None
        try:
            with open(self._key_file, encoding="utf-8") as key_file:
                project_id = json.load(key_file).get("project_id")
            if not project_id:
                raise ValueError("project_id fehlt")
            from google import genai
            from google.oauth2 import service_account
            credentials = service_account.Credentials.from_service_account_file(
                self._key_file, scopes=["https://www.googleapis.com/auth/cloud-platform"])
            self.client = genai.Client(vertexai=True, project=project_id, location=self.location,
                                       credentials=credentials)
        except Exception as error:  # noqa: BLE001 - Dienst optional
            self._logger.warning("KI-Metadaten nicht verfügbar: %s", type(error).__name__)
            self.client = None
        return self.client

    @staticmethod
    def _guess_mime_type(image_path):
        mime_type, _ = mimetypes.guess_type(image_path)
        return mime_type or "application/octet-stream"

    @staticmethod
    def _is_retryable_error(error):
        message = str(error)
        return any(marker in message for marker in ("429", "RESOURCE_EXHAUSTED", "Too Many Requests"))

    def analyze_image(self, image_path):
        """Beschreibung und Schlagworte als {'description': str, 'tags': list} oder None."""
        client = self._client()
        if not client:
            return None
        from google.genai import types

        with open(image_path, "rb") as image_file:
            image_bytes = image_file.read()

        for attempt in range(1, self.max_retries + 1):
            try:
                response = client.models.generate_content(
                    model=self.model_name,
                    contents=[
                        "Beschreibe dieses Bild in maximal 100 Zeichen. "
                        "Identifiziere außerdem 2-3 prägnante Schlagworte (Tags). "
                        "Antworte ausschließlich im JSON-Format mit den Schlüsseln "
                        "'description' und 'tags'.",
                        types.Part.from_bytes(data=image_bytes, mime_type=self._guess_mime_type(image_path)),
                    ],
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
                )
                result = json.loads(response.text)
                if not isinstance(result, dict):
                    return None
                tags = result.get("tags") if isinstance(result.get("tags"), list) else []
                return {
                    "description": str(result.get("description", ""))[:200],
                    "tags": [str(t).lower().strip()[:50] for t in tags if str(t).strip()][:5],
                }
            except Exception as error:  # noqa: BLE001
                if self._is_retryable_error(error) and attempt < self.max_retries:
                    time.sleep(self.base_retry_delay * (2 ** (attempt - 1)))
                    continue
                self._logger.warning("KI-Analyse fehlgeschlagen: %s", type(error).__name__)
                return None
