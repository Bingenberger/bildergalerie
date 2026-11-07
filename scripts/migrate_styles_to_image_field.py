import argparse
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(
        description="Migriert Stil-Tags in das neue Bildfeld 'style'."
    )
    parser.add_argument(
        "--delete-style-tags",
        action="store_true",
        help="Entfernt alte Stil-Tags erst nach manueller Prüfung.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(project_root))

    from app import create_app
    from extensions import db
    from models import Image, Tag
    from utils import cleanup_orphaned_tags, extract_style_from_tag_names, is_style_tag, ensure_style_schema

    app = create_app()
    with app.app_context():
        ensure_style_schema()

        migrated_images = 0
        already_had_style = 0
        removable_style_links = 0
        removed_style_links = 0

        images = Image.query.all()
        for image in images:
            style_tags = [tag for tag in image.tags if is_style_tag(tag.name)]
            if not style_tags:
                continue

            removable_style_links += len(style_tags)

            if not image.style:
                image.style = extract_style_from_tag_names([tag.name for tag in style_tags])
                if image.style:
                    migrated_images += 1
            else:
                already_had_style += 1

            if args.delete_style_tags:
                for style_tag in style_tags:
                    image.tags.remove(style_tag)
                    removed_style_links += 1

        db.session.commit()
        if args.delete_style_tags:
            cleanup_orphaned_tags()

        remaining_style_tags = Tag.query.filter(Tag.name.like('%-stil')).count()
        if args.delete_style_tags:
            print(
                f"Stil-Migration mit Bereinigung abgeschlossen. Neu gesetzte Stilwerte: {migrated_images}, "
                f"bereits vorhandene Stilwerte: {already_had_style}, entfernte Stil-Tag-Zuordnungen: {removed_style_links}, "
                f"verbleibende Stil-Tags: {remaining_style_tags}"
            )
        else:
            print(
                f"Stilwerte geschrieben, alte Stil-Tags behalten. Neu gesetzte Stilwerte: {migrated_images}, "
                f"bereits vorhandene Stilwerte: {already_had_style}, potenziell entfernbar: {removable_style_links}, "
                f"verbleibende Stil-Tags: {remaining_style_tags}"
            )


if __name__ == "__main__":
    main()
