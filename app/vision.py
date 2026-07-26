from datetime import datetime
from pathlib import Path
import cv2
import numpy as np

def get_cascade_path():
    candidates = [
        Path(__file__).parent / "haarcascade_frontalface_default.xml",
        Path(__file__).parent.parent / "data" / "haarcascade_frontalface_default.xml",
        Path(getattr(cv2.data, "haarcascades", "")) / "haarcascade_frontalface_default.xml",
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return getattr(cv2.data, "haarcascades", "") + "haarcascade_frontalface_default.xml"

def detector():
    cascade_path = get_cascade_path()
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        raise RuntimeError("OpenCV Haar cascade could not be loaded.")
    return cascade

def find_faces(frame, cascade):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(60, 60))
    return gray, faces

def capture_samples(camera_index, output_dir, target_count=40):
    output_dir = Path(output_dir); output_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError("Camera unavailable. Check webcam permissions and CAMERA_INDEX.")
    cascade, count = detector(), 0
    window_name = "SmartAttend AI - Capturing Face Samples"
    try:
        cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)
        while count < target_count:
            ok, frame = cap.read()
            if not ok: break
            gray, faces = find_faces(frame, cascade)
            display_frame = frame.copy()
            for x, y, w, h in faces[:1]:
                crop = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
                cv2.imwrite(str(output_dir / f"sample_{count+1:03d}.jpg"), crop)
                count += 1
                cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(display_frame, f"Captured {count}/{target_count}", (x, max(y-10, 25)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                if count >= target_count: break
            
            cv2.putText(display_frame, f"Samples: {count}/{target_count} - Press Q to stop early", (15, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow(window_name, display_frame)
            if cv2.waitKey(40) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
    if not count:
        raise RuntimeError("No face detected. Face the camera in good, even lighting and try again.")
    return count

def train_model(dataset_root, model_path):
    labels, images = [], []
    for child in Path(dataset_root).iterdir():
        if not child.is_dir() or not child.name.isdigit(): continue
        for image_path in child.glob("*.jpg"):
            image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
            if image is not None:
                images.append(image); labels.append(int(child.name))
    if len(set(labels)) < 1 or len(images) < 2:
        raise RuntimeError("At least two captured samples are required before training.")
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(images, np.array(labels))
    Path(model_path).parent.mkdir(parents=True, exist_ok=True)
    recognizer.write(str(model_path))
    return len(images), len(set(labels))

def model_available(model_path): return Path(model_path).exists()
