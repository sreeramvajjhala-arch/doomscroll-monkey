# Doomscroll Dragon Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build Doomscroll Dragon, a lightweight Windows desktop pixel-art companion with gradual moods, local non-invasive activity tracking, Pomodoro focus sessions, and honest daily/weekly reflection reports.

**Architecture:** Single-process PySide6 desktop application with pure-Python `core/` domain modules (zero Qt imports, fully unit-testable with `pytest`) paired with a thin `ui/` layer featuring crisp integer-scaled 32×32 code-defined pixel sprites, `QTimer` runtime loops, SQLite persistence, and custom `QPainter` pixel-styled charts.

**Tech Stack:** Python 3.14, PySide6 6.11, `psutil` 7.2, SQLite (`sqlite3`), Win32 APIs via `ctypes`, `pytest` 9.0.

**Spec:** `docs/superpowers/specs/2026-12-09-doomscroll-dragon-design.md`

## Global Constraints

- Platform: Windows desktop; Python 3.14, PySide6 6.11, `psutil` 7.2, stdlib `sqlite3`, Win32 via `ctypes`. No external charting libraries (`matplotlib`, `QtCharts`) and no external image assets.
- Zero `PySide6` imports inside `doomscroll_dragon/core/`.
- Art: 32×32 code-defined pixel grids rendered with nearest-neighbor scaling (`2x`, `3x`, `4x` integer factors) and 4 built-in semantic palettes (`moss`, `ember`, `dusk`, `slate`).
- Privacy: Never collect or persist keystrokes, screenshots, clipboard, passwords, private messages, page contents, raw browser window titles/URLs, typed text, or mic/cam data. Browser titles are matched strictly in memory and discarded immediately.
- Philosophy: No XP, levels, streaks, guilt/punishment mechanics, or productivity scores. Interrupted focus sessions are recorded neutrally. Focus time is never double-counted with activity screen time.
- Reclassification & Exclusion: Reclassifying an observed `app_label` applies retroactively to `activity_spans` (and any active in-memory span); new browser keyword rules apply going forward only; excluding a process applies going forward with an optional delete of past spans.
- Local DB path: `%LOCALAPPDATA%\DoomscrollDragon\dragon.db` by default, overridable via path parameter for tests.

## Review Focus

1. **Spans crossing midnight** (e.g., `23:50`–`00:15`): Daily and Weekly reports must clip spans cleanly to each day's `[00:00, 24:00)` boundary without dropping or duplicating seconds → pinned in Task 6 (`test_midnight_crossing_span_clipped_to_day_boundaries`).
2. **Win32 `AccessDenied` / `NoSuchProcess` / null `HWND`**: Polling an elevated system window or transient process must never raise or corrupt the active span; skip the tick cleanly → pinned in Task 4 (`test_tracker_handles_probe_errors_and_empty_process_gracefully`).
3. **Saved dragon position off-screen (disconnected monitor / resolution change)**: On startup or move, coordinates outside available screen geometry must clamp inside the visible work area → pinned in Task 7 (`test_dragon_widget_clamps_offscreen_position_into_work_area`).
4. **Raw browser window titles leaking into persistence**: Even when a browser title contains private text, `ActivitySpan.app_label` must store only the matched canonical label or browser executable name, never the raw title → pinned in Task 4 (`test_raw_browser_title_never_persisted_in_span`).
5. **Reclassifying the currently active app mid-span**: Updating the category of the app currently being tracked must update both SQLite rows and the tracker's in-memory active span so the next flush does not overwrite with the old category → pinned in Task 4 (`test_reclassifying_active_app_updates_in_memory_span`).

---

## File Structure

- `pyproject.toml`: Project metadata, package discovery, `pytest` config.
- `doomscroll_dragon/__init__.py`, `doomscroll_dragon/__main__.py`: Package entry.
- `doomscroll_dragon/core/models.py`: Enums (`Mood`, `Category`, `AnimationName`, `FocusPhase`, `FocusStatus`) and dataclasses (`ActivitySpan`, `FocusSession`, `ClassificationRule`, `AppSettings`, `DailyReport`, `WeeklyReport`, `DailyTrendPoint`).
- `doomscroll_dragon/core/sprites.py`: Semantic palette definitions (`PALETTES`), 32×32 code-defined sprite frames (`ANIMATIONS`), mood expression overlays, and validation helpers.
- `doomscroll_dragon/core/mood.py`: `MoodEngine` computing gradual moods with rolling-window balance and hysteresis.
- `doomscroll_dragon/core/behavior.py`: `BehaviorController` autonomous state machine for animations, wandering bounds, focus poses, and petting reactions.
- `doomscroll_dragon/core/storage.py`: `Storage` SQLite schema, seed rules, span/focus/rule/exclusion/settings CRUD, retroactive reclassification, and optional-delete exclusion.
- `doomscroll_dragon/core/classifier.py`: `ActivityClassifier` resolving process + optional in-memory browser title keyword matching.
- `doomscroll_dragon/core/tracker.py`: `SystemProbe` protocol, `Win32SystemProbe` (`ctypes` + `psutil`), and `ActivityTracker` (idle detection, span merging, periodic flush, pause/resume).
- `doomscroll_dragon/core/focus.py`: `FocusController` Pomodoro state machine (`25/5`, `50/10`, `90/15`, custom) with non-punitive persistence.
- `doomscroll_dragon/core/reports.py`: `ReportService` daily/weekly honest aggregations with midnight span clipping and zero double-counting.
- `doomscroll_dragon/ui/theme.py`: Shared pixel-art color constants, category colors, and Qt stylesheet (`PIXEL_QSS`).
- `doomscroll_dragon/ui/sprite_renderer.py`: `SpriteRenderer` compiling 32×32 pixel grids + palette + integer scale + flip to cached `QPixmap`s.
- `doomscroll_dragon/ui/dragon_widget.py`: `DragonWidget` frameless, transparent, always-on-top draggable pet widget.
- `doomscroll_dragon/ui/quick_popover.py`: `QuickPopover` compact mood/focus/tracking card anchored near the dragon.
- `doomscroll_dragon/ui/tray.py`: `DragonTrayIcon` system tray icon and context menu.
- `doomscroll_dragon/ui/sound.py`: `SoundPlayer` optional subtle retro synthesized WAV effects.
- `doomscroll_dragon/ui/charts.py`: Custom `QPainter` `CategoryBarChartWidget` and `WeeklyTrendChartWidget`.
- `doomscroll_dragon/ui/main_window.py`: Tabbed `MainWindow` (Reports, Focus, Categories, Settings).
- `doomscroll_dragon/app.py`: `DoomscrollDragonApp` wiring all core/UI components, `QTimer` loops, and clean shutdown.
- `doomscroll_dragon/main.py`: CLI/GUI entry point.

---

### Task 1: Project Scaffolding, Core Models & Pixel-Art Sprite Definitions

**Files:**
- Create: `pyproject.toml`
- Create: `doomscroll_dragon/__init__.py`
- Create: `doomscroll_dragon/core/__init__.py`
- Create: `doomscroll_dragon/core/models.py`
- Create: `doomscroll_dragon/core/sprites.py`
- Test: `tests/test_sprites.py`

**Interfaces:**
- Consumes: None (foundation task).
- Produces:
  - `doomscroll_dragon.core.models`: `Mood` (`HAPPY`, `FOCUSED`, `CURIOUS`, `SLEEPY`, `BORED`, `RELAXED`), `Category` (`WORK`, `LEARNING`, `ENTERTAINMENT`, `SOCIAL`, `CREATIVE`, `IDLE`, `UNKNOWN`), `AnimationName` (`IDLE_BREATHE`, `IDLE_BLINK`, `LOOK_AROUND`, `WALK`, `SLEEP`, `FOCUS_WORK`, `CELEBRATE`, `PET_REACT`), `FocusPhase` (`IDLE`, `FOCUSING`, `PAUSED`, `BREAK`), `FocusStatus` (`COMPLETED`, `INTERRUPTED`), dataclasses `ActivitySpan`, `FocusSession`, `ClassificationRule`, `AppSettings`, `DailyTrendPoint`, `FocusSummary`, `DailyReport`, `WeeklyReport`.
  - `doomscroll_dragon.core.sprites`: `SPRITE_SIZE = 32`, `PALETTES: dict[str, dict[str, str]]` (`"moss"`, `"ember"`, `"dusk"`, `"slate"`), `AnimationSpec(frames: tuple[tuple[str, ...], ...], frame_ms: int, loop: bool)`, `get_animation(name: AnimationName, mood: Mood = Mood.RELAXED) -> AnimationSpec`, `get_palette(name: str) -> dict[str, str]`, `GLYPH_ROLES: dict[str, str]`.

- [ ] **Step 1: Initialize git repo and create `pyproject.toml` and package `__init__.py` files**

Run in `C:\Users\dell\.gemini\antigravity\scratch\doomscroll-dragon`: `git init` and create `pyproject.toml` with package `doomscroll_dragon`, Python `>=3.12`, dependencies `PySide6`, `psutil`, and `[tool.pytest.ini_options] testpaths = ["tests"]`. Add `.gitignore` ignoring `__pycache__/`, `.pytest_cache/`, `*.pyc`, `*.db`.

- [ ] **Step 2: Write failing tests in `tests/test_sprites.py`**

```python
from doomscroll_dragon.core.models import AnimationName, Category, Mood
from doomscroll_dragon.core.sprites import (
    GLYPH_ROLES,
    PALETTES,
    SPRITE_SIZE,
    get_animation,
    get_palette,
)


def test_all_animations_are_strictly_32x32_with_valid_glyphs():
    for anim_name in AnimationName:
        spec = get_animation(anim_name)
        assert len(spec.frames) >= 1
        assert spec.frame_ms > 0
        for frame in spec.frames:
            assert len(frame) == SPRITE_SIZE
            for row in frame:
                assert len(row) == SPRITE_SIZE
                for ch in row:
                    assert ch in GLYPH_ROLES


def test_all_four_palettes_cover_every_non_transparent_role():
    assert set(PALETTES.keys()) == {"moss", "ember", "dusk", "slate"}
    required_roles = {role for role in GLYPH_ROLES.values() if role != "transparent"}
    for name in PALETTES:
        palette = get_palette(name)
        assert required_roles.issubset(palette.keys())


def test_mood_variants_return_valid_frames():
    for mood in Mood:
        spec = get_animation(AnimationName.IDLE_BREATHE, mood=mood)
        assert len(spec.frames) >= 2
        assert all(len(f) == 32 for f in spec.frames)
```

- [ ] **Step 3: Run test to verify it fails**

Run: `python -m pytest tests/test_sprites.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'doomscroll_dragon.core.models'`.

- [ ] **Step 4: Implement `doomscroll_dragon/core/models.py`**

Define all enums (`str, Enum`) and dataclasses listed in **Produces**. `AppSettings` defaults: `scale=3`, `palette="moss"`, `allow_wandering=True`, `calm_mode=False`, `sound_enabled=False`, `notifications_enabled=True`, `browser_keyword_matching=True`, `idle_threshold_seconds=300`, `poll_interval_seconds=3`, `tracking_paused=False`, `dragon_x=None`, `dragon_y=None`, `default_focus_minutes=25`, `default_break_minutes=5`.

- [ ] **Step 5: Implement `doomscroll_dragon/core/sprites.py`**

Define `GLYPH_ROLES` mapping single characters (`.` transparent, `#` outline, `b` body, `s` body_shadow, `l` belly, `w` wing, `h` horn, `e` eye, `c` cheek, `p` prop_primary, `q` prop_secondary), the 4 semantic `PALETTES` (`moss`, `ember`, `dusk`, `slate`), and expressive, charming 32×32 pixel-art dragon frames for every `AnimationName` (including a tiny open book/desk for `FOCUS_WORK`, floating pixel `z` for `SLEEP`, 4-frame waddle for `WALK`, happy squint + sparkle/heart for `PET_REACT` and `CELEBRATE`, and mood-specific eye/cheek tweaks for `IDLE_BREATHE` across all 6 `Mood`s). Keep zero Qt imports.

- [ ] **Step 6: Run tests to verify they pass**

Run: `python -m pytest tests/test_sprites.py -v`
Expected: PASS (3 passed).

- [ ] **Step 7: Commit**

```powershell
git add pyproject.toml .gitignore docs/ doomscroll_dragon/ tests/test_sprites.py
git commit -m "feat: scaffold project, core models, and 32x32 pixel-art dragon sprites"
```

---

### Task 2: Autonomous Dragon Behavior State Machine & Mood Engine

**Files:**
- Create: `doomscroll_dragon/core/mood.py`
- Create: `doomscroll_dragon/core/behavior.py`
- Test: `tests/test_mood.py`
- Test: `tests/test_behavior.py`

**Interfaces:**
- Consumes: `Mood`, `Category`, `AnimationName`, `ActivitySpan`, `AppSettings` from `doomscroll_dragon.core.models`.
- Produces:
  - `doomscroll_dragon.core.mood`: `MoodSnapshot(mood: Mood, reason: str)`, `MoodEngine(min_dwell_seconds: int = 180)` with `.evaluate(now: datetime, recent_spans: list[ActivitySpan], focus_active: bool, recently_completed_focus: bool, is_idle: bool, petted_recently: bool) -> MoodSnapshot` and `.record_pet(now: datetime) -> None`.
  - `doomscroll_dragon.core.behavior`: `WorkArea(x: int, y: int, width: int, height: int)`, `DragonRenderState(animation: AnimationName, frame_index: int, mood: Mood, facing_left: bool, x: int, y: int)`, `BehaviorController(x: int, y: int, sprite_px: int, rng: random.Random | None = None)` with `.tick(dt_ms: int, mood: Mood, focus_active: bool, is_idle: bool, settings: AppSettings, work_area: WorkArea) -> DragonRenderState`, `.trigger_pet() -> None`, `.trigger_celebrate() -> None`, `.set_position(x: int, y: int) -> None`, `.set_sprite_px(px: int) -> None`.

- [ ] **Step 1: Write failing tests in `tests/test_mood.py` and `tests/test_behavior.py`**

```python
# tests/test_mood.py
from datetime import datetime, timedelta
from doomscroll_dragon.core.models import ActivitySpan, Category, Mood
from doomscroll_dragon.core.mood import MoodEngine


def test_active_focus_steers_mood_to_focused():
    engine = MoodEngine(min_dwell_seconds=0)
    snap = engine.evaluate(
        now=datetime(2026, 12, 9, 14, 0),
        recent_spans=[],
        focus_active=True,
        recently_completed_focus=False,
        is_idle=False,
        petted_recently=False,
    )
    assert snap.mood == Mood.FOCUSED


def test_hysteresis_prevents_rapid_mood_flicker():
    engine = MoodEngine(min_dwell_seconds=300)
    t0 = datetime(2026, 12, 9, 14, 0)
    s1 = engine.evaluate(t0, [], False, False, True, False)
    assert s1.mood == Mood.SLEEPY
    # 30 seconds later, non-override signal should not flicker immediately
    spans = [ActivitySpan(t0, t0 + timedelta(minutes=20), "Code.exe", Category.WORK)]
    s2 = engine.evaluate(t0 + timedelta(seconds=30), spans, False, False, False, False)
    assert s2.mood == Mood.SLEEPY
    # After min_dwell_seconds, mood transitions cleanly
    s3 = engine.evaluate(t0 + timedelta(seconds=301), spans, False, False, False, False)
    assert s3.mood in {Mood.FOCUSED, Mood.CURIOUS}


def test_long_entertainment_is_gentle_never_punitive():
    engine = MoodEngine(min_dwell_seconds=0)
    t0 = datetime(2026, 12, 9, 16, 0)
    spans = [ActivitySpan(t0 - timedelta(minutes=75), t0, "YouTube", Category.ENTERTAINMENT)]
    snap = engine.evaluate(t0, spans, False, False, False, False)
    assert snap.mood in {Mood.RELAXED, Mood.BORED}
```

```python
# tests/test_behavior.py
import random
from doomscroll_dragon.core.behavior import BehaviorController, WorkArea
from doomscroll_dragon.core.models import AnimationName, AppSettings, Mood


def test_focus_active_switches_to_focus_work_animation():
    ctrl = BehaviorController(x=500, y=500, sprite_px=96, rng=random.Random(1))
    state = ctrl.tick(100, Mood.FOCUSED, True, False, AppSettings(), WorkArea(0, 0, 1920, 1080))
    assert state.animation == AnimationName.FOCUS_WORK


def test_stationary_setting_prevents_wandering():
    ctrl = BehaviorController(x=500, y=500, sprite_px=96, rng=random.Random(42))
    settings = AppSettings(allow_wandering=False)
    area = WorkArea(0, 0, 1920, 1080)
    for _ in range(200):
        state = ctrl.tick(100, Mood.CURIOUS, False, False, settings, area)
        assert (state.x, state.y) == (500, 500)


def test_pet_and_celebrate_trigger_temporary_reactions():
    ctrl = BehaviorController(x=500, y=500, sprite_px=96, rng=random.Random(1))
    area = WorkArea(0, 0, 1920, 1080)
    ctrl.trigger_pet()
    state = ctrl.tick(50, Mood.RELAXED, False, False, AppSettings(), area)
    assert state.animation == AnimationName.PET_REACT
    ctrl.trigger_celebrate()
    state2 = ctrl.tick(50, Mood.HAPPY, False, False, AppSettings(), area)
    assert state2.animation == AnimationName.CELEBRATE
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_mood.py tests/test_behavior.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/core/mood.py`**

Implement `MoodEngine` with rolling-window category weighting, immediate responsiveness for explicit events (`focus_active`, `recently_completed_focus`, `petted_recently`), gradual hysteresis (`min_dwell_seconds`) for ambient activity/idle transitions, late-night sleepiness (`23:00`–`05:00`), and warm non-judgmental flavor reasons.

- [ ] **Step 4: Implement `doomscroll_dragon/core/behavior.py`**

Implement `BehaviorController` managing current animation, frame timer, horizontal facing, temporary reactions (`PET_REACT`, `CELEBRATE`), `FOCUS_WORK` override, `SLEEP` when idle/sleepy, and gentle bounded wandering within `WorkArea` (clamping `x` to `[area.x, area.x + area.width - sprite_px]` and `y` to `[area.y, area.y + area.height - sprite_px]`, disabled when `settings.allow_wandering` is `False`).

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_mood.py tests/test_behavior.py -v`
Expected: PASS (6 passed).

- [ ] **Step 6: Commit**

```powershell
git add doomscroll_dragon/core/mood.py doomscroll_dragon/core/behavior.py tests/test_mood.py tests/test_behavior.py
git commit -m "feat: add gradual mood engine and autonomous dragon behavior controller"
```

---

### Task 3: SQLite Persistence Layer (`Storage`)

**Files:**
- Create: `doomscroll_dragon/core/storage.py`
- Test: `tests/test_storage.py`

**Interfaces:**
- Consumes: `ActivitySpan`, `FocusSession`, `ClassificationRule`, `AppSettings`, `Category`, `FocusStatus` from `doomscroll_dragon.core.models`.
- Produces:
  - `default_db_path() -> Path` (resolves `%LOCALAPPDATA%\DoomscrollDragon\dragon.db`).
  - `Storage(db_path: Path | str | None = None)` with:
    - `.close() -> None`
    - `.upsert_activity_span(span: ActivitySpan) -> int` (returns row `id`; updates existing row if `span.id` is set)
    - `.get_activity_spans(start: datetime, end: datetime) -> list[ActivitySpan]` (returns all spans overlapping `[start, end)`)
    - `.get_observed_app_labels() -> list[tuple[str, Category]]`
    - `.reclassify_app_label(app_label: str, new_category: Category) -> int` (updates/inserts rule and retroactively runs `UPDATE activity_spans SET category = ? WHERE app_label = ?`, returning updated row count)
    - `.list_rules() -> list[ClassificationRule]`
    - `.add_rule(match_type: str, pattern: str, label: str, category: Category) -> int`
    - `.delete_rule(rule_id: int) -> None`
    - `.list_excluded_apps() -> set[str]`
    - `.exclude_app(process_name: str, delete_history: bool = False) -> int` (adds to `excluded_apps`; if `delete_history=True`, deletes matching spans and returns deleted count)
    - `.unexclude_app(process_name: str) -> None`
    - `.record_focus_session(session: FocusSession) -> int`
    - `.get_focus_sessions(start: datetime, end: datetime) -> list[FocusSession]`
    - `.load_settings() -> AppSettings`
    - `.save_settings(settings: AppSettings) -> None`
    - `.clear_activity_history() -> None`

- [ ] **Step 1: Write failing tests in `tests/test_storage.py`**

```python
from datetime import datetime, timedelta
from doomscroll_dragon.core.models import (
    ActivitySpan,
    AppSettings,
    Category,
    FocusSession,
    FocusStatus,
)
from doomscroll_dragon.core.storage import Storage


def test_storage_persists_spans_and_retroactively_reclassifies(tmp_path):
    store = Storage(tmp_path / "test.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    span_id = store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=15), "YouTube", Category.UNKNOWN))
    assert span_id > 0

    updated = store.reclassify_app_label("YouTube", Category.LEARNING)
    assert updated == 1
    spans = store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1))
    assert spans[0].category == Category.LEARNING
    store.close()


def test_exclude_app_going_forward_vs_optional_delete(tmp_path):
    store = Storage(tmp_path / "test.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=10), "keepass.exe", Category.UNKNOWN))
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=5), "secret.exe", Category.UNKNOWN))

    deleted_none = store.exclude_app("keepass.exe", delete_history=False)
    assert deleted_none == 0
    assert "keepass.exe" in store.list_excluded_apps()
    assert len(store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1))) == 2

    deleted_one = store.exclude_app("secret.exe", delete_history=True)
    assert deleted_one == 1
    labels = [s.app_label for s in store.get_activity_spans(t0 - timedelta(hours=1), t0 + timedelta(hours=1))]
    assert "secret.exe" not in labels
    assert "keepass.exe" in labels
    store.close()


def test_focus_sessions_and_settings_roundtrip(tmp_path):
    store = Storage(tmp_path / "test.db")
    t0 = datetime(2026, 12, 9, 11, 0)
    store.record_focus_session(
        FocusSession(t0, t0 + timedelta(minutes=25), 1500, 1500, "focus", FocusStatus.COMPLETED)
    )
    sessions = store.get_focus_sessions(t0 - timedelta(hours=1), t0 + timedelta(hours=1))
    assert len(sessions) == 1
    assert sessions[0].status == FocusStatus.COMPLETED

    s = AppSettings(scale=4, palette="ember", allow_wandering=False)
    store.save_settings(s)
    loaded = store.load_settings()
    assert (loaded.scale, loaded.palette, loaded.allow_wandering) == (4, "ember", False)
    store.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_storage.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/core/storage.py`**

Create tables `activity_spans`, `focus_sessions`, `classification_rules`, `excluded_apps`, `settings` with indexes on `activity_spans(started_at, ended_at)` and `focus_sessions(started_at)`. Enable SQLite WAL mode. Seed sensible default process rules (e.g. `code.exe`, `pycharm64.exe`, `windowsterminal.exe`, `notion.exe`, `obsidian.exe`, `figma.exe`, `blender.exe`, `spotify.exe`, `discord.exe`, `slack.exe`, `teams.exe`) and default browser keyword rules (`YouTube`, `GitHub`, `Stack Overflow`, `Reddit`, `Twitch`, `Netflix`, `Wikipedia`, `Docs`, `Figma`, `Coursera`, `Khan Academy`) idempotently only when `classification_rules` is empty.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_storage.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```powershell
git add doomscroll_dragon/core/storage.py tests/test_storage.py
git commit -m "feat: add SQLite storage layer with retroactive reclassification and optional-delete exclusion"
```

---

### Task 4: Local Activity Classifier & Win32 Tracker

**Files:**
- Create: `doomscroll_dragon/core/classifier.py`
- Create: `doomscroll_dragon/core/tracker.py`
- Test: `tests/test_classifier.py`
- Test: `tests/test_tracker.py`

**Interfaces:**
- Consumes: `ActivitySpan`, `Category`, `ClassificationRule`, `AppSettings` from `doomscroll_dragon.core.models`; `Storage` from `doomscroll_dragon.core.storage`.
- Produces:
  - `doomscroll_dragon.core.classifier`: `KNOWN_BROWSERS: frozenset[str]`, `ClassificationResult(app_label: str, category: Category, excluded: bool)`, `ActivityClassifier` with `.classify(process_name: str, window_title: str | None, rules: list[ClassificationRule], excluded_apps: set[str], browser_keyword_matching: bool) -> ClassificationResult`.
  - `doomscroll_dragon.core.tracker`: `ForegroundSnapshot(process_name: str | None, window_title: str | None, idle_seconds: float)`, `SystemProbe` protocol (`.sample(include_window_title: bool) -> ForegroundSnapshot`), `Win32SystemProbe`, and `ActivityTracker(storage: Storage, probe: SystemProbe, classifier: ActivityClassifier | None = None)` with `.poll(now: datetime, settings: AppSettings) -> ActivitySpan | None`, `.flush() -> None`, `.on_label_reclassified(app_label: str, new_category: Category) -> None`, `.current_span: ActivitySpan | None`.

- [ ] **Step 1: Write failing tests in `tests/test_classifier.py` and `tests/test_tracker.py`**

```python
# tests/test_classifier.py
from doomscroll_dragon.core.classifier import ActivityClassifier
from doomscroll_dragon.core.models import Category, ClassificationRule


def test_browser_keyword_match_discards_raw_title():
    clf = ActivityClassifier()
    rules = [
        ClassificationRule(1, "browser_keyword", "youtube", "YouTube", Category.ENTERTAINMENT, True),
    ]
    res = clf.classify(
        "chrome.exe",
        "Private Playlist - Secret Title - YouTube - Google Chrome",
        rules,
        set(),
        browser_keyword_matching=True,
    )
    assert res.app_label == "YouTube"
    assert res.category == Category.ENTERTAINMENT
    assert "Secret" not in res.app_label


def test_browser_keyword_matching_disabled_uses_process_name():
    clf = ActivityClassifier()
    rules = [
        ClassificationRule(1, "browser_keyword", "youtube", "YouTube", Category.ENTERTAINMENT, True),
    ]
    res = clf.classify("chrome.exe", "Lo-Fi - YouTube - Google Chrome", rules, set(), browser_keyword_matching=False)
    assert res.app_label == "chrome.exe"
    assert res.category == Category.UNKNOWN
```

```python
# tests/test_tracker.py
from datetime import datetime, timedelta
from doomscroll_dragon.core.models import AppSettings, Category
from doomscroll_dragon.core.storage import Storage
from doomscroll_dragon.core.tracker import ActivityTracker, ForegroundSnapshot


class FakeProbe:
    def __init__(self, snapshots):
        self._snapshots = list(snapshots)
        self.raise_error = False

    def sample(self, include_window_title: bool) -> ForegroundSnapshot:
        if self.raise_error:
            raise PermissionError("AccessDenied")
        return self._snapshots.pop(0)


def test_raw_browser_title_never_persisted_in_span(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe([
        ForegroundSnapshot("chrome.exe", "My Secret Bank Statement - Google Chrome", 1.0),
        ForegroundSnapshot("chrome.exe", "My Secret Bank Statement - Google Chrome", 2.0),
    ])
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    settings = AppSettings(poll_interval_seconds=3, browser_keyword_matching=True)
    tracker.poll(t0, settings)
    tracker.poll(t0 + timedelta(seconds=3), settings)
    tracker.flush()
    spans = store.get_activity_spans(t0 - timedelta(minutes=1), t0 + timedelta(minutes=5))
    assert len(spans) == 1
    assert spans[0].app_label == "chrome.exe"
    assert "Bank" not in spans[0].app_label
    store.close()


def test_tracker_handles_probe_errors_and_empty_process_gracefully(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe([ForegroundSnapshot(None, None, 1.0)])
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    assert tracker.poll(t0, AppSettings()) is None
    probe.raise_error = True
    assert tracker.poll(t0 + timedelta(seconds=3), AppSettings()) is None
    store.close()


def test_reclassifying_active_app_updates_in_memory_span(tmp_path):
    store = Storage(tmp_path / "t.db")
    probe = FakeProbe([
        ForegroundSnapshot("myapp.exe", None, 1.0),
        ForegroundSnapshot("myapp.exe", None, 2.0),
    ])
    tracker = ActivityTracker(store, probe)
    t0 = datetime(2026, 12, 9, 12, 0, 0)
    tracker.poll(t0, AppSettings())
    tracker.flush()
    store.reclassify_app_label("myapp.exe", Category.CREATIVE)
    tracker.on_label_reclassified("myapp.exe", Category.CREATIVE)
    tracker.poll(t0 + timedelta(seconds=3), AppSettings())
    tracker.flush()
    spans = store.get_activity_spans(t0 - timedelta(minutes=1), t0 + timedelta(minutes=5))
    assert len(spans) == 1
    assert spans[0].category == Category.CREATIVE
    store.close()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_classifier.py tests/test_tracker.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/core/classifier.py`**

Check `excluded_apps` (case-insensitive process name match) first. For known browsers (`chrome.exe`, `msedge.exe`, `firefox.exe`, `brave.exe`, `opera.exe`, `vivaldi.exe`) when `browser_keyword_matching=True` and `window_title` is provided, match `browser_keyword` rules (case-insensitive substring) and return only `rule.label` and `rule.category`. Otherwise match `process` rules (case-insensitive) or fall back to `(process_name, Category.UNKNOWN)`.

- [ ] **Step 4: Implement `doomscroll_dragon/core/tracker.py`**

Implement `Win32SystemProbe` using `ctypes.windll.user32` (`GetLastInputInfo`, `GetForegroundWindow`, `GetWindowThreadProcessId`, `GetWindowTextLengthW`, `GetWindowTextW`) + `psutil.Process(pid).name()`, catching `(psutil.NoSuchProcess, psutil.AccessDenied, OSError)` cleanly. Only call `GetWindowTextW` when `include_window_title=True` and the process is in `KNOWN_BROWSERS` and not idle. Implement `ActivityTracker` with pause support (`settings.tracking_paused`), idle detection (`idle_seconds >= settings.idle_threshold_seconds`), contiguous span merging, periodic flush every 30s or on label/category change, and `on_label_reclassified`.

- [ ] **Step 5: Run tests to verify they pass**

Run: `python -m pytest tests/test_classifier.py tests/test_tracker.py -v`
Expected: PASS (5 passed).

- [ ] **Step 6: Commit**

```powershell
git add doomscroll_dragon/core/classifier.py doomscroll_dragon/core/tracker.py tests/test_classifier.py tests/test_tracker.py
git commit -m "feat: add local activity classifier and Win32 foreground tracker"
```

---

### Task 5: Dragon Focus Mode (Pomodoro Engine)

**Files:**
- Create: `doomscroll_dragon/core/focus.py`
- Test: `tests/test_focus.py`

**Interfaces:**
- Consumes: `FocusPhase`, `FocusSession`, `FocusStatus` from `doomscroll_dragon.core.models`; `Storage` from `doomscroll_dragon.core.storage`.
- Produces:
  - `FOCUS_PRESETS: tuple[tuple[int, int], ...] = ((25, 5), (50, 10), (90, 15))`
  - `FocusSnapshot(phase: FocusPhase, remaining_seconds: int, planned_seconds: int, elapsed_seconds: int, break_minutes: int)`
  - `FocusController(storage: Storage)` with `.start(focus_minutes: int, break_minutes: int, now: datetime) -> FocusSnapshot`, `.pause() -> FocusSnapshot`, `.resume() -> FocusSnapshot`, `.end_early(now: datetime) -> FocusSession | None`, `.skip_break(now: datetime) -> FocusSnapshot`, `.tick(elapsed_seconds: int, now: datetime) -> tuple[FocusSnapshot, str | None]` (event string: `"focus_completed"`, `"break_completed"`, or `None`), and `.snapshot() -> FocusSnapshot`.

- [ ] **Step 1: Write failing tests in `tests/test_focus.py`**

```python
from datetime import datetime, timedelta
from doomscroll_dragon.core.focus import FOCUS_PRESETS, FocusController
from doomscroll_dragon.core.models import FocusPhase, FocusStatus
from doomscroll_dragon.core.storage import Storage


def test_complete_focus_transitions_to_break_and_records_session(tmp_path):
    store = Storage(tmp_path / "f.db")
    ctrl = FocusController(store)
    assert (25, 5) in FOCUS_PRESETS and (50, 10) in FOCUS_PRESETS and (90, 15) in FOCUS_PRESETS

    t0 = datetime(2026, 12, 9, 14, 0, 0)
    ctrl.start(focus_minutes=1, break_minutes=1, now=t0)
    snap, event = ctrl.tick(60, now=t0 + timedelta(seconds=60))
    assert event == "focus_completed"
    assert snap.phase == FocusPhase.BREAK
    sessions = store.get_focus_sessions(t0 - timedelta(minutes=1), t0 + timedelta(minutes=5))
    assert len(sessions) == 1
    assert sessions[0].status == FocusStatus.COMPLETED
    assert sessions[0].actual_seconds == 60
    store.close()


def test_pause_resume_and_early_end_records_interrupted_neutrally(tmp_path):
    store = Storage(tmp_path / "f.db")
    ctrl = FocusController(store)
    t0 = datetime(2026, 12, 9, 14, 0, 0)
    ctrl.start(focus_minutes=25, break_minutes=5, now=t0)
    ctrl.tick(300, now=t0 + timedelta(seconds=300))
    ctrl.pause()
    snap_paused, _ = ctrl.tick(120, now=t0 + timedelta(seconds=420))
    assert snap_paused.phase == FocusPhase.PAUSED
    assert snap_paused.remaining_seconds == 1200

    ctrl.resume()
    session = ctrl.end_early(now=t0 + timedelta(seconds=425))
    assert session is not None
    assert session.status == FocusStatus.INTERRUPTED
    assert session.actual_seconds == 300
    assert ctrl.snapshot().phase == FocusPhase.IDLE
    store.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_focus.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/core/focus.py`**

Implement `FocusController` validating positive `focus_minutes >= 1` and `break_minutes >= 0`. Ensure `activity_spans` is never written to by `FocusController` (no double-counting). When `break_minutes == 0`, completing focus returns directly to `IDLE`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_focus.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```powershell
git add doomscroll_dragon/core/focus.py tests/test_focus.py
git commit -m "feat: add non-punitive Pomodoro focus controller"
```

---

### Task 6: Daily & Weekly Activity Reports Engine

**Files:**
- Create: `doomscroll_dragon/core/reports.py`
- Test: `tests/test_reports.py`

**Interfaces:**
- Consumes: `Category`, `FocusStatus`, `DailyReport`, `WeeklyReport`, `DailyTrendPoint`, `FocusSummary` from `doomscroll_dragon.core.models`; `Storage` from `doomscroll_dragon.core.storage`.
- Produces:
  - `ReportService(storage: Storage)` with:
    - `.daily_report(day: date) -> DailyReport`
    - `.weekly_report(end_day: date) -> WeeklyReport` (covers 7 inclusive days `[end_day - 6 days, end_day]`)

- [ ] **Step 1: Write failing tests in `tests/test_reports.py`**

```python
from datetime import date, datetime, timedelta
from doomscroll_dragon.core.models import ActivitySpan, Category, FocusSession, FocusStatus
from doomscroll_dragon.core.reports import ReportService
from doomscroll_dragon.core.storage import Storage


def test_empty_day_and_week_return_honest_zeros(tmp_path):
    store = Storage(tmp_path / "r.db")
    svc = ReportService(store)
    daily = svc.daily_report(date(2026, 12, 9))
    assert daily.total_active_seconds == 0
    assert daily.top_apps == []
    assert daily.focus.completed_count == 0
    weekly = svc.weekly_report(date(2026, 12, 9))
    assert len(weekly.daily_trend) == 7
    assert all(pt.total_active_seconds == 0 for pt in weekly.daily_trend)
    store.close()


def test_reports_exclude_idle_and_never_double_count_focus(tmp_path):
    store = Storage(tmp_path / "r.db")
    t0 = datetime(2026, 12, 9, 10, 0)
    store.upsert_activity_span(ActivitySpan(t0, t0 + timedelta(minutes=30), "Code.exe", Category.WORK))
    store.upsert_activity_span(ActivitySpan(t0 + timedelta(minutes=30), t0 + timedelta(minutes=45), "Idle", Category.IDLE))
    store.record_focus_session(FocusSession(t0, t0 + timedelta(minutes=25), 1500, 1500, "focus", FocusStatus.COMPLETED))
    store.record_focus_session(FocusSession(t0 + timedelta(hours=1), t0 + timedelta(hours=1, minutes=10), 1500, 600, "focus", FocusStatus.INTERRUPTED))

    daily = ReportService(store).daily_report(date(2026, 12, 9))
    assert daily.total_active_seconds == 1800  # 30m work only, NOT 30m + 25m focus, NOT + 15m idle
    assert daily.focus.completed_count == 1
    assert daily.focus.interrupted_count == 1
    assert daily.focus.longest_uninterrupted_seconds == 1500
    store.close()


def test_midnight_crossing_span_clipped_to_day_boundaries(tmp_path):
    store = Storage(tmp_path / "r.db")
    start = datetime(2026, 12, 8, 23, 50, 0)
    end = datetime(2026, 12, 9, 0, 15, 0)
    store.upsert_activity_span(ActivitySpan(start, end, "Code.exe", Category.WORK))

    svc = ReportService(store)
    day1 = svc.daily_report(date(2026, 12, 8))
    day2 = svc.daily_report(date(2026, 12, 9))
    assert day1.total_active_seconds == 600   # 10 min on Dec 8
    assert day2.total_active_seconds == 900   # 15 min on Dec 9
    store.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_reports.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/core/reports.py`**

Clip every `ActivitySpan` overlapping `[day_start, day_end)` via `max(span.started_at, day_start)` and `min(span.ended_at, day_end)`. Compute `total_active_seconds` excluding `Category.IDLE`, per-category seconds, `work_learning_seconds` (`WORK + LEARNING`), `entertainment_social_seconds` (`ENTERTAINMENT + SOCIAL`), `top_apps` (sorted descending, excluding `IDLE`), and `FocusSummary` (`completed_count`, `interrupted_count`, `total_focus_seconds`, `longest_uninterrupted_seconds` from completed/interrupted focus sessions' `actual_seconds`, `sessions`). Build 7-day `DailyTrendPoint` list for `WeeklyReport`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_reports.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```powershell
git add doomscroll_dragon/core/reports.py tests/test_reports.py
git commit -m "feat: add daily and weekly report service with midnight clipping"
```

---

### Task 7: PySide6 Sprite Renderer, Dragon Desktop Widget, Quick Popover, Tray & Sound

**Files:**
- Create: `doomscroll_dragon/ui/__init__.py`
- Create: `doomscroll_dragon/ui/theme.py`
- Create: `doomscroll_dragon/ui/sprite_renderer.py`
- Create: `doomscroll_dragon/ui/dragon_widget.py`
- Create: `doomscroll_dragon/ui/quick_popover.py`
- Create: `doomscroll_dragon/ui/tray.py`
- Create: `doomscroll_dragon/ui/sound.py`
- Test: `tests/test_ui_dragon.py`

**Interfaces:**
- Consumes: `Mood`, `AnimationName`, `FocusPhase`, `AppSettings` from `doomscroll_dragon.core.models`; `get_animation`, `get_palette`, `GLYPH_ROLES`, `SPRITE_SIZE` from `doomscroll_dragon.core.sprites`; `DragonRenderState`, `WorkArea` from `doomscroll_dragon.core.behavior`; `FocusSnapshot` from `doomscroll_dragon.core.focus`.
- Produces:
  - `SpriteRenderer` with `.render_frame(animation: AnimationName, frame_index: int, mood: Mood, palette_name: str, scale: int, facing_left: bool = False) -> QPixmap` and `.render_icon(palette_name: str) -> QIcon`.
  - `DragonWidget(renderer: SpriteRenderer)` with signals `clicked()`, `double_clicked()`, `position_changed(int, int)`, `context_action(str)` and methods `.update_render(state: DragonRenderState, palette_name: str, scale: int) -> None`, `.clamp_to_screens(x: int, y: int) -> tuple[int, int]`, `.current_work_area() -> WorkArea`.
  - `QuickPopover` with signals `start_focus_requested()`, `toggle_pause_focus_requested()`, `toggle_tracking_requested()`, `open_reports_requested()`, `pet_requested()` and method `.update_state(mood: Mood, mood_reason: str, focus: FocusSnapshot, tracking_paused: bool) -> None`, `.show_near(anchor_rect: QRect) -> None`.
  - `DragonTrayIcon(icon: QIcon)` with signals `toggle_dragon_requested()`, `start_focus_requested()`, `toggle_tracking_requested()`, `open_reports_requested()`, `open_settings_requested()`, `quit_requested()`.
  - `SoundPlayer` with `.play(name: str, enabled: bool) -> None` (`"pet"`, `"celebrate"`).

- [ ] **Step 1: Write failing offscreen Qt tests in `tests/test_ui_dragon.py`**

```python
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from doomscroll_dragon.core.models import AnimationName, FocusPhase, Mood
from doomscroll_dragon.core.focus import FocusSnapshot
from doomscroll_dragon.ui.dragon_widget import DragonWidget
from doomscroll_dragon.ui.quick_popover import QuickPopover
from doomscroll_dragon.ui.sprite_renderer import SpriteRenderer


def _app():
    return QApplication.instance() or QApplication([])


def test_sprite_renderer_outputs_exact_integer_scaled_pixmap():
    _app()
    renderer = SpriteRenderer()
    pm = renderer.render_frame(AnimationName.IDLE_BREATHE, 0, Mood.HAPPY, "moss", scale=3)
    assert (pm.width(), pm.height()) == (96, 96)


def test_dragon_widget_clamps_offscreen_position_into_work_area():
    _app()
    widget = DragonWidget(SpriteRenderer())
    assert bool(widget.windowFlags() & Qt.FramelessWindowHint)
    assert bool(widget.windowFlags() & Qt.WindowStaysOnTopHint)
    cx, cy = widget.clamp_to_screens(-9999, 99999)
    area = widget.current_work_area()
    assert area.x <= cx <= area.x + area.width
    assert area.y <= cy <= area.y + area.height


def test_quick_popover_updates_mood_and_focus_labels():
    _app()
    pop = QuickPopover()
    pop.update_state(Mood.FOCUSED, "Working beside you", FocusSnapshot(FocusPhase.FOCUSING, 900, 1500, 600, 5), False)
    assert "Focused" in pop.mood_label.text()
    assert "15:00" in pop.focus_status_label.text()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_dragon.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `theme.py`, `sprite_renderer.py`, `dragon_widget.py`, `quick_popover.py`, `tray.py`, and `sound.py`**

- `theme.py`: Warm cozy pixel-inspired palette and clean Qt stylesheet (`PIXEL_QSS`), plus `CATEGORY_COLORS: dict[Category, str]`.
- `sprite_renderer.py`: Build `QImage(32, 32, QImage.Format_ARGB32)`, paint pixels from `get_animation` + `get_palette`, scale with `Qt.FastTransformation`, cache by `(animation, frame_index, mood, palette_name, scale, facing_left)`.
- `dragon_widget.py`: Frameless, translucent, `Qt.Tool`, `Qt.WindowStaysOnTopHint`. Distinguish click vs. drag using a 5px movement threshold; emit `clicked` on release without drag, `double_clicked` on double-click, right-click context menu; clamp coordinates against `QGuiApplication.screens()` (falling back to primary screen available geometry).
- `quick_popover.py`: Compact `Qt.Popup` pixel-styled card anchored near `DragonWidget` and clamped to screen bounds.
- `tray.py`: `QSystemTrayIcon` with rendered dragon icon and menu actions.
- `sound.py`: Synthesize tiny soft retro chime WAV bytes into temp/cache dir using stdlib `wave` + `math`, play via `QSoundEffect` when enabled, silently no-op on any audio error.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_ui_dragon.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```powershell
git add doomscroll_dragon/ui/ tests/test_ui_dragon.py
git commit -m "feat: add sprite renderer, desktop dragon widget, quick popover, tray, and sound"
```

---

### Task 8: Companion Window (Reports, Focus, Categories, Settings) & Custom `QPainter` Charts

**Files:**
- Create: `doomscroll_dragon/ui/charts.py`
- Create: `doomscroll_dragon/ui/main_window.py`
- Test: `tests/test_ui_main_window.py`

**Interfaces:**
- Consumes: `Category`, `AppSettings`, `DailyReport`, `WeeklyReport`, `ClassificationRule`, `FocusPhase` from `doomscroll_dragon.core.models`; `FocusSnapshot`, `FOCUS_PRESETS` from `doomscroll_dragon.core.focus`; `PALETTES` from `doomscroll_dragon.core.sprites`; `CATEGORY_COLORS`, `PIXEL_QSS` from `doomscroll_dragon.ui.theme`.
- Produces:
  - `CategoryBarChartWidget(QWidget)` with `.set_data(category_seconds: dict[Category, int]) -> None`.
  - `WeeklyTrendChartWidget(QWidget)` with `.set_data(trend: list[DailyTrendPoint]) -> None`.
  - `MainWindow` with tabs (`Reports`, `Focus`, `Categories`, `Settings`), signals:
    - `report_refresh_requested(str, object)` (`"daily"` | `"weekly"`, `date`)
    - `focus_start_requested(int, int)`
    - `focus_pause_toggled()`
    - `focus_end_requested()`
    - `focus_skip_break_requested()`
    - `reclassify_requested(str, Category)`
    - `add_keyword_rule_requested(str, str, Category)`
    - `delete_rule_requested(int)`
    - `exclude_app_requested(str, bool)` (`process_name`, `delete_history`)
    - `unexclude_app_requested(str)`
    - `settings_changed(AppSettings)`
    - `clear_history_requested()`
    and update methods `.set_daily_report(DailyReport)`, `.set_weekly_report(WeeklyReport)`, `.set_focus_state(FocusSnapshot, list[FocusSession])`, `.set_categories_data(observed, rules, excluded)`, `.set_settings(AppSettings)`, `.show_tab(index: int)`.

- [ ] **Step 1: Write failing tests in `tests/test_ui_main_window.py`**

```python
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import date
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication
from doomscroll_dragon.core.models import AppSettings, Category, DailyReport, DailyTrendPoint, FocusSummary
from doomscroll_dragon.ui.charts import CategoryBarChartWidget, WeeklyTrendChartWidget
from doomscroll_dragon.ui.main_window import MainWindow


def _app():
    return QApplication.instance() or QApplication([])


def test_charts_paint_cleanly_for_empty_and_populated_data():
    _app()
    cat_chart = CategoryBarChartWidget()
    cat_chart.resize(400, 180)
    cat_chart.set_data({})
    pm1 = QPixmap(cat_chart.size())
    cat_chart.render(pm1)
    assert not pm1.isNull()

    cat_chart.set_data({Category.WORK: 3600, Category.LEARNING: 1800})
    cat_chart.render(pm1)

    week_chart = WeeklyTrendChartWidget()
    week_chart.resize(420, 180)
    week_chart.set_data([DailyTrendPoint(date(2026, 12, d), 1200 if d % 2 else 0, {Category.WORK: 1200} if d % 2 else {}) for d in range(3, 10)])
    pm2 = QPixmap(week_chart.size())
    week_chart.render(pm2)
    assert not pm2.isNull()


def test_main_window_has_all_four_tabs_and_displays_report():
    _app()
    win = MainWindow()
    assert win.tabs.count() == 4
    win.set_settings(AppSettings())
    report = DailyReport(
        day=date(2026, 12, 9),
        total_active_seconds=3600,
        category_seconds={Category.WORK: 3600},
        work_learning_seconds=3600,
        entertainment_social_seconds=0,
        top_apps=[("Code.exe", 3600)],
        focus=FocusSummary(1, 0, 1500, 1500, []),
    )
    win.set_daily_report(report)
    assert "1h 0m" in win.total_active_label.text()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_ui_main_window.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/ui/charts.py` and `doomscroll_dragon/ui/main_window.py`**

- `charts.py`: Crisp pixel-bordered horizontal bars in `CategoryBarChartWidget` and 7-day stacked column bars in `WeeklyTrendChartWidget` using `QPainter` (no antialiasing on bar rects for crisp pixel look; friendly empty state text when zero data).
- `main_window.py`: 4 clean tabs (`Reports`, `Focus`, `Categories`, `Settings`) styled with `PIXEL_QSS`. On `Categories`, excluding an app presents a confirmation dialog with a checkbox *"Also delete past recorded history for this app"* (default unchecked, matching going-forward-with-optional-delete). On `Settings`, include dragon scale, palette, wandering/calm mode, sound, notifications, browser keyword matching toggle, idle threshold, and clear history (with confirmation). Never show productivity scores or guilt copy anywhere.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_ui_main_window.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```powershell
git add doomscroll_dragon/ui/charts.py doomscroll_dragon/ui/main_window.py tests/test_ui_main_window.py
git commit -m "feat: add companion window and custom QPainter pixel charts"
```

---

### Task 9: Application Wiring, Entry Point & End-to-End Verification

**Files:**
- Create: `doomscroll_dragon/app.py`
- Create: `doomscroll_dragon/main.py`
- Create: `doomscroll_dragon/__main__.py`
- Test: `tests/test_app_integration.py`

**Interfaces:**
- Consumes: All `core/` and `ui/` classes from Tasks 1–8.
- Produces:
  - `DoomscrollDragonApp(db_path: Path | None = None, probe: SystemProbe | None = None, start_timers: bool = True)` with `.start() -> None`, `.shutdown() -> None`, `.step_tracker(now: datetime | None = None) -> None`, `.step_focus(elapsed_seconds: int = 1, now: datetime | None = None) -> None`, `.refresh_mood(now: datetime | None = None) -> None`.
  - `doomscroll_dragon.main.main() -> int`.

- [ ] **Step 1: Write failing end-to-end integration test in `tests/test_app_integration.py`**

```python
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from datetime import date, datetime, timedelta
from PySide6.QtWidgets import QApplication
from doomscroll_dragon.app import DoomscrollDragonApp
from doomscroll_dragon.core.models import Mood
from doomscroll_dragon.core.tracker import ForegroundSnapshot


class StubProbe:
    def __init__(self, snap):
        self.snap = snap

    def sample(self, include_window_title: bool) -> ForegroundSnapshot:
        return self.snap


def test_end_to_end_tracking_focus_mood_and_reports(tmp_path):
    _ = QApplication.instance() or QApplication([])
    probe = StubProbe(ForegroundSnapshot("Code.exe", None, 1.0))
    app = DoomscrollDragonApp(db_path=tmp_path / "e2e.db", probe=probe, start_timers=False)
    t0 = datetime(2026, 12, 9, 15, 0, 0)

    app.step_tracker(now=t0)
    app.step_tracker(now=t0 + timedelta(seconds=60))
    app.focus.start(1, 0, now=t0)
    app.refresh_mood(now=t0 + timedelta(seconds=60))
    assert app.current_mood.mood == Mood.FOCUSED

    app.step_focus(elapsed_seconds=60, now=t0 + timedelta(seconds=60))
    app.shutdown()

    from doomscroll_dragon.core.reports import ReportService
    from doomscroll_dragon.core.storage import Storage

    verify_store = Storage(tmp_path / "e2e.db")
    report = ReportService(verify_store).daily_report(date(2026, 12, 9))
    assert report.total_active_seconds == 60
    assert report.focus.completed_count == 1
    verify_store.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_app_integration.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Implement `doomscroll_dragon/app.py`, `doomscroll_dragon/main.py`, and `doomscroll_dragon/__main__.py`**

Wire all components cleanly in `DoomscrollDragonApp`:
- Timers when `start_timers=True`: animation timer (`60ms`), tracker timer (`settings.poll_interval_seconds * 1000`), focus timer (`1000ms`), mood timer (`15000ms`).
- Connect all `DragonWidget`, `QuickPopover`, `DragonTrayIcon`, and `MainWindow` signals to core controllers, updating views and re-flushing reports/mood immediately on reclassification or settings changes.
- Show optional tray balloon notification on focus completion when `settings.notifications_enabled` is `True`.
- `shutdown()` stops timers, flushes `ActivityTracker`, saves dragon position, and closes `Storage`.
- `main.py` sets `QApplication.setQuitOnLastWindowClosed(False)`, creates `DoomscrollDragonApp`, calls `.start()`, connects `aboutToQuit` to `.shutdown()`, and runs `app.exec()`.

- [ ] **Step 4: Run full test suite and verify core isolation**

Run: `python -m pytest -v`
Expected: All tests PASS.
Also verify zero `PySide6` imports in `doomscroll_dragon/core/`:
Run: `python -c "import pathlib; bad = [str(p) for p in pathlib.Path('doomscroll_dragon/core').glob('*.py') if 'PySide6' in p.read_text(encoding='utf-8')]; assert not bad, bad; print('core Qt-free OK')"`
Expected: `core Qt-free OK`.

- [ ] **Step 5: Commit**

```powershell
git add doomscroll_dragon/app.py doomscroll_dragon/main.py doomscroll_dragon/__main__.py tests/test_app_integration.py
git commit -m "feat: wire Doomscroll Dragon app, entry point, and end-to-end tests"
```
