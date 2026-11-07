import sqlite3
import os

def insert_test():
    try:
        conn = sqlite3.connect('instance/gallery.db')
        cursor = conn.cursor()
        print("Inserting test image...")
        cursor.execute("INSERT INTO image (filename, reviewed) VALUES ('deleteme.png', 1);")
        conn.commit()
        
        cursor.execute("SELECT id FROM image WHERE filename='deleteme.png';")
        row = cursor.fetchone()
        if row:
            print(f"Test image ID: {row[0]}")
        
        conn.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    insert_test()
