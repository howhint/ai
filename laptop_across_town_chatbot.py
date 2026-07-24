import json
import os
import urllib.request
import urllib.error
from pathlib import Path

from laptop_tts import Speaker
from face_identity import current_face, save_new_person
from microphone_input import MicrophoneInput
from local_commands import (
    action_from_user_message,
    actions_from_bot_answer,
    run_allowed_command,
    strip_command_markers,
)


def load_dotenv(path=None):
    if path is None:
        app_dir = Path(__file__).resolve().parent
        visible_config = app_dir / "connection.env"
        path = visible_config if visible_config.exists() else app_dir / ".env"
    if not os.path.exists(path):
        return

    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_dotenv()

API_URL = os.environ.get("OLLAMA_REMOTE_URL", "http://YOUR_TAILSCALE_IP:5050")
API_KEY = os.environ.get("OLLAMA_REMOTE_API_KEY", "PASTE_REMOTE_API_KEY_HERE")
SPEAK = os.environ.get("CHATBOT_SPEAK", "1") != "0"
USE_MICROPHONE = os.environ.get("CHATBOT_MICROPHONE", "1") != "0"

USER_DATA = {
    "name": "Cory",
    "role": "student",
    "face_id": "face_001",
    "notes": "Likes short clear answers and practical Python examples."
}

history = []
speaker = Speaker(enabled=SPEAK)
microphone = MicrophoneInput(enabled=USE_MICROPHONE)
unknown_person = {"step": None, "name": None}

SYSTEM_PROMPT = """
You are a helpful chatbot. Use the provided user data only when it is relevant.

You can ask the laptop to run exactly one local action:
[[COMMAND:look_at_me]]

Use that command only when the user asks you to look at them, turn on facial recognition, or start face recognition.

You can also ask the laptop to run these file actions by outputting exactly one JSON marker:
[[ACTION:{"name":"move_file","source":"PATH","destination":"PATH"}]]
[[ACTION:{"name":"read_file","path":"PATH"}]]
[[ACTION:{"name":"list_directory","path":"PATH"}]]
[[ACTION:{"name":"append_file","path":"PATH","text":"TEXT"}]]
[[ACTION:{"name":"write_file","path":"PATH","text":"TEXT"}]]
[[ACTION:{"name":"replace_in_file","path":"PATH","old":"OLD_TEXT","new":"NEW_TEXT"}]]

Only use file actions when the user clearly asks for a file operation and gives enough path/detail.
Never invent other command names or action names.
Put command/action markers on their own line before the spoken response. The laptop
removes these markers before text-to-speech, so never describe a marker as something
that should be spoken.
""".strip()


def ask_bot(message, face_data=None):
    payload = {
        "prompt": message,
        "messages": history,
        "system": SYSTEM_PROMPT,
        "user_data": USER_DATA,
        "data": {"microphone_transcript": message, "face": face_data},
        "think": False
    }

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    if API_KEY and API_KEY != "PASTE_REMOTE_API_KEY_HERE":
        headers["Authorization"] = "Bearer " + API_KEY

    request = urllib.request.Request(
        API_URL.rstrip("/") + "/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read().decode("utf-8"))

    answer = result["response"]
    history.append({"role": "user", "content": message})
    history.append({"role": "assistant", "content": answer})
    return answer


def say_and_print(text):
    print("Bot:", text)
    speaker.say(text)


def print_action_result(text):
    print("Action:", text)


def main():
    if "YOUR_TAILSCALE_IP" in API_URL or not API_URL.startswith(("http://", "https://")):
        env_path = Path(__file__).resolve().with_name("connection.env")
        raise RuntimeError(
            "The server URL was not loaded. Make sure this file exists: " + str(env_path)
        )
    if API_KEY == "PASTE_REMOTE_API_KEY_HERE":
        raise RuntimeError("The API key was not loaded from connection.env.")

    print("Desktop assistant ready. Hold Space to talk and release it to send.")
    print("File commands: /list PATH, /read PATH, /move SOURCE -> DEST, /append PATH :: TEXT, /write PATH :: TEXT, /replace PATH :: OLD :: NEW")

    while True:
        user_message = microphone.listen()
        if not user_message:
            continue

        if user_message == "/exit":
            break

        if user_message == "/clear":
            history.clear()
            print("Bot: chat history cleared.")
            continue

        try:
            face_data = current_face()
            if face_data and face_data.get("status") == "unknown":
                if unknown_person["step"] is None:
                    unknown_person["step"] = "name"
                    say_and_print("I don't recognize you yet. What is your name?")
                    continue
                if unknown_person["step"] == "name":
                    unknown_person["name"] = user_message
                    unknown_person["step"] = "fact"
                    say_and_print("Nice to meet you, " + user_message + ". Tell me one fact about yourself.")
                    continue
                if unknown_person["step"] == "fact":
                    face_id = save_new_person(str(unknown_person["name"]), user_message)
                    say_and_print("Thanks. I will remember you.")
                    print_action_result("Enrolling " + face_id + " from the camera.")
                    unknown_person.update(step=None, name=None)
                    continue
            elif not face_data or face_data.get("status") != "unknown":
                unknown_person.update(step=None, name=None)

            direct_action = action_from_user_message(user_message)
            if direct_action:
                if isinstance(direct_action, str):
                    # Keep the same silent-command + spoken-response protocol even
                    # for phrases that the laptop can recognize without the model.
                    answer = "[[COMMAND:" + direct_action + "]]\nOkay, I will turn on facial recognition."
                else:
                    print_action_result(run_allowed_command(direct_action, USER_DATA))
                    continue
            else:
                answer = ask_bot(user_message, face_data)
            bot_actions = actions_from_bot_answer(answer)
            clean_answer = strip_command_markers(answer)

            if clean_answer:
                say_and_print(clean_answer)

            for action in bot_actions:
                print_action_result(run_allowed_command(action, USER_DATA))
        except urllib.error.URLError as error:
            print("Could not connect to " + API_URL + ":", error)
        except Exception as error:
            print("Error:", error)


if __name__ == "__main__":
    main()
