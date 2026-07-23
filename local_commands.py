from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


COMMAND_PATTERN = re.compile(r"\[\[COMMAND:([a-zA-Z0-9_-]+)\]\]")
ACTION_PATTERN = re.compile(r"\[\[ACTION:(\{.*?\})\]\]", re.DOTALL)
LOOK_AT_ME_PHRASES = {
    "look at me",
    "/look",
    "/face",
    "turn on facial recognition",
    "start facial recognition",
    "turn on face recognition",
    "start face recognition",
}
MAX_EDIT_BYTES = int(os.environ.get("DESKTOP_ASSISTANT_MAX_EDIT_BYTES", str(1024 * 1024)))


def command_from_user_message(message: str) -> str | None:
    normalized = " ".join(message.lower().strip().split())
    if normalized in LOOK_AT_ME_PHRASES:
        return "look_at_me"
    return None


def action_from_user_message(message: str) -> dict[str, Any] | str | None:
    command = command_from_user_message(message)
    if command:
        return command

    stripped = message.strip()

    if stripped.lower().startswith("/move "):
        parts = split_two_args(stripped[6:])
        if parts:
            return {"name": "move_file", "source": parts[0], "destination": parts[1]}

    if stripped.lower().startswith("/read "):
        return {"name": "read_file", "path": stripped[6:].strip().strip('"')}

    if stripped.lower().startswith("/list "):
        return {"name": "list_directory", "path": stripped[6:].strip().strip('"')}

    if stripped.lower().startswith("/append "):
        parts = split_delimited_args(stripped[8:], 2)
        if parts:
            return {"name": "append_file", "path": parts[0], "text": parts[1]}

    if stripped.lower().startswith("/write "):
        parts = split_delimited_args(stripped[7:], 2)
        if parts:
            return {"name": "write_file", "path": parts[0], "text": parts[1]}

    if stripped.lower().startswith("/replace "):
        parts = split_delimited_args(stripped[9:], 3)
        if parts:
            return {"name": "replace_in_file", "path": parts[0], "old": parts[1], "new": parts[2]}

    return None


def actions_from_bot_answer(answer: str) -> list[dict[str, Any] | str]:
    actions: list[dict[str, Any] | str] = []

    for match in COMMAND_PATTERN.finditer(answer):
        command = match.group(1)
        if command == "look_at_me":
            actions.append(command)

    for match in ACTION_PATTERN.finditer(answer):
        try:
            action = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(action, dict) and action.get("name") in allowed_action_names():
            actions.append(action)

    return actions


def commands_from_bot_answer(answer: str) -> list[str]:
    return [action for action in actions_from_bot_answer(answer) if isinstance(action, str)]


def strip_command_markers(answer: str) -> str:
    answer = COMMAND_PATTERN.sub("", answer)
    answer = ACTION_PATTERN.sub("", answer)
    return answer.strip()


def run_allowed_command(command: dict[str, Any] | str, user_data: dict[str, Any]) -> str:
    if command == "look_at_me":
        return start_face_recognition(user_data)

    if isinstance(command, dict):
        return run_file_action(command)

    return "That command is not allowed."


def allowed_action_names() -> set[str]:
    return {
        "look_at_me",
        "move_file",
        "read_file",
        "list_directory",
        "append_file",
        "write_file",
        "replace_in_file",
    }


def start_face_recognition(user_data: dict[str, Any]) -> str:
    script = Path(__file__).with_name("face_recognition_camera.py")
    face_id = str(user_data.get("face_id", "unknown_face"))

    if not script.exists():
        return "I could not find face_recognition_camera.py."

    kwargs: dict[str, Any] = {"cwd": str(script.parent)}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True

    subprocess.Popen([sys.executable, str(script), "--face-id", face_id], **kwargs)
    return "Facial recognition is opening."


def run_file_action(action: dict[str, Any]) -> str:
    name = action.get("name")

    try:
        if name == "move_file":
            return move_file(str(action.get("source", "")), str(action.get("destination", "")))
        if name == "read_file":
            return read_file(str(action.get("path", "")))
        if name == "list_directory":
            return list_directory(str(action.get("path", "")))
        if name == "append_file":
            return append_file(str(action.get("path", "")), str(action.get("text", "")))
        if name == "write_file":
            return write_file(str(action.get("path", "")), str(action.get("text", "")))
        if name == "replace_in_file":
            return replace_in_file(str(action.get("path", "")), str(action.get("old", "")), str(action.get("new", "")))
    except Exception as exc:
        return "Action failed: " + str(exc)

    return "That action is not allowed."


def default_allowed_roots() -> list[Path]:
    home = Path.home()
    roots = [
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
        Path(__file__).resolve().parent,
    ]

    extra = os.environ.get("DESKTOP_ASSISTANT_ROOTS", "").strip()
    if extra:
        for part in extra.split(";"):
            if part.strip():
                roots.append(Path(part.strip()).expanduser())

    return [root.resolve(strict=False) for root in roots]


def resolve_allowed_path(path: str, must_exist: bool = False) -> Path:
    if not path:
        raise ValueError("Missing path.")

    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = Path.home() / candidate

    resolved = candidate.resolve(strict=must_exist)
    if os.environ.get("DESKTOP_ASSISTANT_ALLOW_ALL_FILES") == "1":
        return resolved

    allowed_roots = default_allowed_roots()
    if not is_inside_any_root(resolved, allowed_roots):
        roots = "; ".join(str(root) for root in allowed_roots)
        raise ValueError("Path is outside allowed desktop-assistant folders. Allowed roots: " + roots)

    return resolved


def is_inside_any_root(path: Path, roots: list[Path]) -> bool:
    path_text = os.path.normcase(str(path))
    for root in roots:
        root_text = os.path.normcase(str(root))
        try:
            if os.path.commonpath([path_text, root_text]) == root_text:
                return True
        except ValueError:
            continue
    return False


def ensure_parent_allowed(path: Path) -> None:
    parent = path.parent.resolve(strict=False)
    if os.environ.get("DESKTOP_ASSISTANT_ALLOW_ALL_FILES") == "1":
        parent.mkdir(parents=True, exist_ok=True)
        return

    if not is_inside_any_root(parent, default_allowed_roots()):
        raise ValueError("Destination folder is outside allowed desktop-assistant folders.")

    parent.mkdir(parents=True, exist_ok=True)


def ensure_small_text_file(path: Path) -> None:
    if path.exists() and path.stat().st_size > MAX_EDIT_BYTES:
        raise ValueError("File is too large for assistant editing.")


def move_file(source: str, destination: str) -> str:
    source_path = resolve_allowed_path(source, must_exist=True)
    destination_path = resolve_allowed_path(destination, must_exist=False)
    ensure_parent_allowed(destination_path)

    if destination_path.exists():
        raise ValueError("Destination already exists.")

    shutil.move(str(source_path), str(destination_path))
    return "Moved file to: " + str(destination_path)


def read_file(path: str) -> str:
    target = resolve_allowed_path(path, must_exist=True)
    ensure_small_text_file(target)
    text = target.read_text(encoding="utf-8", errors="replace")
    if len(text) > 4000:
        text = text[:4000] + "\n...[truncated]"
    return text


def list_directory(path: str) -> str:
    target = resolve_allowed_path(path, must_exist=True)
    if not target.is_dir():
        raise ValueError("Path is not a directory.")

    entries = []
    for item in sorted(target.iterdir(), key=lambda entry: (not entry.is_dir(), entry.name.lower()))[:100]:
        suffix = "/" if item.is_dir() else ""
        entries.append(item.name + suffix)
    return "\n".join(entries) if entries else "(empty)"


def append_file(path: str, text: str) -> str:
    target = resolve_allowed_path(path, must_exist=False)
    ensure_parent_allowed(target)
    ensure_small_text_file(target)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(text)
    return "Appended text to: " + str(target)


def write_file(path: str, text: str) -> str:
    target = resolve_allowed_path(path, must_exist=False)
    ensure_parent_allowed(target)
    if target.exists():
        raise ValueError("File already exists. Use /replace or /append for existing files.")
    target.write_text(text, encoding="utf-8")
    return "Wrote file: " + str(target)


def replace_in_file(path: str, old: str, new: str) -> str:
    target = resolve_allowed_path(path, must_exist=True)
    ensure_small_text_file(target)

    text = target.read_text(encoding="utf-8", errors="replace")
    if old not in text:
        raise ValueError("Text to replace was not found.")

    target.write_text(text.replace(old, new, 1), encoding="utf-8")
    return "Edited file: " + str(target)


def split_two_args(text: str) -> tuple[str, str] | None:
    if " -> " in text:
        left, right = text.split(" -> ", 1)
        return left.strip().strip('"'), right.strip().strip('"')

    parts = split_quoted_args(text)
    if len(parts) >= 2:
        return parts[0], parts[1]

    return None


def split_delimited_args(text: str, expected_count: int) -> list[str] | None:
    parts = [part.strip().strip('"') for part in text.split(" :: ", expected_count - 1)]
    if len(parts) == expected_count and all(part != "" for part in parts[:-1]):
        return parts
    return None


def split_quoted_args(text: str) -> list[str]:
    matches = re.findall(r'"([^"]+)"|(\S+)', text)
    args = []
    for quoted, bare in matches:
        args.append(quoted or bare)
    return args
