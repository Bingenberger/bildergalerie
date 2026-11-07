import sqlite3
import os

DB_PATH = 'instance/gallery.db'

def migrate_db():
    if not os.path.exists(DB_PATH):
        print(f"Database not found at {DB_PATH}")
        return

    print(f"Connecting to database at {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Check if column exists
    cursor.execute("PRAGMA table_info(image)")
    columns = [info[1] for info in cursor.fetchall()]
    
    if 'description' not in columns:
        print("Column 'description' not found. Adding it...")
        try:
            cursor.execute("ALTER TABLE image ADD COLUMN description TEXT")
            conn.commit()
            print("Successfully added 'description' column.")
        except Exception as e:
            print(f"Error adding column: {e}")
    else:
        print("Column 'description' already exists.")

    conn.close()

if __name__ == "__main__":
    migrate_db()
