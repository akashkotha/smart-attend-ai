import tempfile
from pathlib import Path
from app import create_app

def build_app():
    tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    root = Path(tmp.name)
    app = create_app({"TESTING": True, "SECRET_KEY": "test", "DATABASE": str(root / "test.db"), "DATASET_DIR": str(root / "dataset"), "MODEL_DIR": str(root / "models")})
    return app, tmp

def login(client):
    return client.post("/login", data={"username":"admin", "password":"SmartAttend@2026"}, follow_redirects=True)

def test_login_and_student_lifecycle():
    app, tmp = build_app()
    try:
        with app.test_client() as client:
            assert login(client).status_code == 200
            response = client.post("/students", data={"roll_number":"CSE001","name":"Demo Student","department":"CSE","semester":"8","section":"A"}, follow_redirects=True)
            assert b"Student added" in response.data
            assert b"Demo Student" in client.get("/students").data
    finally: tmp.cleanup()

def test_protected_route_redirects_to_login():
    app, tmp = build_app()
    try:
        with app.test_client() as client:
            assert client.get("/dashboard").status_code == 302
    finally: tmp.cleanup()

def test_duplicate_attendance_constraint():
    app, tmp = build_app()
    try:
        with app.app_context():
            from app.database import get_db
            db=get_db(); db.execute("INSERT INTO students (roll_number,name,department,semester,section) VALUES ('CSE001','Demo','CSE','8','A')"); sid=db.execute("SELECT id FROM students").fetchone()[0]
            db.execute("INSERT INTO attendance (student_id,attendance_date,confidence) VALUES (?, '2026-07-23', 40)",(sid,)); db.commit()
            try: db.execute("INSERT INTO attendance (student_id,attendance_date,confidence) VALUES (?, '2026-07-23', 40)",(sid,)); db.commit(); assert False
            except Exception: db.rollback()
    finally: tmp.cleanup()
