# Desktop Assistant

Run this on the laptop:

```powershell
python -m pip install -r requirements-laptop.txt
python desktop_assistant.py
```

Set remote access first:

```powershell
$env:OLLAMA_REMOTE_URL = "http://100.x.y.z:5050"
$env:OLLAMA_REMOTE_API_KEY = "your-api-key"
```

## User Data

The assistant sends this user data with chat messages:

```python
USER_DATA = {
    "name": "Cory",
    "role": "student",
    "face_id": "face_001",
    "notes": "Likes short clear answers and practical Python examples."
}
```

## Speech

Normal assistant replies are spoken.

Local commands and file actions are printed as `Action:` lines and are not spoken by text to speech.

## Local Commands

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
/write Desktop\hello.txt :: hello from the assistant
/replace Desktop\hello.txt :: hello :: hi
```

By default, file actions are limited to Desktop, Documents, Downloads, and the assistant folder.

To allow another folder:

```powershell
$env:DESKTOP_ASSISTANT_ROOTS = "C:\Users\you\Projects;D:\School"
```
