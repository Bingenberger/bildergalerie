from app import create_app
from extensions import db
from models import Image, Tag
from utils import extract_tag_from_filename
app = create_app()
import os

def migrate_tags():
    with app.app_context():
        images = Image.query.all()
        print(f"Found {len(images)} images. Starting tag migration...")
        
        count = 0
        new_tags_count = 0
        
        for img in images:
            count += 1
            # Generate tag from filename
            # Note: stored filename includes the UUID suffix we added on upload
            # e.g. "my_image_a1b2c3d4.jpg" 
            # Our helper extracts "my image" from that.
            
            # HOWEVER for existing images, we must be careful.
            # If the image was uploaded via our app, it has the suffix.
            # If it was manually placed, maybe not.
            # The helper handles "stripping last part if it looks like ID".
            
            tag_name = extract_tag_from_filename(img.filename)
            
            if tag_name:
                # Check if tag exists
                tag = Tag.query.filter_by(name=tag_name).first()
                if not tag:
                    tag = Tag(name=tag_name)
                    db.session.add(tag)
                    db.session.commit() # Commit to get ID and avoid issues if used again in loop? 
                    # Better: add to session, commit later? 
                    # For safety in migration script, commit often or at end.
                    # Dictionary cache for tags would be faster but let's stick to DB queries for simplicity/correctness with existing logic.
                
                # Check if image already has this tag
                if tag not in img.tags:
                    print(f"Adding tag '{tag_name}' to image {img.id} ({img.filename})")
                    img.tags.append(tag)
                    new_tags_count += 1
            
            if count % 50 == 0:
                print(f"Processed {count}/{len(images)} images...")
                db.session.commit() # Commit batch
                
        db.session.commit()
        print(f"Migration completed. Added {new_tags_count} new tag associations.")

if __name__ == "__main__":
    migrate_tags()
