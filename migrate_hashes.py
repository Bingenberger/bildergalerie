import os
import hashlib
from sqlalchemy import text, inspect
from app import create_app
from extensions import db
from models import Image
app = create_app()

def calculate_file_hash(filepath):
    """Calculates the MD5 hash of a file."""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def migrate_hashes():
    with app.app_context():
        # Check if 'file_hash' column exists
        inspector = inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('image')]
        
        if 'file_hash' not in columns:
            print("Adding file_hash column to image table...")
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE image ADD COLUMN file_hash VARCHAR(32)"))
                conn.commit()
            print("Column added.")
        
        print("Calculating hashes for existing images...")
        images = Image.query.all()
        count = 0
        for img in images:
            if not img.file_hash:
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], img.filename)
                if os.path.exists(filepath):
                    img.file_hash = calculate_file_hash(filepath)
                    count += 1
                else:
                    print(f"File not found for image {img.id}: {img.filename}")
        
        db.session.commit()
        print(f"Migration complete. Updated {count} images.")

if __name__ == "__main__":
    migrate_hashes()
