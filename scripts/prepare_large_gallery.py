import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import text


def main():
    parser = argparse.ArgumentParser(
        description="Bereitet eine Bildergalerie auf große Bildbestände vor."
    )
    parser.add_argument(
        "--create-indexes",
        action="store_true",
        help="Legt zusätzliche Datenbank-Indizes an.",
    )
    parser.add_argument(
        "--backfill-derivatives",
        action="store_true",
        help="Erzeugt fehlende Thumbnail- und Display-Dateien.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Optionales Limit für die Anzahl zu verarbeitender Bilder bei Backfill.",
    )
    args = parser.parse_args()

    if not args.create_indexes and not args.backfill_derivatives:
        parser.error("Bitte mindestens --create-indexes oder --backfill-derivatives angeben.")

    project_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(project_root))

    from app import create_app
    from extensions import db
    from models import Image
    from utils import create_display_image, create_thumbnail

    app = create_app()
    with app.app_context():
        if args.create_indexes:
            statements = [
                "CREATE INDEX IF NOT EXISTS ix_image_tags_image_tag ON image_tags (image_id, tag_id)",
                "CREATE INDEX IF NOT EXISTS ix_image_tags_tag_image ON image_tags (tag_id, image_id)",
                "CREATE INDEX IF NOT EXISTS ix_image_filename_id ON image (filename, id)",
                "CREATE INDEX IF NOT EXISTS ix_image_reviewed_id ON image (reviewed, id)",
            ]
            for statement in statements:
                db.session.execute(text(statement))
            db.session.commit()
            print(f"Indizes angelegt/gesichert: {len(statements)}")

        if args.backfill_derivatives:
            query = Image.query.order_by(Image.id.asc())
            if args.limit > 0:
                query = query.limit(args.limit)

            processed = 0
            created = 0
            missing_originals = 0
            for image in query:
                processed += 1
                source_path = os.path.join(app.config['UPLOAD_FOLDER'], image.filename)
                if not os.path.exists(source_path):
                    missing_originals += 1
                    continue

                thumb_path = os.path.join(app.config['THUMBNAIL_FOLDER'], image.webp_filename)
                display_path = os.path.join(app.config['DISPLAY_FOLDER'], image.webp_filename)

                if not os.path.exists(thumb_path):
                    create_thumbnail(image.filename)
                    created += 1
                if not os.path.exists(display_path):
                    create_display_image(image.filename)
                    created += 1

            print(
                f"Backfill abgeschlossen. Bilder geprüft: {processed}, Dateien erzeugt: {created}, "
                f"fehlende Originale: {missing_originals}"
            )


if __name__ == "__main__":
    main()
