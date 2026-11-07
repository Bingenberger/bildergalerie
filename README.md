# Bildergalerie

Galerie für KI-generierte Bilder (CC0) mit Schlagworten, Stil und Beschreibung: öffentliche Suche,
Sammelsuche für Wortlisten mit ZIP-Download, Bildwünsche, Redaktion mit Upload, Prüfung und
Massenbearbeitung sowie eine lesende JSON-API für andere Apps (z. B. die Grundschultafel).

- Betrieb, Container-Vertrag, Umgebungsvariablen und Sicherheit: [PLATFORM.md](PLATFORM.md)
- JSON-API v1: [API.md](API.md)

## Entwicklung

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.lock -r requirements-test.lock --require-hashes
head -c 48 /dev/urandom | base64 > session-key
SECRET_KEY_FILE=session-key .venv/bin/python migrate.py
SECRET_KEY_FILE=session-key .venv/bin/python bootstrap.py <name>
SECRET_KEY_FILE=session-key .venv/bin/python app.py      # http://127.0.0.1:8081
```

Tests: `docker build --target tests -t bildergalerie-tests . && docker run --rm --network none bildergalerie-tests`

Daten liegen standardmäßig unter `data/` (nicht im Repository).

## Wartung

- `scripts/prepare_large_gallery.py --backfill-derivatives`: fehlende Vorschau- und Anzeigeversionen erzeugen
- `scripts/backfill_filename_tags.py`, `scripts/migrate_styles_to_image_field.py`: Altbestand bereinigen
- `process_missing_descriptions.py`: Beschreibungen per KI nachtragen (nur mit `GALLERY_AI_KEY_FILE`)

Im Container: `docker compose run --rm app python <skript>`.
