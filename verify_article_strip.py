import os
import sys

# Set env var to skip startup
os.environ['SKIP_THUMBNAIL_CHECK'] = 'true'

# Force unbuffered output
sys.stdout.reconfigure(line_buffering=True)

try:
    from app import app, db, Image
except Exception as e:
    print(f"Import error: {e}")
    sys.exit(1)

client = app.test_client()

try:
    with app.app_context():
        # Clean up styles to avoid filtering issues (if style tags exist, filter applies)
        from app import Tag
        styles = Tag.query.filter(Tag.name.endswith('-stil')).all()
        for s in styles:
            db.session.delete(s)
        db.session.commit()

        # Setup Test Data
        # Image: "Katze_123.jpg"
        # We want to match it with "die Katze", "eine Katze", "Der Katze" (wrong grammar but test case)
        
        fname = 'Katze_Test_Strip.jpg'
        old = Image.query.filter_by(filename=fname).first()
        if old: db.session.delete(old)
        
        img = Image(filename=fname, reviewed=True)
        db.session.add(img)
        db.session.commit()
        
        test_cases = [
            ("Katze", True),
            ("die Katze", True),
            ("Ein Katze", True),
            ("Das Katze", True),
            ("Der Katze", True),
            ("eine Katze", True),
            ("Keine Katze", False) # "Keine" is not in list
        ]
        
        print(f"\n--- Testing Article Stripping ---")
        for term, should_match in test_cases:
            print(f"Testing term: '{term}'...", end=" ")
            rv = client.post('/collect', data={'wordlist': term})
            found = b'Katze_Test_Strip.jpg' in rv.data
            
            if found == should_match:
                print("PASS")
            else:
                print(f"FAIL (Expected {should_match}, got {found})")
        
        # Cleanup
        db.session.delete(img)
        db.session.commit()
        print("\nCleanup done.")

except Exception as e:
    print(f"Error: {e}")
