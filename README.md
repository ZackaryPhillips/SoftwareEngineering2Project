# AI-Assisted Debugging Application

A desktop app that helps Python developers find and fix bugs. You describe a bug and attach the code, and an AI explains the likely cause and suggests a fix. You decide whether to accept, reject or modify it.

**Team:** Zackary Phillips, Alex Rivera, Timothy Ta

The app has two parts:
- **Backend:** a small web server that talks to the AI
- **Desktop app:** the window you work in

Both can run on one computer, or the backend can run on a server. Choose how to start:
- [Run the packaged app](#run-the-packaged-app-windows): the quickest way on Windows
- [Run from source code](#run-from-source-code): Windows, Linux or macOS
- [Run the backend on a server](#run-the-backend-on-a-server): for several users

## Run the packaged app (Windows)

If you have the `AI-Debugger` folder, you don't need to install anything:
1. Open the folder and double-click **Start.bat**. Windows may warn that the app is from an unknown publisher. If so, click **More info**, then **Run anyway**.
2. The app opens, along with a minimized backend window. Close both when you're done.

To change which AI it uses, see [Choose the AI](#choose-the-ai).

Testing a fix also needs Python with pytest. Install [Python](https://www.python.org/downloads/), tick **Add python.exe to PATH**, then run `python -m pip install pytest`.

## Run from source code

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

**2. Start the backend**
```
cd backend
python app.py
```
Leave this terminal open. To check that it's running, open http://localhost:8000/health in a browser. You should see `"status":"ok"`.

**3. Start the desktop app**

Open a second terminal in the project folder. On Linux or macOS, run `source .venv/bin/activate` again first.
```
cd frontend
python App.py
```

To stop, close the app window and press Ctrl+C in the backend terminal.

## Choose the AI

The app tries the instructor's AI service (`http://cmsai:8000/generate/`) first. This needs the campus network or VPN.

If that service can't answer, the app uses [Ollama](https://ollama.com), which runs an AI on the backend's own computer. To set up this optional fallback, install Ollama and run:
```
ollama pull gemma4:e4b
```
The download is about 7 GB. Ollama must be running when you use the app.

The top right corner of the app shows which AI is in use: remote (the instructor's service), local (Ollama) or mock (sample answers only).

To change the AI, edit `LLM_PROVIDER` in the settings file and restart the backend. The settings file is `backend/.env`, or `.env` in the `AI-Debugger` folder if you use the packaged app.

| Value | AI used |
|---|---|
| `auto` (default) | Instructor's service, then Ollama |
| `cmsai` | Instructor's service only |
| `ollama` | Ollama only |
| `mock` | No AI. Returns the same sample answer every time, for trying out the app. |

If the instructor's service has a different address, change `CMSAI_URL` in the same file.

## Run the backend on a server

**On the server:**
1. Follow step 1 of [Run from source code](#run-from-source-code).
2. Change this line in `backend/.env`, so that other computers can connect:
   ```
   HOST=0.0.0.0
   ```
3. Allow incoming connections on port 8000 in the server's firewall.
4. Start the backend as in step 2 of that section.

The backend has no login, so run it only on a network you trust.

**On each user's computer:**
1. Copy the `AI-Debugger` folder there. To run from source code instead, copy the project folder and run `python -m pip install -r frontend/requirements.txt` in it.
2. Open a terminal in the folder you copied and set the backend's address. Replace `my-server` with the server's name or IP address.

   Windows Command Prompt:
   ```
   set BACKEND_URL=http://my-server:8000
   ```
   Windows PowerShell:
   ```
   $env:BACKEND_URL = "http://my-server:8000"
   ```
   Linux or macOS:
   ```
   export BACKEND_URL=http://my-server:8000
   ```
3. In the same terminal, start the desktop app. Don't use **Start.bat**, because it also starts a backend on this computer.

   Packaged app in Command Prompt (in PowerShell, add `& ` in front):
   ```
   "./Debugging App.exe"
   ```
   Source code:
   ```
   cd frontend
   python App.py
   ```

## Use the app

1. Describe the bug under **What's wrong?**
2. Paste any error message or stack trace into **Error output / stack trace**. This is optional.
3. Attach the related source files, up to 10. Click **Attach files** to choose them yourself, or **Attach folder** to let the AI choose them from a project folder. Check the list before you submit.
4. Click **Submit bug**. The AI's explanation and suggested fix appear under **AI Response**, with the original code in red and the replacement in green.
5. Click **Test fix** and choose one or more [pytest](https://docs.pytest.org) files. The app runs your tests on the original code and on the fixed code, then shows which tests were fixed, still fail or were broken. A fix is only marked as verified if a failing test now passes and no test fails.
6. Click **Accept fix**, **Reject fix** or **Modify fix** to record your decision. The app doesn't change your files, so click **Copy fix** and paste the new code into your file yourself.
7. Click **Request Test Case** for a suggested way to test the fix. From there, **Generate test file** has the AI write the test, which you can edit, run on the fix or save. The AI can get tests wrong too, so read the test before relying on it.

Past reports are listed under **AI History**. To keep a report after closing the app, tick **Save new AI history locally** before you submit it.

Your description, error output and attached files are sent to the AI. **Attach folder** also sends the names of the folder's Python files, classes and functions. Don't include passwords or private code.

Testing a fix runs the AI's code on your computer, so read the code first. It works on temporary copies of your files.

## Troubleshooting

| Problem | What to do |
|---|---|
| "AI is unavailable" | Connect to the campus network or VPN, or start Ollama. The backend terminal shows why each AI failed. |
| "Request failed" with a connection error | Check that the backend is running. If it's on another computer, check `BACKEND_URL`. |
| "Too many files" or "Submission is ... characters" | Attach fewer or smaller files. The limits are 10 files and 60,000 characters in total. |
| "The tests couldn't run: ModuleNotFoundError" | Attach every source file your tests need when you submit the bug. |
| "The code to replace wasn't found" | The AI misquoted your code, so the fix can't be tested. Submit the bug again for a new suggestion. |
| "No module named tkinter" | On Debian or Ubuntu, run `sudo apt install python3-tk`. |
| Port 8000 is already in use | Change `PORT` in the settings file, then set `BACKEND_URL` to match, such as `http://localhost:8001`. |

## For developers

- [Evaluation](evaluation/README.md): how well the app fixed 10 test bugs
- [Backend API](backend/README.md)
- To run the project's tests, use `python -m pytest tests`.

To build the packaged app on Windows, run these commands in the project folder. The result is in `dist/AI-Debugger`.
```
python -m pip install pyinstaller -r backend/requirements.txt -r frontend/requirements.txt
python -m PyInstaller package.spec
```
