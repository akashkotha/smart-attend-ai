"""Create safe, repeatable PBL demo records. Run automatically by START_SMARTATTEND.bat."""
from app import create_app
from app.database import get_db

app = create_app()
subjects = [("CSE401", "Health Care Analysis"), ("CSE402", "Predictive Analysis"), ("CSE403", "Business Intelligence")]
students = [("SITCSE23001", "Akash"), ("SITCSE23002", "Hardik"), ("SITCSE23003", "Arya")]
with app.app_context():
    db = get_db()
    for code, name in subjects:
        db.execute("INSERT OR IGNORE INTO subjects (code,name,department,semester,section) VALUES (?,?,?,?,?)", (code, name, "CSE", "8", "A"))
    for roll, name in students:
        db.execute("INSERT OR IGNORE INTO students (roll_number,name,department,semester,section) VALUES (?,?,?,?,?)", (roll, name, "CSE", "8", "A"))
    db.commit()
print("Demo data is ready: 3 subjects and 3 students.")
