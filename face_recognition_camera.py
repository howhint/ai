from __future__ import annotations

import argparse
import sys
import time


def main() -> int:
    parser = argparse.ArgumentParser(description="Open the webcam and mark detected faces.")
    parser.add_argument("--face-id", default="unknown_face")
    parser.add_argument("--camera-index", type=int, default=0)
    args = parser.parse_args()

    try:
        import cv2
    except ImportError:
        print("OpenCV is not installed. Run: python -m pip install opencv-python")
        return 2

    camera = cv2.VideoCapture(args.camera_index)
    if not camera.isOpened():
        print("Could not open the webcam.")
        return 1

    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(cascade_path)

    print("Facial recognition camera is on. Press q in the camera window to stop.")
    last_seen = 0.0

    while True:
        ok, frame = camera.read()
        if not ok:
            print("Could not read from the webcam.")
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(70, 70))

        for x, y, w, h in faces:
            last_seen = time.time()
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 220, 120), 2)
            cv2.putText(
                frame,
                "face_id: " + args.face_id,
                (x, max(30, y - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 220, 120),
                2,
            )

        if len(faces) == 0:
            cv2.putText(frame, "Looking for face...", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 180, 255), 2)
        elif time.time() - last_seen < 1:
            cv2.putText(frame, "Face detected", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 220, 120), 2)

        cv2.imshow("Facial recognition - press q to stop", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
