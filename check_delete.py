import sqlite3
import os

def check_delete():
    try:
        conn = sqlite3.connect('instance/gallery.db')
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM image WHERE id=85 OR filename='deleteme.png';")
        row = cursor.fetchone()
        if not row:
            print("Database entry deleted confirmed.")
        else:
            print(f"Database entry STILL EXISTS: {row}")
            
        conn.close()
        
        if not os.path.exists('static/uploads/deleteme.png'):
             print("Upload file deleted confirmed.")
        else:
             print("Upload file STILL EXISTS!")

        if not os.path.exists('static/thumbnails/deleteme.png'):
             print("Thumbnail file deleted confirmed.")
        else:
             print("Thumbnail file STILL EXISTS!")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_delete()
