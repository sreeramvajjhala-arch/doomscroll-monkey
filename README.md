# Doomscroll Monkey

A lightweight Windows desktop companion: a 32×32 pixel-art monkey that lives on your screen, develops gradual moods based on your day, works alongside you during Pomodoro focus sessions, and provides honest daily and weekly activity reflections.

## Features

- **Living Desktop Companion:** Frameless, always-on-top, crisp integer-scaled (`2x`/`3x`/`4x`) code-defined 32×32 pixel-art monkey with 4 color palettes (`moss`, `ember`, `dusk`, `slate`), natural idle animations, bounded desktop wandering, and petting reactions.
- **Gradual, Non-Punitive Moods:** Six moods (`Happy`, `Focused`, `Curious`, `Sleepy`, `Bored`, `Relaxed`) driven by recent activity balance, focus sessions, idle time, and interactions—no XP, streaks, guilt mechanics, or productivity scores.
- **Local, Private Activity Tracking:** Polls broad Windows foreground process names and idle time locally into SQLite (`%LOCALAPPDATA%\DoomscrollMonkey\monkey.db`). Optional in-memory browser keyword matching classifies sites (e.g., YouTube, GitHub) without ever storing raw window titles or URLs. Supports retroactive label reclassification, custom keyword rules, excluded apps (with optional history deletion), and instant pause/resume.
- **Monkey Focus Mode:** Pomodoro timer (`25/5`, `50/10`, `90/15`, or custom) where the monkey sits at a pixel desk with an open book and banana, celebrates subtly on completion, and records both completed and interrupted sessions neutrally without double-counting against screen time.
- **Daily & Weekly Reports:** Honest summaries (active screen time, category breakdown, work/learning vs. entertainment/social balance, focus history, top apps, and 7-day trend) rendered with custom `QPainter` pixel charts.

## Requirements

- Windows 10/11
- Python 3.12+
- Dependencies: `PySide6`, `psutil`

## Quick Start

```powershell
# Install dependencies (or editable install)
pip install -e .

# Run Doomscroll Monkey
python -m doomscroll_monkey
```

### Controls
- **Drag** the monkey anywhere on screen.
- **Left-click** for the quick popover (current mood, Focus start/pause, Pause Tracking, Reports).
- **Double-click** to pet the monkey.
- **Right-click** or use the **system tray icon** for Reports, Focus, Categories, Settings, Hide/Show, or Quit.

## Running Tests

```powershell
python -m pytest -v
```

## Privacy

All data stays local in `%LOCALAPPDATA%\DoomscrollMonkey\monkey.db`. Doomscroll Monkey never collects keystrokes, screenshots, clipboard contents, passwords, page contents, raw window titles, or audio/camera input.
