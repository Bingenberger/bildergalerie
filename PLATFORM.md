# Betrieb im Container (Schulplattform und Standalone)

## Container-Vertrag

- Image `ghcr.io/bingenberger/bildergalerie:<version>@sha256:…` (Ziel `final`), UID/GID 10001,
  schreibgeschütztes Root-Dateisystem, `/tmp` als tmpfs, keine Capabilities.
- Zwei Volumes: `db` → `/data/db` (SQLite `gallery.db`), `media` → `/data/media`
  (`uploads/` Originale, `display/` Anzeigeversion bis 1920 px, `thumbnails/` bis 400 px, beide WebP).
- Port 8000 im Container; standalone nur auf Host-Loopback (`127.0.0.1:${GALLERY_PORT:-8081}`).
- `/health/live` (Prozess läuft) und `/health/ready` (Schema aktuell, Medienordner beschreibbar).
  Die Readiness hängt nicht von externen Diensten ab.
- Migration als expliziter Job: `python migrate.py` (`--check` nur prüfen). Der Start der App
  schreibt nichts.
- Erstzugang: `python bootstrap.py <name>` auf einem Terminal. Es gibt kein Standardkonto; der
  Erstzugang wird nur angelegt, wenn noch kein Konto existiert.

## Umgebung

| Variable | Bedeutung |
|----------|-----------|
| `BASE_URL` | öffentliche Origin; `https://` schaltet sichere Cookies ein |
| `SECRET_KEY_FILE` | Sitzungsschlüssel (Datei, mindestens 32 Zeichen), Pflicht |
| `GALLERY_PUBLIC` | `true` (Standard): ohne Anmeldung durchsuchbar; `false`: nur Angemeldete bzw. API-Token |
| `GALLERY_API_TOKEN_FILE` | optional; Bearer-Token für die API, wenn die Galerie nicht öffentlich ist |
| `GALLERY_AI_KEY_FILE` | optional; Service-Account-JSON für KI-Metadaten (Gemini/Vertex AI). Ohne Datei aus |
| `GALLERY_LICENSE_NOTE` | kurzer Lizenzhinweis in der API |
| `GALLERY_TRUST_PROXY` | `true` (Standard): genau ein Reverse-Proxy davor (X-Forwarded-*) |
| `MAX_CONTENT_LENGTH_MB` | Upload-Grenze (Standard 20) |

## Sicherheit

- Anmeldung mit Sperre: 5 Fehlversuche je Benutzername, dann 15 Minuten gesperrt; unbekannte Namen
  teilen sich einen Zähler. Passwörter mindestens 12 Zeichen; ein Passwortwechsel beendet alle
  anderen Sitzungen.
- CSRF-Token für alle schreibenden Anfragen, auch für das Abmelden (POST).
- Uploads: Dateisignatur (PNG, JPEG, GIF, WebP) muss zum erkannten Format passen, Pixel- und
  Größenlimit, Dateiname aus bereinigtem Wortstamm plus 12 zufälligen Hex-Zeichen; die Endung folgt
  dem erkannten Format.
- Nicht freigegebene Bilder sehen nur Angemeldete; die API zeigt sie nie.
- Alle Oberflächen-Bibliotheken und Schriften liegen unter `static/vendor` (keine Abrufe fremder Server).
- Sicherheitskopfzeilen: CSP ohne fremde Quellen, `frame-ancestors 'none'`, `nosniff`.
- CORS nur bei öffentlicher Galerie, nur für `/api/v1/*` und `/media/*` und nur anonym (`Access-Control-Allow-Origin: *`, ohne Anmeldedaten).

## Standalone

```sh
head -c 48 /dev/urandom | base64 > session-key && chmod 444 session-key
docker compose build
docker compose run --rm app python migrate.py
docker compose up -d
docker compose exec app python bootstrap.py <name>   # Einmal-Passwort erscheint nur im Terminal
```

Davor ein Reverse-Proxy mit HTTPS auf `127.0.0.1:8081` und `GALLERY_BASE_URL=https://…`.

## Schulplattform

`./install.sh app-setup bildergalerie` ruft `bootstrap.py` im laufenden Container auf. Die Plattform
erzeugt Sitzungsschlüssel und API-Token als Dateien, sichert beide Volumes und setzt die Galerie
als Standard-Bildquelle der Grundschultafel.
