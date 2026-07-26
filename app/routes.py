import csv
import io
import json
import shutil
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path

import cv2
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for, Response, send_file
from werkzeug.security import check_password_hash

from .database import get_db
from .vision import capture_samples, detector, find_faces, model_available, train_model

bp = Blueprint("main", __name__)

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("main.login"))
        return view(*args, **kwargs)
    return wrapped

def model_path(): return str(Path(current_app.config["MODEL_DIR"]) / "lbph_model.yml")

@bp.route("/")
def home(): return redirect(url_for("main.dashboard" if session.get("admin_id") else "main.login"))

@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        admin = get_db().execute("SELECT * FROM admins WHERE username=?", (request.form.get("username", ""),)).fetchone()
        if admin and check_password_hash(admin["password_hash"], request.form.get("password", "")):
            session.clear(); session["admin_id"] = admin["id"]; session["username"] = admin["username"]
            return redirect(url_for("main.dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")

@bp.route("/logout")
def logout():
    session.clear(); flash("You have been signed out.", "success")
    return redirect(url_for("main.login"))

@bp.route("/students/<int:student_id>/avatar")
@login_required
def student_avatar(student_id):
    folder = Path(current_app.config["DATASET_DIR"]) / str(student_id)
    if folder.exists():
        samples = sorted(list(folder.glob("*.jpg")))
        if samples:
            try:
                return Response(samples[0].read_bytes(), mimetype="image/jpeg")
            except Exception:
                pass
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64" fill="none">
        <rect width="64" height="64" rx="32" fill="#CBD5E1"/>
        <circle cx="32" cy="24" r="12" fill="#64748B"/>
        <path d="M12 52C12 43.1634 20.9543 36 32 36C43.0457 36 52 43.1634 52 52" fill="#64748B"/>
    </svg>"""
    return Response(svg, mimetype="image/svg+xml")

@bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    stats = {
        "students": db.execute("SELECT COUNT(*) FROM students WHERE active=1").fetchone()[0],
        "today": db.execute("SELECT COUNT(*) FROM attendance WHERE attendance_date=?", (date.today().isoformat(),)).fetchone()[0],
        "subjects": db.execute("SELECT COUNT(*) FROM subjects WHERE active=1").fetchone()[0],
        "model_ready": model_available(model_path()),
    }
    recent = db.execute("SELECT a.*,s.name,s.roll_number,COALESCE(sub.code,'General') subject FROM attendance a JOIN students s ON s.id=a.student_id LEFT JOIN subjects sub ON sub.id=a.subject_id ORDER BY a.marked_at DESC LIMIT 8").fetchall()
    
    # Generate 7-day attendance trend data for Chart.js
    daily_labels, daily_counts = [], []
    today_dt = date.today()
    for i in range(6, -1, -1):
        day_str = (today_dt - timedelta(days=i)).isoformat()
        count = db.execute("SELECT COUNT(*) FROM attendance WHERE attendance_date=?", (day_str,)).fetchone()[0]
        daily_labels.append(day_str[5:]) # MM-DD
        daily_counts.append(count)
        
    # Subject breakdown for Chart.js
    subj_data = db.execute("""SELECT COALESCE(sub.code,'General') subject, COUNT(a.id) cnt 
                              FROM attendance a 
                              LEFT JOIN subjects sub ON sub.id=a.subject_id 
                              GROUP BY subject ORDER BY cnt DESC LIMIT 5""").fetchall()
    subj_labels = [row["subject"] for row in subj_data]
    subj_counts = [row["cnt"] for row in subj_data]
    
    chart_data = {
        "daily_labels": daily_labels,
        "daily_counts": daily_counts,
        "subj_labels": subj_labels if subj_labels else ["No Records"],
        "subj_counts": subj_counts if subj_counts else [0]
    }
    
    return render_template("dashboard.html", stats=stats, recent=recent, chart_data=json.dumps(chart_data))

@bp.route("/students", methods=["GET", "POST"])
@login_required
def students():
    db = get_db()
    if request.method == "POST":
        fields = [request.form.get(k, "").strip() for k in ("roll_number", "name", "department", "semester", "section")]
        if not all(fields): flash("Every student field is required.", "danger")
        else:
            try:
                db.execute("INSERT INTO students (roll_number,name,department,semester,section) VALUES (?,?,?,?,?)", fields); db.commit()
                flash("Student added. Capture face samples before training.", "success")
            except Exception:
                flash("Roll number must be unique.", "danger")
        return redirect(url_for("main.students"))
    return render_template("students.html", students=db.execute("SELECT * FROM students ORDER BY roll_number").fetchall())

@bp.post("/students/<int:student_id>/delete")
@login_required
def delete_student(student_id):
    db = get_db(); student = db.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    if student:
        db.execute("DELETE FROM students WHERE id=?", (student_id,)); db.commit()
        shutil.rmtree(Path(current_app.config["DATASET_DIR"]) / str(student_id), ignore_errors=True)
        flash("Student, attendance records, and local biometric samples were deleted.", "success")
    return redirect(url_for("main.students"))

@bp.route("/subjects", methods=["GET", "POST"])
@login_required
def subjects():
    db = get_db()
    if request.method == "POST":
        vals = [request.form.get(k, "").strip() for k in ("code", "name", "department", "semester", "section")]
        if not vals[0] or not vals[1]: flash("Subject code and name are required.", "danger")
        else:
            try: db.execute("INSERT INTO subjects (code,name,department,semester,section) VALUES (?,?,?,?,?)", vals); db.commit(); flash("Subject added.", "success")
            except Exception: flash("Subject code must be unique.", "danger")
        return redirect(url_for("main.subjects"))
    return render_template("subjects.html", subjects=db.execute("SELECT * FROM subjects WHERE active=1 ORDER BY code").fetchall())

@bp.post("/subjects/<int:subject_id>/delete")
@login_required
def delete_subject(subject_id):
    get_db().execute("UPDATE subjects SET active=0 WHERE id=?", (subject_id,)); get_db().commit(); flash("Subject archived.", "success")
    return redirect(url_for("main.subjects"))

@bp.route("/dataset")
@login_required
def dataset():
    students = get_db().execute("SELECT s.*, (SELECT COUNT(*) FROM attendance a WHERE a.student_id=s.id) attendance_count FROM students s WHERE active=1 ORDER BY roll_number").fetchall()
    counts = {p.name: len(list(p.glob("*.jpg"))) for p in Path(current_app.config["DATASET_DIR"]).glob("*") if p.is_dir()}
    return render_template("dataset.html", students=students, counts=counts, model_ready=model_available(model_path()))

@bp.post("/dataset/<int:student_id>/capture")
@login_required
def capture(student_id):
    student = get_db().execute("SELECT * FROM students WHERE id=? AND active=1", (student_id,)).fetchone()
    if not student: flash("Student not found.", "danger"); return redirect(url_for("main.dataset"))
    try:
        folder = Path(current_app.config["DATASET_DIR"]) / str(student_id)
        count = capture_samples(current_app.config["CAMERA_INDEX"], folder, current_app.config["SAMPLES_PER_STUDENT"])
        flash(f"Captured {count} samples for {student['name']}. Train the model after all students are captured.", "success")
    except Exception as exc: flash(str(exc), "danger")
    return redirect(url_for("main.dataset"))

@bp.post("/train")
@login_required
def train():
    try:
        samples, people = train_model(current_app.config["DATASET_DIR"], model_path())
        db=get_db(); db.execute("INSERT OR REPLACE INTO model_metadata (id,trained_at,sample_count,student_count,threshold) VALUES (1,?,?,?,?)", (datetime.now().isoformat(timespec="seconds"), samples, people, current_app.config["RECOGNITION_THRESHOLD"])); db.commit()
        flash(f"Model trained successfully with {samples} samples from {people} student(s).", "success")
    except Exception as exc: flash(str(exc), "danger")
    return redirect(url_for("main.dataset"))

@bp.route("/attendance")
@login_required
def attendance():
    db=get_db(); subjects=db.execute("SELECT * FROM subjects WHERE active=1 ORDER BY code").fetchall()
    return render_template("attendance.html", subjects=subjects, model_ready=model_available(model_path()), threshold=current_app.config["RECOGNITION_THRESHOLD"])

@bp.post("/attendance/mark")
@login_required
def mark_attendance():
    if not model_available(model_path()):
        flash("Train a model before starting live attendance.", "danger")
        return redirect(url_for("main.attendance"))
    db, today = get_db(), date.today().isoformat()
    subject_id = request.form.get("subject_id") or None
    threshold = float(current_app.config["RECOGNITION_THRESHOLD"])
    
    students_db = db.execute("SELECT id, name FROM students WHERE active=1").fetchall()
    student_names = {s["id"]: s["name"] for s in students_db}
    
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(model_path())
    cap = cv2.VideoCapture(current_app.config["CAMERA_INDEX"])
    if not cap.isOpened():
        flash("Camera unavailable. Check permissions and CAMERA_INDEX.", "danger")
        return redirect(url_for("main.attendance"))
        
    cascade, seen, marked = detector(), set(), []
    window_name = "SmartAttend AI - Live Scanner (Press Q to exit)"
    
    try:
        cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)
        for _ in range(120): # scan for ~120 frames (~4 seconds)
            ok, frame = cap.read()
            if not ok: continue
            gray, faces = find_faces(frame, cascade)
            display_frame = frame.copy()
            
            for x, y, w, h in faces:
                crop = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
                label, distance = recognizer.predict(crop)
                distance = float(distance)
                
                if distance <= threshold and label in student_names:
                    seen.add((label, distance))
                    name = student_names[label]
                    text = f"{name} (Dist: {distance:.1f})"
                    color = (0, 255, 0)
                else:
                    text = f"Searching... (Dist: {distance:.1f})"
                    color = (0, 165, 255)
                    
                cv2.rectangle(display_frame, (x, y), (x+w, y+h), color, 2)
                cv2.putText(display_frame, text, (x, max(y-10, 25)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            cv2.putText(display_frame, f"Scanning (Threshold <= {threshold:.0f}) | Press Q to close", (15, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow(window_name, display_frame)
            if cv2.waitKey(30) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
    for student_id, distance in seen:
        student = db.execute("SELECT * FROM students WHERE id=? AND active=1", (student_id,)).fetchone()
        if not student: continue
        try:
            db.execute("INSERT INTO attendance (student_id,subject_id,subject_key,attendance_date,confidence) VALUES (?,?,?,?,?)",
                       (student_id, subject_id, int(subject_id or 0), today, distance))
            marked.append(student["name"])
        except Exception:
            pass
            
    db.commit()
    flash(("Marked present: " + ", ".join(marked)) if marked else "No enrolled face was recognized. Improve lighting, face the camera, or review the threshold.", "success" if marked else "warning")
    return redirect(url_for("main.attendance"))

@bp.route("/records")
@login_required
def records():
    db = get_db()
    q = """SELECT a.*,s.name,s.roll_number,s.department,s.semester,s.section,COALESCE(sub.code,'General') subject 
           FROM attendance a 
           JOIN students s ON s.id=a.student_id 
           LEFT JOIN subjects sub ON sub.id=a.subject_id 
           WHERE 1=1"""
    args = []
    
    if request.args.get("start_date"):
        q += " AND a.attendance_date >= ?"
        args.append(request.args["start_date"])
    if request.args.get("end_date"):
        q += " AND a.attendance_date <= ?"
        args.append(request.args["end_date"])
    if request.args.get("subject_id"):
        q += " AND a.subject_id = ?"
        args.append(request.args["subject_id"])
    if request.args.get("department"):
        q += " AND s.department = ?"
        args.append(request.args["department"])
    if request.args.get("section"):
        q += " AND s.section = ?"
        args.append(request.args["section"])
    if request.args.get("roll"):
        q += " AND s.roll_number = ?"
        args.append(request.args["roll"])
        
    q += " ORDER BY a.attendance_date DESC, a.marked_at DESC"
    records_list = db.execute(q, args).fetchall()
    subjects_list = db.execute("SELECT * FROM subjects WHERE active=1 ORDER BY code").fetchall()
    return render_template("records.html", records=records_list, subjects=subjects_list)

@bp.post("/records/<int:record_id>/delete")
@login_required
def delete_record(record_id):
    db=get_db(); db.execute("DELETE FROM attendance WHERE id=?", (record_id,)); db.commit(); flash("Attendance record deleted.", "success")
    return redirect(url_for("main.records"))

@bp.route("/reports/csv")
@login_required
def csv_report():
    db = get_db()
    q = """SELECT s.roll_number,s.name,s.department,s.semester,s.section,COALESCE(sub.code,'General') subject,a.attendance_date,a.marked_at,ROUND(a.confidence,2) confidence 
           FROM attendance a 
           JOIN students s ON s.id=a.student_id 
           LEFT JOIN subjects sub ON sub.id=a.subject_id 
           WHERE 1=1"""
    args = []
    
    if request.args.get("start_date"):
        q += " AND a.attendance_date >= ?"
        args.append(request.args["start_date"])
    if request.args.get("end_date"):
        q += " AND a.attendance_date <= ?"
        args.append(request.args["end_date"])
    if request.args.get("subject_id"):
        q += " AND a.subject_id = ?"
        args.append(request.args["subject_id"])
        
    q += " ORDER BY a.attendance_date DESC, s.roll_number"
    rows = db.execute(q, args).fetchall()
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Roll Number","Student","Department","Semester","Section","Subject","Date","Marked At","LBPH Distance"])
    writer.writerows([tuple(row) for row in rows])
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition":"attachment; filename=smartattend_attendance.csv"})

@bp.route("/reports")
@login_required
def reports():
    db = get_db()
    total_dates = db.execute("SELECT COUNT(DISTINCT attendance_date) FROM attendance").fetchone()[0] or 1
    summary = db.execute("""SELECT s.roll_number,s.name,s.department,s.section,COUNT(a.id) present_days, 
                             ROUND(100.0*COUNT(a.id)/MAX(1,(SELECT COUNT(DISTINCT attendance_date) FROM attendance)),1) percentage 
                             FROM students s 
                             LEFT JOIN attendance a ON a.student_id=s.id 
                             WHERE s.active=1 
                             GROUP BY s.id 
                             ORDER BY s.roll_number""").fetchall()
                             
    defaulters_count = sum(1 for r in summary if r["percentage"] < 75.0)
    total_students = len(summary)
    
    return render_template("reports.html", summary=summary, total_dates=total_dates, defaulters_count=defaulters_count, total_students=total_students)

@bp.route("/settings", methods=["GET","POST"])
@login_required
def settings():
    if request.method=="POST":
        try:
            threshold=float(request.form["threshold"])
            if not 20 <= threshold <= 120: raise ValueError
            current_app.config["RECOGNITION_THRESHOLD"]=threshold
            db=get_db(); db.execute("INSERT OR REPLACE INTO model_metadata (id,threshold) VALUES (1,?)",(threshold,)); db.commit(); flash("Threshold updated for this running session. Save it in config.py for permanence.","success")
        except ValueError: flash("Threshold must be a number from 20 to 120.","danger")
        return redirect(url_for("main.settings"))
    meta=get_db().execute("SELECT * FROM model_metadata WHERE id=1").fetchone()
    return render_template("settings.html", threshold=current_app.config["RECOGNITION_THRESHOLD"], meta=meta)
