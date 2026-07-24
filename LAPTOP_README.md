# Laptop Desktop Assistant

This folder has everything the laptop needs to run the desktop assistant.

## Before running

Install Tailscale on the laptop and sign in to the same Tailscale account as
the server computer. The `connection.env` file already contains the cross-town server
address and API key, so keep the folder private.

Install the Python packages with the included setup script:

```powershell
.\install_requirements.ps1
```

If PowerShell blocks local scripts, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\install_requirements.ps1
```

Start the assistant with the launcher, which first checks the connection:

```powershell
powershell -ExecutionPolicy Bypass -File .\start_assistant.ps1
```

To test the server connection separately, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\test_connection.ps1
```

Hold Space while talking, then release it to transcribe and send the message.
The assistant speaks its replies. Say “look at me” to turn on facial
recognition. If a face is unknown, it asks for the person's name and one fact,
then enrolls the face locally.

Set `CHATBOT_MICROPHONE=0` in `.env` to type instead. Use `/exit` to quit and
`/clear` to clear chat history. AI command markers are handled silently and
are never sent to text-to-speech.
