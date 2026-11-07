import argparse
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Ergänzt fehlende Dateinamen-Tags für bereits importierte Bilder."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Schreibt die Änderungen in die Datenbank. Ohne diesen Schalter nur Vorschau.",
    )
    parser.add_argument(
        "--only-empty",
        action="store_true",
        help="Ergänzt nur Bilder, die aktuell gar keine Tags haben.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(project_root))

    from app import create_app
    from extensions import db
    from models import Image, Tag
    from utils import cleanup_orphaned_tags, extract_tag_from_filename

    app = create_app()
    with app.app_context():
        images = Image.query.order_by(Image.id.asc()).all()
        affected = []

        for image in images:
            derived_tag_name = extract_tag_from_filename(image.filename)
            if not derived_tag_name:
                continue

            current_tag_names = {tag.name for tag in image.tags}
            if args.only_empty and current_tag_names:
                continue

            if derived_tag_name in current_tag_names:
                continue

            affected.append((image.id, image.filename, derived_tag_name))

            if args.apply:
                tag = Tag.query.filter_by(name=derived_tag_name).first()
                if not tag:
                    tag = Tag(name=derived_tag_name)
                    db.session.add(tag)
                image.tags.append(tag)

        if args.apply:
            db.session.commit()
            cleanup_orphaned_tags()
            print(f"Dateinamen-Tags ergänzt: {len(affected)}")
        else:
            print(f"Vorschau: {len(affected)} Bilder würden ergänzt.")
            for image_id, filename, tag_name in affected[:30]:
                print(f"- Bild {image_id}: {filename} -> {tag_name}")
            if len(affected) > 30:
                print(f"... und {len(affected) - 30} weitere")


if __name__ == "__main__":
    main()
