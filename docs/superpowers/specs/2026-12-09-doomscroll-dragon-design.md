# Doomscroll Dragon — Design Document

**Date:** 2026-12-09  
**Status:** Approved  
**Target Location:** `C:\Users\dell\.gemini\antigravity\scratch\doomscroll-dragon`

---

## 1. Intent & Why

Doomscroll Dragon is a lightweight Windows desktop companion: a small 2D pixel-art dragon that lives on your screen, develops gradual moods reflecting the shape of your day, accompanies you during focused work, and offers honest daily/weekly reflections on your digital habits.

The dragon is the heart of the product—not a gimmick bolted onto a time tracker. People should enjoy having it on their desktop even when they are not actively using its focus timer or reports.

---

## 2. Goals, Non-Goals & Anti-Goals

### Goals
- **A living desktop companion:** Crisp, expressive pixel-art dragon with natural idle animations, autonomous behavior, and gentle reactions.
- **Gradual, understandable moods:** Moods (`Happy`, `Focused`, `Curious`, `Sleepy`, `Bored`, `Relaxed`) shift smoothly based on recent activity balance, focus sessions, rest, and simple user interaction.
- **Private, local activity awareness:** Lightweight Windows tracking that categorizes broad app and browser-site activity locally with full user control.
- **Connected Pomodoro Focus Mode:** Configurable focus/break sessions where the dragon visibly works alongside you and celebrates subtly on completion.
- **Honest reflection reports:** Clear daily and weekly summaries with simple, pixel-styled visualizations—no invented data and no double-counting.
- **Unobtrusive UX:** Lightweight footprint, drag-anywhere placement, quick popover, system tray controls, and sensible personalization.

### Non-Goals (Out of Scope for MVP)
- AI companion / conversational assistant.
- XP, leveling, skill trees, evolution, currency, collectibles, or room-building.
- Task management / to-do lists.
- Accounts, cloud sync, multiplayer, social feeds, or leaderboards.

### Anti-Goals (Failure Conditions Even If Technically Working)
- **Guilt or punishment mechanics:** Never penalize inactivity, entertainment, breaks, or interrupted focus sessions.
- **Judgmental scoring:** Never display arbitrary "productivity scores" or scold the user.
- **Invasive monitoring:** Never collect keystrokes, screenshots, clipboard contents, passwords, private messages, browser page contents, raw window titles/URLs, typed text, or mic/camera data.
- **Static or distracting pet:** A lifeless static sprite misses the point; an overly hyperactive widget that steals focus or CPU ruins desktop usability.

---

## 3. Constraints

- **Platform & Runtime:** Windows desktop; Python 3.14, PySide6 6.11, `psutil` 7.2, SQLite (standard library `sqlite3`), Win32 APIs via `ctypes`.
- **Art Pipeline:** Code-defined 32×32 pixel-art sprites rendered via nearest-neighbor scaling (no external asset pipeline or blurry antialiasing).
- **Privacy Boundary:** Local-only SQLite storage. Browser window titles are inspected strictly in memory against a local keyword list and immediately discarded; only the matched label (e.g., `YouTube`, `GitHub`) or process name is stored. Users can disable title matching completely, exclude specific apps, or pause tracking at any time.
- **Performance:** Minimal CPU/memory usage; low-frequency activity polling (every few seconds) and batched SQLite writes.

---

## 4. Approaches Considered

We evaluated two viable approaches (ruling out a separate background daemon + IPC UI process as unnecessary operational overhead for a personal tray-resident desktop app):

1. **Approach 1: Single-process PySide6 with decoupled core modules & custom `QPainter` charts *(Selected)***
   - Pure-Python core modules (`sprites`, `behavior`, `mood`, `tracker`, `focus`, `reports`, `storage`) with zero Qt imports, paired with a thin PySide6 UI layer.
   - `QTimer`-driven animation/behavior loop and low-frequency Win32 polling loop in one process.
   - Custom `QPainter` pixel-styled charts in the Reports window.
   - *Tradeoffs:* Smallest footprint, cohesive pixel-art visual language, easy unit testing with `pytest` without a GUI, and simplest packaging. Relies on fast, batched SQLite writes so the UI thread stays smooth.

2. **Approach 2: Dedicated tracker `QThread` + `QtCharts` / `matplotlib`**
   - Isolates Win32 polling and DB writes on a worker thread and uses an external plotting library for reports.
   - *Tradeoffs:* Strict thread isolation and richer out-of-the-box chart widgets, at the cost of thread-safety/SQLite coordination complexity and heavier, corporate-looking charts that clash with the pixel-art aesthetic.

**Why Approach 1:** It directly serves the product philosophy—lightweight, cohesive, maintainable, and testable without unnecessary concurrency or heavy chart dependencies.

---

## 5. System Design

### 5.1 Module Architecture

```
doomscroll_dragon/
  core/
    models.py          # Dataclasses & enums (Mood, Category, ActivitySpan, FocusSession, Settings)
    sprites.py         # 32x32 code-defined pixel grids, palettes, animation definitions
    mood.py            # Gradual mood engine (inputs -> mood state with hysteresis)
    behavior.py        # Autonomous dragon behavior & animation state machine
    classifier.py      # Process + local browser keyword -> label & category rules
    tracker.py         # Win32 foreground window + idle polling & span aggregation
    focus.py           # Pomodoro session state machine (work/break, pause/resume/end)
    storage.py         # SQLite schema, migrations, and repository methods
    reports.py         # Daily & weekly report aggregation queries
  ui/
    sprite_renderer.py # Converts core pixel grids + palette to crisp nearest-neighbor QPixmaps
    dragon_widget.py   # Frameless, transparent, always-on-top draggable desktop pet
    quick_popover.py   # Compact pixel-styled popup beside dragon (mood, focus, pause tracking)
    tray.py            # System tray icon & context menu
    main_window.py     # Tabbed companion window (Reports, Focus, Categories, Settings)
    charts.py          # Custom QPainter pixel-styled category bars & 7-day trend chart
    sound.py           # Optional subtle retro sound effects (mutable)
  app.py               # Application wiring, QTimer loops, clean shutdown
  main.py              # Entry point
```

All `core/` modules are pure Python (no `PySide6` imports) so every state machine, classifier rule, storage query, and report calculation can be unit-tested cleanly with `pytest`.

### 5.2 Pixel-Art Sprite System (`core/sprites.py`, `ui/sprite_renderer.py`)
- **Format:** 32×32 character grids where each character maps to a semantic palette role (`outline`, `body`, `body_shadow`, `belly`, `wing`, `horn`, `eye`, `cheek`, `prop_primary`, `prop_secondary`, `transparent`).
- **Palettes:** 4 built-in color themes (e.g., *Moss* green, *Ember* coral/red, *Dusk* purple, *Slate* blue) selectable in Settings with zero extra sprite duplication.
- **Scaling:** Integer nearest-neighbor scaling (`2x` = 64px, `3x` = 96px, `4x` = 128px) so edges stay razor-sharp on high-DPI Windows displays.
- **Animation Set:**
  - `idle_breathe` (subtle chest/wing rise, 2–4 frames)
  - `idle_blink` (eye blink frames)
  - `look_around` (curious head/eye shift left/right)
  - `walk` (4-frame waddle, horizontally flippable for left/right movement)
  - `sleep` (curled up with gentle pixel `z` float)
  - `focus_work` (dragon perched at a tiny pixel desk/open book, occasional page turn or quill/paw tap)
  - `celebrate` (subtle happy hop + tiny pixel sparkle/flame puff)
  - `pet_react` (happy squint + little heart/sparkle)
  - Mood-tinted idle variants or subtle facial expression overlays (`Happy`, `Focused`, `Curious`, `Sleepy`, `Bored`, `Relaxed`).

### 5.3 Autonomous Behavior & Mood Engine (`core/behavior.py`, `core/mood.py`)
- **Moods:** `Happy`, `Focused`, `Curious`, `Sleepy`, `Bored`, `Relaxed`.
- **Mood Inputs:**
  - Active Focus session → gently steers toward `Focused`.
  - Focus session just completed → brief boost toward `Happy`, then settles to `Relaxed`.
  - Recent 60–90 minutes of categorized activity balance (e.g., sustained Work/Learning/Creative → `Focused` or `Curious`; long stretches of Entertainment/Social → gently shifts toward `Relaxed` or `Bored`, never angry or sad).
  - Idle time or late-night hours → drifts toward `Sleepy`.
  - User petting/interaction → small warm bump toward `Happy`.
- **Gradualism:** Mood updates are evaluated on a rolling window with hysteresis / minimum dwell time so the dragon never flickers rapidly between moods.
- **Autonomous Behavior:**
  - Weighted random transitions between resting, breathing, blinking, looking around, occasional short walks (bounded within the current monitor's work area, avoiding covering the center of the screen), and napping when `Sleepy` or user is `Idle`.
  - Users can toggle wandering off ("stay put") or choose calmer animation frequency in Settings.

### 5.4 Local Activity Tracking & Classification (`core/tracker.py`, `core/classifier.py`)
- **Polling:** Runs on a 3-second `QTimer` when tracking is active.
- **Win32 Signals (via `ctypes` + `psutil`):**
  - `GetLastInputInfo`: if elapsed idle time ≥ configurable threshold (default 5 minutes), records `Idle` (without inspecting active windows).
  - `GetForegroundWindow` + `GetWindowThreadProcessId` + `psutil.Process(pid).name()`: gets the foreground process executable name (e.g., `Code.exe`, `chrome.exe`).
  - `GetWindowTextW` (only when the foreground process is a known browser AND browser keyword matching is enabled): checked locally in memory against user-configurable keyword rules (case-insensitive substring match). Only the matched canonical label (e.g., `YouTube`, `GitHub`) is kept; the raw window title is never stored or logged.
- **Categories:** `Work`, `Learning`, `Entertainment`, `Social`, `Creative`, `Idle`, `Unknown`.
- **User Control:**
  - Reclassify any observed app/site label to any category — applies **retroactively** to existing `activity_spans` for that `app_label` (and any active in-memory span), immediately updating Reports and the Mood rolling window.
  - Add, edit, or delete browser keyword rules — new keyword rules apply **going forward only** (since raw window titles are never stored).
  - Exclude apps completely — applies **going forward** (immediately stops recording that process), with an **optional delete** prompt/checkbox to also remove past recorded spans for that app from `activity_spans`.
  - Pause/resume tracking from the quick popover, tray menu, or Settings.
  - Toggle browser title keyword matching on/off in Settings.
- **Span Aggregation:** Contiguous ticks with the same `(app_label, category)` are merged into a single in-memory `ActivitySpan(started_at, ended_at, app_label, category)` and flushed to SQLite on change, every 30 seconds, and on app exit.

### 5.5 Dragon Focus Mode (`core/focus.py`)
- **Presets & Custom:** Built-in presets `25/5`, `50/10`, `90/15`, plus custom work and break durations.
- **Lifecycle:** `Idle` → `Focusing` (pauseable) → `Break` (optional/skippable) → `Idle`.
- **Dragon Integration:** Starting a session transitions the dragon into `focus_work`; pausing shows it resting/looking up; completing triggers `celebrate` (plus an optional gentle notification/sound) and transitions to a relaxed break pose.
- **Non-Punitive Recording & No Double-Counting:**
  - Every session is saved in `focus_sessions` with `status = 'completed'` or `'interrupted'` and `actual_seconds`. Interrupted sessions carry zero penalties.
  - Activity tracking continues independently in `activity_spans` during Focus Mode. Reports never sum focus minutes and app activity minutes together; Focus sessions are reported as their own companion timeline alongside total active screen time.

### 5.6 Persistence (`core/storage.py`)
- **Location:** `%LOCALAPPDATA%\DoomscrollDragon\dragon.db` (configurable path for tests).
- **Tables:**
  - `activity_spans (id, started_at, ended_at, duration_seconds, app_label, category)`
  - `focus_sessions (id, started_at, ended_at, planned_seconds, actual_seconds, session_type, status)`
  - `classification_rules (id, match_type ['process'|'browser_keyword'], pattern, label, category, is_default)`
  - `excluded_apps (process_name PRIMARY KEY)`
  - `settings (key PRIMARY KEY, value_json)`
- **Data Control:** Settings includes an option to clear activity history or reset rules.

### 5.7 Daily & Weekly Reports (`core/reports.py`, `ui/charts.py`)
- **Daily View (selected day, default Today) & Weekly View (last 7 days):**
  - Total active screen time (excluding `Idle`).
  - Category breakdown (duration & share across Work, Learning, Entertainment, Social, Creative, Unknown) rendered with pixel-styled horizontal bars.
  - Broad balance summary (Work + Learning vs. Entertainment + Social) presented descriptively, never as a score.
  - Focus session summary: completed count, interrupted count, total focus time, longest uninterrupted focus session, and recent session list.
  - Top frequently used apps/labels.
  - 7-day trend chart (custom `QPainter` stacked/grouped pixel bars) showing how daily active time and categories shift across the week.
- **Integrity:** Empty days show zero/no data honestly—never interpolated or fabricated.

### 5.8 Desktop UI & Personalization (`ui/`)
- **Dragon Widget:** Frameless (`Qt.FramelessWindowHint`), always-on-top (`Qt.WindowStaysOnTopHint`), tool window (`Qt.Tool` so it doesn't clutter the taskbar), translucent background (`Qt.WA_TranslucentBackground`). Draggable with left-mouse drag; position persisted and clamped to available screen geometry on startup.
- **Quick Popover:** Left-clicking the dragon (without dragging) opens a compact, pixel-styled card anchored near the dragon showing: current mood & short status line, Focus timer quick start/pause/countdown, Pause Tracking toggle, and a button to open the main window.
- **Petting:** Double-clicking the dragon (or clicking a small pet action) plays the `pet_react` animation and optional soft sound.
- **System Tray & Right-Click Menu:** Show/Hide Dragon, Start Focus, Pause/Resume Tracking, Reports, Settings, Quit.
- **Main Window Tabs:**
  1. **Reports** (Today / This Week toggle, summaries, charts, top apps)
  2. **Focus** (preset/custom picker, live countdown, session history)
  3. **Categories** (table of seen apps & browser keyword rules with inline category dropdowns, add keyword rule, excluded apps list)
  4. **Settings** (dragon scale, color palette, wandering/animation level, sound effects toggle, subtle notification toggle, browser keyword matching toggle, idle threshold, clear local data)

---

## 6. Incremental Build Stages

1. **Stage 1 — Living Desktop Dragon:** Project setup, 32×32 code-defined sprites + palettes, crisp `QPixmap` renderer, autonomous behavior & idle animations, frameless draggable widget, quick popover, and system tray.
2. **Stage 2 — Tracking, Classification & Mood:** SQLite storage, Win32 foreground + idle tracker, process + local browser keyword classifier, gradual mood engine connected to the dragon's expressions/behavior, and Categories UI.
3. **Stage 3 — Dragon Focus Mode:** Pomodoro timer state machine, Focus UI & quick popover integration, dragon desk/book & celebration animations, and non-punitive session persistence.
4. **Stage 4 — Reports & Polish:** Daily/weekly report aggregations, custom `QPainter` pixel-styled charts, Settings & privacy controls, optional subtle sound/notifications, and end-to-end verification.

---

## 7. Left to the Builder

The implementation plan and builder have freedom to choose:
- Exact 32×32 pixel grid designs, frame timings, and RGB hex codes for the built-in dragon palettes.
- Exact mood-scoring weights, rolling-window duration, and hysteresis dwell intervals (as long as transitions are gradual and non-punitive).
- Initial seed list of common Windows app processes and browser keywords.
- Implementation of optional subtle sound effects (e.g., tiny generated retro WAV clips via Python's `wave` module or Qt `QSoundEffect`).
- Exact pixel-art QSS styling, typography, and layout spacing for the popover and companion window.
