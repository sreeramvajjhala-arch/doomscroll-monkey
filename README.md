<div align="center">

# 🐒 Doomscroll Monkey

**A quiet, privacy-first Windows desktop companion that mirrors your focus and screen habits without guilt mechanics.**

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)
![UI](https://img.shields.io/badge/UI-PySide6%20(Qt6)-41CD52?logo=qt&logoColor=white)
![Storage](https://img.shields.io/badge/storage-Local%20SQLite-003B57?logo=sqlite&logoColor=white)
![Telemetry](https://img.shields.io/badge/telemetry-none-success)

<br />

![Doomscroll Monkey](docs/screenshots/00_linkedin_cover.png)

*A 32×32 pixel-art monkey that lives on your screen, develops gradual moods throughout your day, works beside you during Pomodoro sessions, and offers honest daily and weekly reflections.*

</div>

---

## Philosophy

Most productivity tools rely on anxiety—streaks, XP bars, leaderboards, and red warning banners. **Doomscroll Monkey** takes the opposite approach: calm, observational companionship. It notices how your day unfolds, reflects it back neutrally, and leaves every decision up to you.

- **No XP, streaks, or productivity scores**
- **No guilt mechanics or punitive alerts**
- **100% local, zero cloud sync, zero telemetry**

---

## Features

### 1. Living Desktop Companion
- Frameless, transparent, always-on-top window rendered from code-defined **32×32 pixel art**.
- Crisp **integer scaling** (`2×`, `3×`, `4×`) to prevent blurry interpolation on high-DPI displays.
- **4 curated color palettes:** `moss`, `ember`, `dusk`, and `slate`.
- Subtle idle animations, bounded desktop wandering, and interactive petting reactions.

### 2. Gradual, Non-Punitive Moods
The monkey transitions smoothly between six moods based on your recent activity balance, focus sessions, idle time, and interactions:

| Mood | Trigger Context |
| :--- | :--- |
| **Happy** | Balanced day, completed focus sessions, or recent interactions |
| **Focused** | Active Pomodoro session or sustained deep-work app usage |
| **Curious** | Frequent context switching or exploring new tools/categories |
| **Sleepy** | Extended system idle time or late-night usage |
| **Bored** | Prolonged stretches of passive scrolling or entertainment |
| **Relaxed** | Rest periods, breaks, and calm steady pacing |

### 3. Monkey Focus Mode (Pomodoro)
- Built-in presets (`25/5`, `50/10`, `90/15`) plus fully customizable work/break intervals.
- During focus sessions, the monkey sits at a tiny pixel desk with an open book and a banana.
- Subtle celebration upon completion.
- Both completed and interrupted sessions are logged neutrally—and **never double-counted** against your active screen time.

### 4. Local, Private Activity Tracking
- Polls broad Windows foreground process names and idle duration locally into SQLite (`%LOCALAPPDATA%\DoomscrollMonkey\monkey.db`).
- **Optional in-memory browser classification:** Matches keywords (e.g., `GitHub`, `YouTube`) on the fly and immediately discards the raw string—window titles and URLs are **never written to disk**.
- Full user control: retroactive label reclassification, custom keyword rules, excluded apps (with optional history deletion), and instant pause/resume.

### 5. Daily & Weekly Reflections
- Honest, scannable summaries rendered with custom `QPainter` pixel-art charts:
  - Total active screen time
  - Category breakdown (work/learning vs. entertainment/social balance)
  - Focus session history
  - Top applications
  - 7-day rolling trend

---

## Screenshots

| Companion Palettes | 6 Gradual Moods |
| --- | --- |
| ![Companion Palettes](docs/screenshots/01_companion_palettes.png) | ![Moods Grid](docs/screenshots/02_moods_grid.png) |

| Focus Mode | Daily Report |
| --- | --- |
| ![Focus Mode](docs/screenshots/03_focus_mode.png) | ![Daily Report](docs/screenshots/04_daily_report.png) |

![Weekly Report](docs/screenshots/05_weekly_report.png)

## Requirements

- **OS:** Windows 10 or Windows 11
- **Python:** 3.12+
- **Dependencies:** `PySide6`, `psutil`

---

## Quick Start

```powershell
# 1. Clone the repository
git clone [https://github.com/](https://github.com/)sreeramvajjhala-arch/doomscroll-monkey.git
cd doomscroll-monkey

# 2. Install in editable mode (installs PySide6 and psutil)
pip install -e .

# 3. Launch Doomscroll Monkey
python -m doomscroll_monkey
```

> **Tip:** To run without keeping a terminal window open, launch it with `pythonw -m doomscroll_monkey`.

---

## Controls & Navigation

| Action | Result |
| :--- | :--- |
| **Drag** | Move the monkey anywhere on your desktop |
| **Left-click** | Open the quick popover (current mood, Focus start/pause, Pause Tracking, Reports) |
| **Double-click** | Pet the monkey |
| **Right-click** | Open the context menu (Reports, Focus, Categories, Settings, Hide/Show, Quit) |
| **System Tray Icon** | Access all menu actions even when the companion is hidden |

---

## Privacy & Data Guarantee

Doomscroll Monkey is built to be **private by architecture**, not just by policy.

- **Storage location:** `%LOCALAPPDATA%\DoomscrollMonkey\monkey.db`
- **What is stored:** Aggregated foreground process names, category labels, active/idle timestamps, and focus session logs.
- **What is NEVER collected or stored:**
  - Keystrokes or mouse movements
  - Screenshots or screen recordings
  - Clipboard contents or passwords
  - Raw window titles, URLs, or web page contents
  - Audio, microphone, or camera input

To erase all collected data, simply quit the application and delete `%LOCALAPPDATA%\DoomscrollMonkey\monkey.db`.

---

## Development & Testing

Install development dependencies (if not already installed) and run the test suite with `pytest`:

```powershell
python -m pytest -v
