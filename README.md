# AI-Assisted Debugging Application

A desktop app that helps Python developers find and fix bugs. You describe a bug and attach the code, and an AI explains the likely cause and suggests a fix. You decide whether to accept, reject or modify it.

**Team:** Zackary Phillips, Alex Rivera, Timothy Ta

The app has two parts:
- **Backend:** a small web server that talks to the AI
- **Desktop app:** the window you work in

Both can run on one computer, or the backend can run on a server.

## Install and run on one computer

You need **Python 3.10 or newer**. The app was tested on Windows 11 with Python 3.12.

Open a terminal in the project folder (the one containing this file).

**1. Install the packages and create the settings file**

Windows:
```
python -m pip install -r backend/requirements.txt -r frontend/requirements.txt
copy backend\.env.example backend\.env
```

Linux or macOS (on Debian or Ubuntu, first run `sudo apt install python3-venv python3-tk`):
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r frontend/requirements.txt
cp backend/.env.example backend/.env
```

**2. Turn on the AI**

Open `backend/.env` in a text editor and change these two lines:
```
LLM_PROVIDER=auto
OLLAMA_MODEL=gemma4:e4b
```

**3. Start the backend**
```
cd backend
python app.py
```
Leave this terminal open. To check that it's running, open http://localhost:8000/health in a browser. You should see `"status":"ok"`.

**4. Start the desktop app**

Open a second terminal in the project folder. On Linux or macOS, run `source .venv/bin/activate` again first.
```
cd frontend
python App.py
```

To stop, close the app window and press Ctrl+C in the backend terminal.

## Choose the AI

With the settings above, the app tries the instructor's AI service (`http://cmsai:8000/generate/`) first. This needs the campus network or VPN.

If that service can't answer, the app uses [Ollama](https://ollama.com), which runs an AI on the backend's own computer. To set up this optional fallback, install Ollama and run:
```
ollama pull gemma4:e4b
```
The download is about 7 GB. Ollama must be running when you use the app.

To change the AI, edit `LLM_PROVIDER` in `backend/.env` and restart the backend:

| Value | AI used |
|---|---|
| `auto` | Instructor's service, then Ollama |
| `cmsai` | Instructor's service only |
| `ollama` | Ollama only |
| `mock` | No AI. Returns the same sample answer every time, for trying out the app. |

If the instructor's service has a different address, change `CMSAI_URL` in the same file.

## Run the backend on a server

**On the server:**
1. Follow steps 1 and 2 above.
2. Add this line to `backend/.env`, so that other computers can connect:
   ```
   HOST=0.0.0.0
   ```
3. Allow incoming connections on port 8000 in the server's firewall.
4. Start the backend as in step 3 above.

The backend has no login, so run it only on a network you trust.

**On each user's computer:**
1. Copy the project folder there and install the packages the desktop app needs:
   ```
   python -m pip install -r frontend/requirements.txt
   ```
2. Open `frontend/api.py` in a text editor. In the line that starts with `API_BASE`, replace `localhost` with the server's name or IP address. For example:
   ```
   API_BASE = "http://my-server:8000"
   ```
3. Start the desktop app as in step 4 above.

## Use the app

1. Describe the bug under **What's wrong?**
2. Paste any error message or stack trace into **Error output / stack trace**. This is optional.
3. Click **Attach files** and choose the related source files, up to 10.
4. Click **Submit bug**. The AI's explanation and suggested fix appear under **AI Response**, with the original code in red and the replacement in green.
5. Click **Test fix** and choose one or more [pytest](https://docs.pytest.org) files. The app runs your tests on the original code and on the fixed code, then shows which tests were fixed, still fail or were broken. A fix is only marked as verified if a failing test now passes and no test fails.
6. Click **Accept fix**, **Reject fix** or **Modify fix** to record your decision. The app doesn't change your files, so copy the fix into your code yourself.
7. Click **Request Test Case** for a suggested way to test the fix.

Past reports are listed under **AI History**. To keep a report after closing the app, tick **Save new AI history locally** before you submit it.

Your description, error output and attached files are sent to the AI, so don't include passwords or private code.

**Test fix** runs the AI's code on your computer, so read the fix first. It works on temporary copies of your files.

## Troubleshooting

| Problem | What to do |
|---|---|
| "AI is unavailable" | Connect to the campus network or VPN, or start Ollama. The backend terminal shows why each AI failed. |
| "Request failed" with a connection error | Check that the backend is running and that the `API_BASE` address in `frontend/api.py` is correct. |
| "Too many files" or "Submission is ... characters" | Attach fewer or smaller files. The limits are 10 files and 60,000 characters in total. |
| "The tests couldn't run: ModuleNotFoundError" | Attach every source file your tests need when you submit the bug. |
| "The code to replace wasn't found" | The AI misquoted your code, so the fix can't be tested. Submit the bug again for a new suggestion. |
| "No module named tkinter" | On Debian or Ubuntu, run `sudo apt install python3-tk`. |
| Port 8000 is already in use | Change `PORT` in `backend/.env`, then change the port in the `API_BASE` line of `frontend/api.py` to match. |

To see how well the app fixes bugs, read the [evaluation](evaluation/README.md). To run the project's own tests, use `python -m pytest tests`.

For the backend's API, see [backend/README.md](backend/README.md).
