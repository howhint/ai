# Across-Town Access

Use Tailscale so your laptop can reach this computer from another network without exposing the API to the public internet.

## 1. Install And Sign In To Tailscale

On this computer:

```powershell
cd F:\AI\ollama-lan-api
.\install_tailscale.ps1
tailscale up
```

Install Tailscale on your laptop too and sign in with the same Tailscale account.

## 2. Start The Remote API On This Computer

```powershell
cd F:\AI\ollama-lan-api
.\start_across_town.ps1 -ForceStopPort
```

The script prints:

- an across-town URL like `http://100.x.y.z:5050`
- an API key

It uses the strong default model `qwen3:32b` and will pull it if it is missing.

Keep the key private.

## 3. Run Python On Your Laptop

Copy these files to the same folder on your laptop:

- `laptop_across_town_chatbot.py`
- `desktop_assistant.py`
- `laptop_tts.py`
- `local_commands.py`
- `face_recognition_camera.py`
- `requirements-laptop.txt`
- `.env.example`

Install the free laptop tools:

```powershell
python -m pip install -r requirements-laptop.txt
```

Then copy `.env.example` to `.env` on the laptop and set these two values:

```text
OLLAMA_REMOTE_URL=http://100.x.y.z:5050
OLLAMA_REMOTE_API_KEY=the-api-key-from-start_across_town
```

Then run:

```powershell
python desktop_assistant.py
```

The assistant speaks out loud using `pyttsx3` when installed. On Windows it also has a free built-in speech fallback.

Say `look at me` to open the local facial-recognition camera window.

File commands are available locally on the laptop:

```text
/list PATH
/read PATH
/move SOURCE -> DEST
/append PATH :: TEXT
/write PATH :: TEXT
/replace PATH :: OLD :: NEW
```

Command markers and file actions are printed, but they are not read out loud by text to speech.

You can also avoid editing the file by setting environment variables:

```powershell
$env:OLLAMA_REMOTE_URL = "http://100.x.y.z:5050"
$env:OLLAMA_REMOTE_API_KEY = "the-api-key-from-start_across_town"
python desktop_assistant.py
```

## Stop Remote Access

```powershell
cd F:\AI\ollama-lan-api
.\stop_across_town.ps1
```
