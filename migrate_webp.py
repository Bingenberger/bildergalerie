from app import create_app
from extensions import db
from models import Image
from utils import create_thumbnail, create_display_image
app = create_app()
import os

def migrate():
    with app.app_context():
        images = Image.query.all()
        print(f"Found {len(images)} images. Starting migration...")
        
        count = 0
        for img in images:
            # Check/Create Thumbnail
            thumb_path = os.path.join(app.config['THUMBNAIL_FOLDER'], os.path.splitext(img.filename)[0] + '.webp')
            if not os.path.exists(thumb_path):
                print(f"Generating WebP thumbnail for {img.filename}...")
                create_thumbnail(img.filename)
            
            # Check/Create Display Image
            display_path = os.path.join(app.config['DISPLAY_FOLDER'], os.path.splitext(img.filename)[0] + '.webp')
            if not os.path.exists(display_path):
                print(f"Generating WebP display image for {img.filename}...")
                create_display_image(img.filename)
                
            count += 1
            if count % 10 == 0:
                print(f"Processed {count}/{len(images)} images...")
                
        print("Migration completed.")

if __name__ == "__main__":
    migrate()
