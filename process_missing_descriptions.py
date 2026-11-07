import os
import time
from tqdm import tqdm
from app import create_app
from extensions import db
from models import Image, Tag
app = create_app()
from ai_manager import AIManager

def process_images():
    # Initialize AI Manager
    ai_manager = AIManager()
    per_image_delay = float(os.environ.get("GEMINI_IMAGE_DELAY", "0.5"))
    
    # Check if Gemini client is available
    if not ai_manager.client:
        print("Error: Gemini client could not be initialized. Please verify key3.json and Google credentials.")
        return

    with app.app_context():
        # Query images with missing or empty description
        # Note: SQLite might store empty strings or NULLs
        images_to_process = Image.query.filter((Image.description == None) | (Image.description == '')).all()
        
        total_images = len(images_to_process)
        print(f"Found {total_images} images without description.")
        
        if total_images == 0:
            print("Nothing to do.")
            return

        print("Starting batch processing...")
        
        success_count = 0
        error_count = 0
        
        # Use tqdm for progress bar
        for img in tqdm(images_to_process, desc="Processing Images", unit="img"):
            # OPTIMIZATION: Use Thumbnail (approx 100x cheaper)
            thumbnail_path = os.path.join(app.config['THUMBNAIL_FOLDER'], img.webp_filename)
            display_path = os.path.join(app.config['DISPLAY_FOLDER'], img.webp_filename)
            original_path = os.path.join(app.config['UPLOAD_FOLDER'], img.filename)
            
            image_path = original_path
            if os.path.exists(thumbnail_path):
                image_path = thumbnail_path
            elif os.path.exists(display_path):
                image_path = display_path
            
            if not os.path.exists(image_path):
                # tqdm.write allows printing without breaking the progress bar
                tqdm.write(f"Warning: File not found for image ID {img.id}: {img.filename}")
                error_count += 1
                continue
                
            try:
                result = ai_manager.analyze_image(image_path)
                
                if result:
                    # Update Description
                    img.description = result.get('description', '')[:200]
                    
                    # Add Tags
                    new_tags = result.get('tags', [])
                    for t_name in new_tags:
                        t_name_lower = t_name.strip().lower()
                        # Check if tag exists
                        tag = Tag.query.filter_by(name=t_name_lower).first()
                        if not tag:
                            tag = Tag(name=t_name_lower)
                            db.session.add(tag)
                        
                        if tag not in img.tags:
                            img.tags.append(tag)
                    
                    # Set tool to 'gemini' as Gemini was used
                    if not img.ai_tool:
                         img.ai_tool = 'gemini'

                    # Optimization: Commit in chunks? For now, commit every image to be safe against crashes
                    # Or maybe commit every 10? SQLite handles transactions well.
                    # Let's verify if we need to flush.
                    # db.session.commit() -> Moving commit outside loop or batching it is faster.
                    # Let's stick to batch commit or end commit for speed, but intermediate for safety.
                    
                    success_count += 1
                else:
                    tqdm.write(f"Failed to analyze image ID {img.id}: {img.filename}")
                    error_count += 1
                    
            except Exception as e:
                tqdm.write(f"Error processing image ID {img.id}: {e}")
                error_count += 1

            # Commit every 10 images to save progress
            if success_count % 10 == 0:
                db.session.commit()

            if per_image_delay > 0:
                time.sleep(per_image_delay)

        # Final commit
        db.session.commit()
        
        print("\nProcessing complete.")
        print(f"Successfully processed: {success_count}")
        print(f"Errors/Skipped: {error_count}")

if __name__ == "__main__":
    process_images()
