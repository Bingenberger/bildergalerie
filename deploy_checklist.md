# Deploy Checklist

## Vorbereitung

1. Datenbank sichern:
   - `gallery.db`
   - `instance/gallery.db` falls genutzt
2. Bilddaten sichern:
   - `static/uploads`
   - `static/thumbnails`
   - `static/display`
3. Prüfen, dass die virtuelle Umgebung und Abhängigkeiten vorhanden sind.
4. Neuen Codebestand auf die Zielinstanz übertragen.

## Sicherheitsupdate

1. Prüfen, ob `SECRET_KEY` in `.env` gesetzt ist.
2. Admin-Passwort setzen oder erneuern:

```bash
./.venv/bin/python scripts/update_existing_instance.py --admin-password 'NEUES_STARKES_PASSWORT'
```

3. Optional für HTTPS-Betrieb in `.env` ergänzen:

```env
SESSION_COOKIE_SECURE=true
```

## Skalierungsvorbereitung

1. Zusätzliche Indizes anlegen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --create-indexes
```

2. Fehlende Vorschaudateien zuerst vorsichtig testen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --backfill-derivatives --limit 500
```

3. Danach vollständig nachziehen:

```bash
./.venv/bin/python scripts/prepare_large_gallery.py --backfill-derivatives
```

## Stil-Migration

Wenn bisher `-stil` als normales Tag verwendet wurde, vor dem Funktionstest einmal migrieren:

```bash
./.venv/bin/python scripts/migrate_styles_to_image_field.py
```

Danach manuell prüfen, ob die neue Eigenschaft korrekt gesetzt wurde. Erst anschließend die alten Stil-Tags entfernen:

```bash
./.venv/bin/python scripts/migrate_styles_to_image_field.py --delete-style-tags
```

## Funktionstest

1. App starten.
2. Admin-Login prüfen.
3. Galerie laden und Suche testen.
4. Pagination in der Galerie prüfen.
5. `Batch Edit` öffnen:
   - Suche testen
   - Seitengröße ändern
   - kleine Massenänderung ausführen
6. Upload testen:
   - gültiges Bild
   - ungültige Datei
7. `Collect` und ZIP-Download testen.
8. KI-Metadaten nur testen, wenn `OPENAI_API_KEY` gesetzt sein soll.

## Beobachtung nach Go-Live

1. Beim ersten großen Backfill CPU, RAM und Plattenplatz beobachten.
2. App-Startzeit prüfen. Der frühere Thumbnail-Scan läuft nicht mehr beim Start.
3. Datenbankgröße und Antwortzeiten bei Suche und Admin-Nutzung beobachten.
4. Bei mehreren gleichzeitigen Admins oder langsamer Suche mittelfristig PostgreSQL einplanen.

## Zweite Instanz

Die gleichen Schritte auf der zweiten Instanz wiederholen:

```bash
./.venv/bin/python scripts/update_existing_instance.py --admin-password 'NEUES_STARKES_PASSWORT'
./.venv/bin/python scripts/migrate_styles_to_image_field.py
./.venv/bin/python scripts/migrate_styles_to_image_field.py --delete-style-tags
./.venv/bin/python scripts/prepare_large_gallery.py --create-indexes
./.venv/bin/python scripts/prepare_large_gallery.py --backfill-derivatives
```
