import sqlite3
from pathlib import Path
from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS admins (
 id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS students (
 id INTEGER PRIMARY KEY, roll_number TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 department TEXT NOT NULL, semester TEXT NOT NULL, section TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS subjects (
 id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
 department TEXT, semester TEXT, section TEXT, active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS attendance (
 id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
 subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
 subject_key INTEGER NOT NULL DEFAULT 0,
 attendance_date TEXT NOT NULL, marked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 confidence REAL NOT NULL, source TEXT NOT NULL DEFAULT 'webcam',
 UNIQUE(student_id, subject_key, attendance_date)
);
CREATE TABLE IF NOT EXISTS model_metadata (
 id INTEGER PRIMARY KEY CHECK (id=1), trained_at TEXT, sample_count INTEGER DEFAULT 0,
 student_count INTEGER DEFAULT 0, threshold REAL DEFAULT 55
);
"""

def get_db():
    if "db" not in g:
        Path(current_app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def close_db(_=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db(app):
    Path(app.config["DATASET_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["MODEL_DIR"]).mkdir(parents=True, exist_ok=True)
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        admin = db.execute("SELECT id FROM admins WHERE username=?", (app.config["ADMIN_USERNAME"],)).fetchone()
        if not admin:
            db.execute("INSERT INTO admins (username,password_hash) VALUES (?,?)", (app.config["ADMIN_USERNAME"], generate_password_hash(app.config["ADMIN_PASSWORD"])))
        db.commit()
    app.teardown_appcontext(close_db)
