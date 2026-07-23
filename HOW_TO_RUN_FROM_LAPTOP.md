# How To Run This From Your Laptop

This folder has the laptop side of the desktop assistant.

## 1. Install Tailscale On The Laptop

Install Tailscale:

https://tailscale.com/download

Sign in with the same Tailscale account used on the server computer.

The server computer is already reachable at:

```text
http://100.77.26.38:5050
```

## 2. Check The `.env` File

This folder already includes `.env`.

It should contain:

```text
OLLAMA_REMOTE_URL=http://100.77.26.38:5050
OLLAMA_REMOTE_API_KEY=your-key-is-already-here
CHATBOT_SPEAK=1
DESKTOP_ASSISTANT_ROOTS=
```

Do not post `.env` publicly because it contains the API key.

## 3. Install Python Packages

Open PowerShell in this folder and run:

```powershell
python -m pip install -r requirements-laptop.txt
```

## 4. Start The Assistant

Run:

```powershell
python desktop_assistant.py
```

## 5. Useful Commands

```text
look at me
/list PATH
/read PATH
/move SOURCE -> DEST
/append PATH :: TEXT
/write PATH :: TEXT
/replace PATH :: OLD :: NEW
```

Examples:

```text
/list Desktop
/read Desktop\notes.txt
/move Desktop\old.txt -> Documents\old.txt
/append Documents\notes.txt :: New note here.
```

## If It Does Not Connect

Make sure:

- Tailscale is running on the laptop.
- The laptop is signed into the same Tailscale account.
- The server computer is still on and connected to the internet.
- The server computer still has the API running.

On this server computer, the API should be running through Tailscale at:

```text
100.77.26.38:5050
```
