import os
import json
import time
import mimetypes
from google import genai
from google.genai import types

class AIManager:
    def __init__(self):
        self.client = None
        self.model_name = "gemini-2.5-flash"
        self.location = os.environ.get("GOOGLE_CLOUD_LOCATION", "global")
        self.key_path = os.path.join(os.path.dirname(__file__), "key3.json")
        self.project_id = None
        self.max_retries = int(os.environ.get("GEMINI_MAX_RETRIES", "5"))
        self.base_retry_delay = float(os.environ.get("GEMINI_RETRY_DELAY", "2"))

        if not os.path.exists(self.key_path):
            print(f"Google service account key not found: {self.key_path}")
            return

        os.environ.setdefault("GOOGLE_APPLICATION_CREDENTIALS", self.key_path)

        try:
            with open(self.key_path, "r", encoding="utf-8") as key_file:
                key_data = json.load(key_file)
            self.project_id = key_data.get("project_id")
        except Exception as e:
            print(f"Failed to read Google service account key: {e}")
            return

        if not self.project_id:
            print("Google project_id missing in key3.json. Skipping analysis.")
            return

        try:
            self.client = genai.Client(
                vertexai=True,
                project=self.project_id,
                location=self.location,
            )
        except Exception as e:
            print(f"Failed to initialize Gemini client: {e}")

    def _guess_mime_type(self, image_path):
        mime_type, _ = mimetypes.guess_type(image_path)
        return mime_type or "application/octet-stream"

    def _is_retryable_error(self, error):
        message = str(error)
        retry_markers = (
            "429",
            "RESOURCE_EXHAUSTED",
            "Too Many Requests",
        )
        return any(marker in message for marker in retry_markers)

    def analyze_image(self, image_path):
        """
        Sends image to Gemini to generate description and tags.
        Returns a dict: {'description': str, 'tags': list}
        """
        if not self.client:
            print("Gemini client not available. Skipping analysis.")
            return None

        with open(image_path, "rb") as image_file:
            image_bytes = image_file.read()

        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=[
                        "Beschreibe dieses Bild in maximal 100 Zeichen. "
                        "Identifiziere außerdem 2-3 prägnante Schlagworte (Tags). "
                        "Antworte ausschließlich im JSON-Format mit den Schlüsseln "
                        "'description' und 'tags'.",
                        types.Part.from_bytes(
                            data=image_bytes,
                            mime_type=self._guess_mime_type(image_path),
                        ),
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                )

                result = json.loads(response.text)

                # Sanitize tags (lowercase)
                if 'tags' in result and isinstance(result['tags'], list):
                    result['tags'] = [t.lower().strip() for t in result['tags']]

                return result

            except Exception as e:
                if self._is_retryable_error(e) and attempt < self.max_retries:
                    delay = self.base_retry_delay * (2 ** (attempt - 1))
                    print(
                        f"Gemini rate limit reached for {os.path.basename(image_path)}. "
                        f"Retrying in {delay:.1f}s ({attempt}/{self.max_retries})..."
                    )
                    time.sleep(delay)
                    continue

                print(f"Error during AI analysis: {e}")
                return None
