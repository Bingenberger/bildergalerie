# Operations

## Wichtige Pfade

- App: `/home/emrichschule/Bildergalerie`
- Uploads: `static/uploads`
- Thumbnails: `static/thumbnails`
- Anzeigeversionen: `static/display`
- Hauptdatenbank: `gallery.db`
- Alternative DB: `instance/gallery.db`

## App starten

Entwicklungsnah:

```bash
./.venv/bin/python app.py
```

Falls ein Prozessmanager genutzt wird, dort den normalen Restart-Weg verwenden.

## Sicherheitswartung

Admin-Passwort setzen oder erneuern:

```bash
./.venv/bin/python scripts/update_existing_instance.py --admin-password 'NEUES_STARKES_PASSWORT'
```

Nur `.env` absichern, ohne Benutzeränderung:

```bash
./.venv/bin/python scripts/update_existing_instance.py
```

## Große Bildbestände vorbereiten

Zusätzliche Indizes anlegen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --create-indexes
```

Fehlende Thumbnail- und Display-Dateien testweise nachziehen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --backfill-derivatives --limit 500
```

Fehlende Thumbnail- und Display-Dateien komplett nachziehen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --backfill-derivatives
```

Beides zusammen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --create-indexes --backfill-derivatives
```

## Stil-Feld aus alten Tags befüllen

Falls Stil bisher als Tag wie `aquarell-stil` gespeichert wurde:

```bash
./.venv/bin/python scripts/migrate_styles_to_image_field.py
```

Das Skript schreibt dabei zuerst nur `Image.style` und behält die alten Stil-Tags.

Erst nach manueller Prüfung die alten Stil-Tags entfernen:

```bash
./.venv/bin/python scripts/migrate_styles_to_image_field.py --delete-style-tags
```

## Prüfung nach Änderungen

Python-Dateien auf Syntax prüfen:

```bash
./.venv/bin/python -m py_compile app.py config.py utils.py security.py ai_manager.py extensions.py models.py blueprints/admin.py blueprints/public.py scripts/update_existing_instance.py scripts/prepare_large_gallery.py scripts/migrate_styles_to_image_field.py
```

App kurz initialisieren:

```bash
./.venv/bin/python -c "from app import create_app; app = create_app(); print('app-ok')"
```

## Backup

Vor Deployments sichern:

- `gallery.db`
- `instance/gallery.db` falls vorhanden
- `static/uploads`
- `static/thumbnails`
- `static/display`
- `.env`

## Typische Probleme

App startet nicht mit Hinweis auf `SECRET_KEY`:

- In `.env` einen Wert `SECRET_KEY=...` setzen
- Danach App neu starten

Upload schlägt fehl:

- Prüfen, ob Datei ein echtes Bild ist
- Prüfen, ob Dateigröße im Limit liegt
- Prüfen, ob Schreibrechte auf `static/uploads`, `static/thumbnails`, `static/display` vorhanden sind

Admin-Massenbearbeitung ist langsam:

- kleinere Seitengröße wählen
- Suche verwenden
- Indizes mit `prepare_large_gallery.py --create-indexes` sicherstellen

Fehlende Vorschaubilder:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --backfill-derivatives
```

## Empfehlungen

- Hinter HTTPS `SESSION_COOKIE_SECURE=true` in `.env` setzen.
- Für mehrere gleichzeitige Admins oder bei wachsender Last mittelfristig PostgreSQL planen.
- Große Backfills außerhalb der Hauptnutzungszeit laufen lassen.
