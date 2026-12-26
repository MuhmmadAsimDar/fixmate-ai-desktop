# Builds "dist\FixMate AI.exe": one file that runs on any Windows 10/11 PC
# without Python installed. Run from the project folder:  .\build_exe.ps1
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { py -m venv .venv }
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw "Installing build tools failed." }
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onefile --windowed --log-level WARN `
    --name "FixMate AI" `
    --exclude-module PySide6.QtWebEngineCore --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick `
    --exclude-module PySide6.Qt3DCore --exclude-module PySide6.QtMultimedia --exclude-module pytest `
    app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
Write-Host "`nBuilt: $PSScriptRoot\dist\FixMate AI.exe"
