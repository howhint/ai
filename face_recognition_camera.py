from __future__ import annotations

import argparse
import json
from pathlib import Path

from face_identity import ENROLL_FILE, set_recognition_off, write_face_state


DATA_DIR = Path(__file__).resolve().parent / "face_samples"
MODEL_FILE = DATA_DIR / "recognizer.yml"
LABELS_FILE = DATA_DIR / "labels.json"


def train(cv2) -> tuple[object | None, dict[int, str]]:
    samples, labels, label_names = [], [], {}
    if not hasattr(cv2, "face"):
        return None, {}
    for number, person_dir in enumerate(sorted(path for path in DATA_DIR.glob("person_*") if path.is_dir())):
        label_names[number] = person_dir.name
        for image_path in person_dir.glob("*.png"):
            image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
            if image is not None:
                samples.append(image)
                labels.append(number)
    if not samples:
        return None, {}
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(samples, __import__("numpy").array(labels))
    recognizer.write(str(MODEL_FILE))
    LABELS_FILE.write_text(json.dumps(label_names), encoding="utf-8")
    return recognizer, label_names


def main() -> int:
    parser = argparse.ArgumentParser(description="Recognize and enroll faces using the laptop webcam.")
    parser.add_argument("--camera-index", type=int, default=0)
    args = parser.parse_args()
    try:
        import cv2
    except ImportError:
        print("Install the laptop requirements first.")
        return 2

    DATA_DIR.mkdir(exist_ok=True)
    recognizer, labels = train(cv2)
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    camera = cv2.VideoCapture(args.camera_index)
    if not camera.isOpened():
        return 1
    enroll_id, enroll_count = None, 0
    print("Facial recognition is on. Press q to stop.")
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector.detectMultiScale(gray, 1.1, 5, minSize=(70, 70))
            if ENROLL_FILE.exists() and enroll_id is None:
                try:
                    enroll_id = json.loads(ENROLL_FILE.read_text(encoding="utf-8"))["face_id"]
                    ENROLL_FILE.unlink()
                    (DATA_DIR / enroll_id).mkdir(exist_ok=True)
                except (OSError, KeyError, json.JSONDecodeError):
                    enroll_id = None
            for x, y, w, h in faces:
                crop = cv2.resize(gray[y : y + h, x : x + w], (160, 160))
                face_id, confidence = "unknown", None
                if enroll_id:
                    cv2.imwrite(str(DATA_DIR / enroll_id / f"{enroll_count:03d}.png"), crop)
                    enroll_count += 1
                    face_id = enroll_id
                    if enroll_count >= 20:
                        recognizer, labels = train(cv2)
                        enroll_id, enroll_count = None, 0
                elif recognizer is not None:
                    label, distance = recognizer.predict(crop)
                    confidence = round(max(0.0, 100.0 - float(distance)), 1)
                    if distance < 65:
                        face_id = labels.get(label, "unknown")
                write_face_state(face_id, confidence)
                color = (0, 220, 120) if face_id != "unknown" else (0, 180, 255)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                cv2.putText(frame, face_id, (x, max(30, y - 10)), cv2.FONT_HERSHEY_SIMPLEX, .7, color, 2)
            cv2.imshow("Facial recognition - press q to stop", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        set_recognition_off()
        camera.release()
        cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
