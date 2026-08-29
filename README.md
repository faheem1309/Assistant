# Zikra v0.1 — Windows AI Command Center

Zikra v0.1 is a Windows-first starter architecture for an autonomous desktop assistant.

Included:
- Windows/system monitoring
- Natural-language command routing
- Allow-listed application launching
- File listing/search
- Task logging
- Permission-aware execution
- Futuristic HUD-style desktop interface

Requirements:
- Windows 10/11 64-bit
- Python 3.11+
- 8 GB RAM minimum; 16 GB recommended

Install:
    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

Run:
    python main.py

Example commands:
- open chrome
- open notepad
- show system status
- list downloads
- find pdf files
- create folder Reports

Safety:
Zikra does NOT execute arbitrary shell commands from natural language.
Only registered, allow-listed tools are exposed in v0.1.

Roadmap:
v0.1 core + HUD + safe local tools
v0.2 Windows UI Automation
v0.3 browser automation
v0.4 voice
v0.5 memory + scheduler
v0.6 planner/verifier agent loop
v1.0 production autonomous assistant
