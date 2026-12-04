# Builds the Windows app into dist/AI-Debugger. Run from the project folder:  pyinstaller package.spec
import shutil
from pathlib import Path

parts = []
for name, script, folder, console in [("Backend", "app.py", "backend", True),
                                      ("Debugging App", "App.py", "frontend", False)]:
    analysis = Analysis([f"{folder}/{script}"], pathex=[folder])
    exe = EXE(PYZ(analysis.pure), analysis.scripts, name=name, console=console, exclude_binaries=True)
    parts += [exe, analysis.binaries, analysis.datas]
COLLECT(*parts, name="AI-Debugger")

output = Path(DISTPATH, "AI-Debugger")
shutil.copy("backend/.env.example", output / ".env")
(output / "Start.bat").write_text('@echo off\ncd /d "%~dp0"\n'
                                  'start "AI Debugger backend" /min Backend.exe\n'
                                  'start "" "Debugging App.exe"\n')
