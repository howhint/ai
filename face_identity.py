from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any


APP_DIR = Path(__file__).resolve().parent
STATE_FILE = Path(os.environ.get("FACE_STATE_FILE", APP_DIR / "face_state.json"))
PEOPLE_FILE = Path(os.environ.get("FACE_PEOPLE_FILE", APP_DIR / "known_people.json"))
ENROLL_FILE = Path(os.environ.get("FACE_ENROLL_FILE", APP_DIR / "face_enroll_request.json"))


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _write_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def current_face(max_age_seconds: float = 5.0) -> dict[str, Any] | None:
    state = _read_json(STATE_FILE, {})
    if not state.get("recognition_on"):
        return None
    if time.time() - float(state.get("seen_at", 0)) > max_age_seconds:
        return {"recognition_on": True, "status": "no_face"}

    face_id = str(state.get("face_id", "unknown"))
    people = _read_json(PEOPLE_FILE, {})
    person = people.get(face_id, {}) if face_id != "unknown" else {}
    return {
        "recognition_on": True,
        "status": "known" if person else "unknown",
        "face_id": face_id,
        "name": person.get("name"),
        "fact": person.get("fact"),
        "confidence": state.get("confidence"),
    }


def save_new_person(name: str, fact: str) -> str:
    people = _read_json(PEOPLE_FILE, {})
    next_number = max(
        [int(key.split("_")[-1]) for key in people if key.startswith("person_") and key.split("_")[-1].isdigit()]
        or [0]
    ) + 1
    face_id = f"person_{next_number:04d}"
    people[face_id] = {"name": name.strip(), "fact": fact.strip()}
    _write_json(PEOPLE_FILE, people)
    _write_json(ENROLL_FILE, {"face_id": face_id, "requested_at": time.time()})
    return face_id


def write_face_state(face_id: str, confidence: float | None = None, recognition_on: bool = True) -> None:
    _write_json(
        STATE_FILE,
        {
            "recognition_on": recognition_on,
            "face_id": face_id,
            "confidence": confidence,
            "seen_at": time.time(),
        },
    )


def set_recognition_off() -> None:
    _write_json(STATE_FILE, {"recognition_on": False, "seen_at": time.time()})
