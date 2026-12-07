# JSON-API v1 der Bildergalerie

Nur lesend, versioniert, alle Antworten JSON (UTF-8). Verbindlicher Vertrag für die
Grundschultafel; Änderungen nur abwärtskompatibel (neue Felder), sonst `/api/v2`.

## Zugriff

- `GALLERY_PUBLIC=true` (Standard): API und Bilder sind öffentlich lesbar, wie die Oberfläche.
- `GALLERY_PUBLIC=false`: API und Bilder nur mit Anmeldung oder mit
  `Authorization: Bearer <token>`; das Token liegt in der Datei aus `GALLERY_API_TOKEN_FILE`.
  Ohne Token-Datei gibt es dann keinen anonymen Zugriff. Das Token öffnet nur API und Bilder,
  nicht die Oberfläche.
- CORS: Bei öffentlicher Galerie tragen `/api/v1/*` und `/media/*` für nicht angemeldete Anfragen
  `Access-Control-Allow-Origin: *`, damit auch Browser-Anwendungen (z. B. die HTML-Fassung von abgen)
  suchen und Bilder laden können. Ohne Anmeldedaten (`*` schließt Cookies aus); eine private Galerie
  und angemeldete Sitzungen bekommen keine Freigabe.

## Endpunkte

### `GET /api/v1/images`

| Parameter  | Bedeutung |
|------------|-----------|
| `q`        | Suche in Beschreibung, Schlagworten und Stil, ohne Groß-/Kleinschreibung (auch Umlaute), höchstens 100 Zeichen; `%` und `_` gelten wörtlich |
| `tags`     | kommagetrennte Schlagworte, alle müssen zutreffen (höchstens 10 à 50 Zeichen) |
| `style`    | Stil, exakt (ohne Groß-/Kleinschreibung) |
| `page`     | Seite ab 1 (Standard 1) |
| `per_page` | 1–60 (Standard 24; größere Werte werden auf 60 begrenzt) |

```json
{
  "items": [{
    "id": 123,
    "description": "Ein Apfel auf einem Tisch",
    "tags": ["apfel", "obst"],
    "style": "aquarell",
    "width": 1200, "height": 900,
    "thumbnail_url": "/media/thumbnails/Apfel_f807ab63.webp",
    "display_url": "/media/display/Apfel_f807ab63.webp",
    "license": "KI-generiert, CC0 1.0 (gemeinfrei), Namensnennung nicht erforderlich"
  }],
  "page": 1, "per_page": 24, "total": 311, "total_pages": 13
}
```

- Sortierung: neueste zuerst (`id` absteigend), stabil über Seiten hinweg.
- Nicht freigegebene Bilder (`reviewed = false`) erscheinen nie.
- `width`/`height` beziehen sich auf die Anzeigeversion; `null`, wenn unbekannt.
- `style` ist `null`, wenn kein Stil gesetzt ist; `tags` sind alphabetisch sortiert.
- Medienpfade sind relativ zur Origin der Galerie.
- `license` ist ein kurzer Hinweis (`GALLERY_LICENSE_NOTE`); die ausführliche Fassung steht unter `/license`.
- Fehler: `400` bei ungültigen oder zu langen Parametern, `401` ohne Berechtigung (private Galerie).

### `GET /api/v1/images/{id}`

Ein Element wie oben, sonst `404` (auch für nicht freigegebene Bilder).

### `GET /api/v1/tags?q=<prefix>`

```json
{ "tags": [{ "name": "apfel", "count": 7 }] }
```

Schlagworte mit der Anzahl freigegebener Bilder, nach Präfix gefiltert (ohne Groß-/Kleinschreibung),
höchstens 50, häufigste zuerst. `q` höchstens 50 Zeichen.

### `GET /media/thumbnails/<datei>` und `GET /media/display/<datei>`

Bild mit korrektem `Content-Type` (`image/webp`, `image/png`, `image/jpeg`, `image/gif`),
`X-Content-Type-Options: nosniff` und `Cache-Control: public, max-age=86400` (private Galerie: `private`).
Erlaubt sind nur einfache Dateinamen ohne Pfadanteile; Pfad-Traversal, unbekannte Endungen,
fremde Dateien und Bilder ohne freigegebenen Datensatz ergeben `404`.
Die früheren Adressen `/static/thumbnails/…` und `/static/display/…` bleiben als Alias gültig.

## Grenzen

Parameterlängen wie oben, höchstens 60 Elemente je Antwort, SQLite-Wartezeit 15 s, Gunicorn-Timeout 30 s.
Antworten werden nicht umgeleitet. Abrufende Clients sollten selbst Zeit- und Größenlimits setzen
(die Tafel: 6 s, Größenbegrenzung, keine Redirects).

Automatische Tests: `tests/test_api.py` (inklusive Negativfälle).
