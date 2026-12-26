# FixMate AI



**An AI-powered Windows computer troubleshooting and diagnostic assistant.**



FixMate AI helps users understand computer problems through system scanning, guided troubleshooting, diagnostic reasoning, and optional AI-powered explanations using Groq.



## Features



- Windows desktop application built with PySide6.

- Computer system scanning using psutil.

- CPU, memory, disk, and operating-system information.

- Rule-based diagnostic engine.

- Naive Bayes-based cause ranking.

- Guided troubleshooting for common computer problems.

- Groq AI assistant for explanations and recommendations.

- Local SQLite diagnosis history.

- Phone-friendly web troubleshooting interface.

- Automated tests using pytest.

- Safety-focused, non-destructive recommendations.



## Technology Stack



- Python

- PySide6

- SQLite

- psutil

- Groq API

- HTML, CSS, JavaScript

- pytest



## Requirements



- Windows 10 or Windows 11.

- Python 3.10 or newer.

- Internet connection for installing dependencies and using Groq AI.



## Installation



Clone the repository:



```powershell

git clone https://github.com/MuhmmadAsimDar/fixmate-ai-desktop.git

cd fixmate-ai-desktop

py -m venv .venv

.venv\Scripts\Activate.ps1

pip install -r requirements.txt

```



## Configure Groq AI



Copy the example environment file:



Never upload your actual API key to GitHub.



Alternatively, use `api_key.txt` in the project root.



## Run FixMate AI



```powershell

python app.py

```



## Run Tests



```powershell

pytest -q

```



## Phone-Friendly Troubleshooting



Open `web/index.html` in your browser.



To regenerate the page:



```powershell

python tools/build_web.py

```



The phone interface provides guided troubleshooting but cannot scan a separate computer's hardware.



## Build Windows Executable



```powershell

.\build_exe.ps1

```



## Privacy and Safety



- System scanning is performed locally.

- Diagnosis history is stored locally using SQLite.

- When AI assistance is requested, the system report is sent to the Groq API.

- The phone troubleshooting interface works locally in the browser.

- Never share API keys, passwords, or private files.

- FixMate AI cannot guarantee hardware diagnoses.

- Never open a power supply or handle live electrical components.



Diagnostic probabilities are illustrative and are not validated real-world failure statistics.



## Project Status



FixMate AI is an actively developed MVP designed to make computer troubleshooting more accessible through structured diagnostics, transparent reasoning, and AI assistance.
