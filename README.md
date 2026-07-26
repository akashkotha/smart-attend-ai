# SmartAttend AI

**AI-Based Smart Attendance System Using Pattern Recognition**

SmartAttend AI is a local Flask application that uses OpenCV Haar face detection and the LBPH (Local Binary Patterns Histograms) recognizer to record attendance from a webcam. It is designed for an offline B.Tech PBL demonstration.

## Features

- Administrator login and local SQLite database
- Student and subject management
- Consent-aware face-sample capture and deletion
- Offline LBPH model training using OpenCV
- Webcam-based recognition with a configurable acceptance threshold
- Duplicate-safe daily attendance (per student and subject)
- Searchable records, percentage summary, and CSV export

## Quick start (Windows)

1. Install Python 3.10 or newer and tick **Add Python to PATH** during installation.
2. Open PowerShell in this project folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

4. Install packages and start the app:

   ```powershell
   pip install -r requirements.txt
   Copy-Item config.example.py config.py
   python run.py
   ```

5. Open `http://127.0.0.1:5000` and sign in with `admin` / `SmartAttend@2026`. Change these credentials in `config.py` before your demo.

## Demonstration workflow

1. Sign in and add a subject.
2. Add each consenting student.
3. Go to **Dataset & Training** and capture face samples for every student.
4. Train the model.
5. Go to **Live Attendance**, select the subject, and scan the webcam.
6. Review records and download the CSV report.

## Recognition notes

- LBPH reports a *distance*: lower means a closer match. The initial threshold is 55.
- If a known person is rejected, raise the threshold slightly (for example, 60). If unknown people are accepted, lower it (for example, 45).
- Use even frontal lighting, remove masks/sunglasses, and capture samples from small head-angle variations.
- This application runs on the laptop hosting Flask; browser access is local only.

## Privacy and ethics

Use only informed, consenting participants. Do not use this as a surveillance system or make high-stakes decisions from its output. Face samples stay in `data/dataset/` and can be erased by deleting the student in the dashboard. The local database is `data/smartattend.db`.

## Project structure

```
app/                 Flask routes, data model, vision pipeline, templates
data/dataset/        Local face samples (created during use; ignored by Git)
data/models/         Trained LBPH model (created during use; ignored by Git)
docs/                Report, presentation, and consent material
tests/               Automated application tests
```

## Troubleshooting

- **`python` is not recognized:** use `py` instead, or reinstall Python with PATH enabled.
- **Camera unavailable:** close Zoom/Teams/Camera, allow camera permission, then try again. Set `CAMERA_INDEX = 1` in `config.py` for an external camera.
- **`cv2.face` missing:** install `opencv-contrib-python`, not `opencv-python`.
- **No face captured:** use better frontal lighting and move closer to the webcam.

## Submission placeholders

Replace all `[PLACEHOLDER]` details in the report and slides with your institute, department, guide, team, academic year, and screenshots from your completed local demo.
