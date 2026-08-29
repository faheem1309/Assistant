# Zikra v0.2 — Windows AI Command Center

Zikra is a Windows-first desktop assistant with a task command center and safe local tools.

Included:
- Windows/system monitoring
- Natural-language command routing and structured task planning
- Allow-listed application launching
- File listing/search and folder creation
- Live task status, progress, activity history, and tool indicators
- Confirmation dialogs for file-changing workflows
- Persisted settings and permissions panel
- Optional local spoken task responses
- Task logging

Requirements:
- Windows 10/11 64-bit
- Python 3.11+

Install:
    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

Run:
    python main.py

To enable speech, open **Settings & Permissions** and select **Speak Zikra's task responses**.

Example commands:
- open chrome
- open notepad
- show system status
- list downloads
- find pdf files
- create folder Reports
- find the latest timetable PDF for my college

For the timetable workflow, add the college URL in **Settings & Permissions**. Zikra plans and validates the request, then asks for confirmation before any download or file change. It currently opens Chrome and pauses before website automation; the browser automation adapter is the next implementation step.

Safety:
Zikra does NOT execute arbitrary shell commands from natural language. Only registered, allow-listed tools are exposed.

Roadmap:
v0.1 core + HUD + safe local tools
v0.2 command center + plans + permissions
v0.3 browser automation
v0.4 voice
v0.5 memory + scheduler
v0.6 planner/verifier agent loop
v1.0 production autonomous assistant
