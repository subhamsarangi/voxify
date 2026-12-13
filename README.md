# Voice POC (English only, fake data only)

Voxifiy is a real-time voice assistant that translates clinician speech into
plain English for laypeople. It explains medical terms, answers questions
about the clinician's statements, and keeps responses short and conversational.

Needs: uv, browser, mic, headphones, free Groq key.

## Project layout

- `agent.py` — LiveKit agent entrypoint
- `src/voxifiy/` — agent logic, prompt, schema, and streaming helpers
- `web.py` — local web server and LiveKit token endpoint
- `static/` — browser HTML, CSS, and JavaScript
- `tests/` — focused agent tests

## Do I need livekit-server?

| Mode | livekit-server | Terminals |
|---|---|---|
| Local (server on your laptop) | Yes | 3 |
| LiveKit Cloud | No | 2 |

Same code for both. Only `.env` changes.

## Setup (once), in project folder
```
uv init --bare --python 3.12
uv add "livekit-agents[groq,silero]==1.9.2" python-dotenv
```
Later, on another machine: `uv sync`

## Option A: Local

Get the server:
- Windows: download `livekit-server.exe` from https://github.com/livekit/livekit/releases
- Mac: `brew install livekit`
- Linux: `curl -sSL https://get.livekit.io | bash`

`.env`:
```
GROQ_API_KEY=your_key_here
LIVEKIT_URL=ws://127.0.0.1:7880
LIVEKIT_API_KEY=devkey
LIVEKIT_API_SECRET=secret
```

Terminal 1 (Windows, in folder with the exe):
```
.\livekit-server.exe --dev
```
Mac/Linux: `livekit-server --dev`

Terminal 2: `uv run agent.py dev`

Terminal 3: `uv run web.py`

## Option B: LiveKit Cloud

No server to run. `.env`, with keys from your cloud project:
```
GROQ_API_KEY=your_key_here
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_cloud_key
LIVEKIT_API_SECRET=your_cloud_secret
```

Terminal 1: `uv run agent.py dev`

Terminal 2: `uv run web.py`

## Use it
Open http://localhost:3000, click **Start talking**.

Changed `.env`? Restart both Python commands.