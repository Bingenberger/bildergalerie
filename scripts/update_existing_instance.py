import argparse
import os
import secrets
import sys
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash


DEFAULT_ADMIN_PASSWORD = "passwort123"


def load_env_lines(env_path):
    if env_path.exists():
        return env_path.read_text(encoding="utf-8").splitlines()
    return []


def upsert_env(lines, key, value):
    prefix = f"{key}="
    for index, line in enumerate(lines):
        if line.startswith(prefix):
            lines[index] = f"{key}={value}"
            return True
    lines.append(f"{key}={value}")
    return False


def write_env(env_path, lines):
    env_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(
        description="Härtet eine bestehende Bildergalerie-Instanz ab."
    )
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Pfad zur .env-Datei relativ zum Projektverzeichnis.",
    )
    parser.add_argument(
        "--admin-username",
        default="admin",
        help="Benutzername des Admin-Kontos.",
    )
    parser.add_argument(
        "--admin-password",
        help="Setzt oder erstellt ein Admin-Passwort.",
    )
    parser.add_argument(
        "--skip-env-update",
        action="store_true",
        help="Lässt die .env-Datei unverändert.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(project_root))

    env_path = project_root / args.env_file
    if not args.skip_env_update:
        lines = load_env_lines(env_path)
        upsert_env(lines, "BOOTSTRAP_ADMIN", "false")

        if not any(line.startswith("SECRET_KEY=") for line in lines):
            upsert_env(lines, "SECRET_KEY", secrets.token_urlsafe(48))

        write_env(env_path, lines)
        print(f".env aktualisiert: {env_path}")

    from app import create_app
    from extensions import db
    from models import User

    app = create_app()
    with app.app_context():
        admin = User.query.filter_by(username=args.admin_username).first()
        if args.admin_password:
            if not admin:
                admin = User(
                    username=args.admin_username,
                    password=generate_password_hash(args.admin_password),
                )
                db.session.add(admin)
                print(f"Admin '{args.admin_username}' wurde erstellt.")
            else:
                admin.password = generate_password_hash(args.admin_password)
                print(f"Passwort für '{args.admin_username}' wurde aktualisiert.")
            db.session.commit()
        elif admin and check_password_hash(admin.password, DEFAULT_ADMIN_PASSWORD):
            print(
                "Warnung: Das Admin-Konto verwendet noch das alte Default-Passwort. "
                "Bitte mit --admin-password ein neues setzen."
            )
        elif not admin:
            print(
                "Hinweis: Kein Admin-Konto gefunden. Lege eines mit --admin-password an."
            )


if __name__ == "__main__":
    main()
