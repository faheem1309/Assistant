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
- Push-to-talk voice commands (when enabled in Settings)
- Date/time and configurable creator-profile responses
- Installed-app discovery, launch, and confirmation-gated app closing
- Task logging
- Background task execution so downloads and searches do not block the dashboard
- Atomic settings writes and rotating audit logs for resilience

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
To use the microphone, also select **Enable push-to-talk voice commands**, then press **LISTEN**. Voice recognition uses Google's speech recognition service, so it needs an internet connection. Zikra only listens after the button is pressed.

Example commands:
- open chrome
- open notepad
- show system status
- list downloads
- find pdf files
- create folder Reports
- find the latest timetable PDF for my college
- what is the date
- what time is it
- who created you
- list installed apps
- open Spotify
- close Notepad

For the timetable workflow, add the college URL in **Settings & Permissions**. Zikra plans and validates the request, then asks for confirmation before any download or file change. For public, link-based college websites it opens Chrome, searches the configured domain for a matching timetable PDF, downloads it into `Documents/College/Timetables`, and verifies the PDF before reporting completion. Login-only, JavaScript-only, and CAPTCHA-protected portals are not supported yet.

Safety:
Zikra does NOT execute arbitrary shell commands from natural language. Only registered, allow-listed tools are exposed.

Production scope:
This build is designed as a single-user Windows desktop app. A distributable production release still needs an installer/code signing process, automated test coverage, crash reporting with a privacy policy, and an update channel.

Roadmap:
v0.1 core + HUD + safe local tools
v0.2 command center + plans + permissions
v0.3 browser automation
v0.4 voice
v0.5 memory + scheduler
v0.6 planner/verifier agent loop
v1.0 production autonomous assistant
