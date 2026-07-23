import json
import os
import urllib.request
import urllib.error

from laptop_tts import Speaker
from local_commands import (
    action_from_user_message,
    actions_from_bot_answer,
    run_allowed_command,
    strip_command_markers,
)


def load_dotenv(path=".env"):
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

USER_DATA = {
    "name": "Cory",
    "role": "student",
    "face_id": "face_001",
    "notes": "Likes short clear answers and practical Python examples."
}

history = []
speaker = Speaker(enabled=SPEAK)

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
""".strip()


def ask_bot(message):
    payload = {
        "prompt": message,
        "messages": history,
        "system": SYSTEM_PROMPT,
        "user_data": USER_DATA,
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
    print("Desktop assistant ready. Type /exit to quit, /clear to reset, or 'look at me' to open facial recognition.")
    print("File commands: /list PATH, /read PATH, /move SOURCE -> DEST, /append PATH :: TEXT, /write PATH :: TEXT, /replace PATH :: OLD :: NEW")

    while True:
        user_message = input("You: ").strip()

        if user_message == "/exit":
            break

        if user_message == "/clear":
            history.clear()
            print("Bot: chat history cleared.")
            continue

        try:
            direct_action = action_from_user_message(user_message)
            if direct_action:
                print_action_result(run_allowed_command(direct_action, USER_DATA))
                continue

            answer = ask_bot(user_message)
            bot_actions = actions_from_bot_answer(answer)
            clean_answer = strip_command_markers(answer)

            if clean_answer:
                say_and_print(clean_answer)

            for action in bot_actions:
                print_action_result(run_allowed_command(action, USER_DATA))
        except urllib.error.URLError as error:
            print("Could not connect:", error)
        except Exception as error:
            print("Error:", error)


if __name__ == "__main__":
    main()
