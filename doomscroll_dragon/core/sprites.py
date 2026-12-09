"""Code-defined 32x32 pixel-art dragon sprites and semantic color palettes."""

from __future__ import annotations

from dataclasses import dataclass

from doomscroll_dragon.core.models import AnimationName, Mood

SPRITE_SIZE = 32

GLYPH_ROLES: dict[str, str] = {
    ".": "transparent",
    "#": "outline",
    "b": "body",
    "s": "body_shadow",
    "l": "belly",
    "w": "wing",
    "h": "horn",
    "e": "eye",
    "c": "cheek",
    "p": "prop_primary",
    "q": "prop_secondary",
}

PALETTES: dict[str, dict[str, str]] = {
    "moss": {
        "outline": "#1E2623",
        "body": "#5FA777",
        "body_shadow": "#3E7A56",
        "belly": "#D9E8B8",
        "wing": "#86C99B",
        "horn": "#E6C88C",
        "eye": "#18201D",
        "cheek": "#E88D8D",
        "prop_primary": "#C98A5B",
        "prop_secondary": "#F5ECD7",
    },
    "ember": {
        "outline": "#291A1B",
        "body": "#DF6B57",
        "body_shadow": "#AD4538",
        "belly": "#F7D9A8",
        "wing": "#F29B74",
        "horn": "#F2DFB6",
        "eye": "#201314",
        "cheek": "#FFAE9E",
        "prop_primary": "#9E6B47",
        "prop_secondary": "#FFF3DE",
    },
    "dusk": {
        "outline": "#1F1B2E",
        "body": "#8B74BD",
        "body_shadow": "#614E91",
        "belly": "#E3D7F5",
        "wing": "#B29CE0",
        "horn": "#E8D2A6",
        "eye": "#191526",
        "cheek": "#F09CB8",
        "prop_primary": "#9C7354",
        "prop_secondary": "#F7EFE3",
    },
    "slate": {
        "outline": "#1A222D",
        "body": "#6495BD",
        "body_shadow": "#426B8F",
        "belly": "#D2E6F5",
        "wing": "#93BEE0",
        "horn": "#E8D5A7",
        "eye": "#141B24",
        "cheek": "#F09BA8",
        "prop_primary": "#A67653",
        "prop_secondary": "#F5EFE1",
    },
}


@dataclass(frozen=True)
class AnimationSpec:
    frames: tuple[tuple[str, ...], ...]
    frame_ms: int
    loop: bool = True


def _blank_grid() -> list[list[str]]:
    return [["." for _ in range(SPRITE_SIZE)] for _ in range(SPRITE_SIZE)]


def _freeze(grid: list[list[str]]) -> tuple[str, ...]:
    return tuple("".join(row) for row in grid)


def _put(grid: list[list[str]], x: int, y: int, ch: str) -> None:
    if 0 <= x < SPRITE_SIZE and 0 <= y < SPRITE_SIZE:
        grid[y][x] = ch


def _rect(grid: list[list[str]], x: int, y: int, w: int, h: int, ch: str) -> None:
    for dy in range(h):
        for dx in range(w):
            _put(grid, x + dx, y + dy, ch)


def _draw_pixels(grid: list[list[str]], pixels: list[tuple[int, int, str]]) -> None:
    for x, y, ch in pixels:
        _put(grid, x, y, ch)


def _build_standing_dragon(
    *,
    bob_y: int = 0,
    wing_up: bool = False,
    eye_mode: str = "normal",
    tail_wag: int = 0,
    leg_phase: int = 0,
    show_desk: bool = False,
    book_flip: bool = False,
    sparkle_phase: int = 0,
    heart: bool = False,
    blush: bool = True,
) -> tuple[str, ...]:
    """Compose a cute 32x32 chibi dragon facing right."""
    g = _blank_grid()
    by = bob_y

    # --- Tail (left side) ---
    tail_y = 22 + by + tail_wag
    _draw_pixels(
        g,
        [
            (4, tail_y - 1, "#"),
            (5, tail_y - 2, "#"),
            (5, tail_y - 1, "h"),
            (6, tail_y - 1, "#"),
            (6, tail_y, "b"),
            (7, tail_y, "b"),
            (7, tail_y + 1, "s"),
            (8, tail_y, "b"),
            (8, tail_y + 1, "s"),
            (9, tail_y, "b"),
            (9, tail_y + 1, "s"),
            (6, tail_y + 1, "#"),
            (7, tail_y + 2, "#"),
            (8, tail_y + 2, "#"),
            (9, tail_y + 2, "#"),
            (6, tail_y - 2, "#"),
            (7, tail_y - 1, "#"),
            (8, tail_y - 1, "#"),
        ],
    )

    # --- Wing (back-left) ---
    wy = (12 if wing_up else 15) + by
    _rect(g, 7, wy, 5, 4, "w")
    for x in range(7, 12):
        _put(g, x, wy - 1, "#")
        _put(g, x, wy + 4, "#")
    for y in range(wy, wy + 4):
        _put(g, 6, y, "#")
    _put(g, 8, wy + 1, "s")
    _put(g, 9, wy + 2, "s")

    # --- Torso & Belly ---
    _rect(g, 10, 17 + by, 10, 8, "b")
    _rect(g, 10, 22 + by, 10, 3, "s")
    _rect(g, 14, 19 + by, 5, 5, "l")
    # Torso outline
    for x in range(10, 20):
        _put(g, x, 16 + by, "#")
        _put(g, x, 25 + by, "#")
    for y in range(17 + by, 25 + by):
        _put(g, 9, y, "#")
        _put(g, 20, y, "#")

    # --- Back spikes ---
    for sy in (14, 17, 20):
        _put(g, 10, sy + by, "h")
        _put(g, 9, sy + by, "#")

    # --- Head (big cute chibi head) ---
    _rect(g, 12, 7 + by, 11, 9, "b")
    _rect(g, 21, 10 + by, 4, 5, "b")  # snout
    _rect(g, 12, 14 + by, 12, 2, "s")  # chin shadow
    # Head outline
    for x in range(12, 23):
        _put(g, x, 6 + by, "#")
    for y in range(7 + by, 16 + by):
        _put(g, 11, y, "#")
    for y in range(7 + by, 10 + by):
        _put(g, 23, y, "#")
    for x in range(23, 25):
        _put(g, x, 9 + by, "#")
    for y in range(10 + by, 15 + by):
        _put(g, 25, y, "#")
    for x in range(12, 25):
        _put(g, x, 16 + by, "#")

    # --- Horns ---
    _draw_pixels(
        g,
        [
            (13, 5 + by, "h"),
            (13, 4 + by, "#"),
            (12, 5 + by, "#"),
            (14, 5 + by, "#"),
            (18, 5 + by, "h"),
            (19, 4 + by, "h"),
            (19, 3 + by, "#"),
            (18, 4 + by, "#"),
            (20, 4 + by, "#"),
            (20, 5 + by, "#"),
            (17, 5 + by, "#"),
        ],
    )

    # --- Nostril ---
    _put(g, 23, 11 + by, "#")

    # --- Eyes & Expressions ---
    if eye_mode == "normal":
        _rect(g, 18, 10 + by, 2, 2, "e")
        _put(g, 18, 10 + by, "q")  # tiny eye shine
    elif eye_mode == "blink":
        _put(g, 18, 11 + by, "#")
        _put(g, 19, 11 + by, "#")
    elif eye_mode == "happy":
        _put(g, 18, 11 + by, "#")
        _put(g, 19, 10 + by, "#")
        _put(g, 20, 11 + by, "#")
    elif eye_mode == "focused":
        _put(g, 18, 9 + by, "#")
        _put(g, 19, 10 + by, "#")
        _rect(g, 18, 11 + by, 2, 1, "e")
    elif eye_mode == "curious":
        _rect(g, 18, 9 + by, 2, 3, "e")
        _put(g, 19, 9 + by, "q")
    elif eye_mode == "look_left":
        _rect(g, 16, 10 + by, 2, 2, "e")
        _put(g, 16, 10 + by, "q")
    elif eye_mode == "look_right":
        _rect(g, 20, 10 + by, 2, 2, "e")
        _put(g, 21, 10 + by, "q")
    elif eye_mode == "sleepy":
        _put(g, 18, 10 + by, "s")
        _put(g, 19, 10 + by, "s")
        _put(g, 18, 11 + by, "e")
        _put(g, 19, 11 + by, "e")
    elif eye_mode == "bored":
        _put(g, 18, 10 + by, "#")
        _put(g, 19, 10 + by, "#")
        _put(g, 18, 11 + by, "e")
        _put(g, 19, 11 + by, "e")

    # --- Cheek blush ---
    if blush:
        _put(g, 16, 13 + by, "c")
        _put(g, 17, 13 + by, "c")

    # --- Little Arm ---
    _rect(g, 18, 19 + by, 3, 2, "b")
    _put(g, 21, 20 + by, "#")
    _put(g, 19, 21 + by, "#")

    # --- Legs / Feet ---
    l_shift = -1 if leg_phase == 1 else (1 if leg_phase == 3 else 0)
    r_shift = 1 if leg_phase == 1 else (-1 if leg_phase == 3 else 0)
    # Back foot
    _rect(g, 11 + l_shift, 25, 3, 2, "s")
    _rect(g, 11 + l_shift, 27, 4, 1, "#")
    # Front foot
    _rect(g, 16 + r_shift, 25, 3, 2, "b")
    _rect(g, 16 + r_shift, 27, 4, 1, "#")

    # --- Optional Focus Desk & Open Book ---
    if show_desk:
        _rect(g, 20, 22, 10, 2, "p")
        for x in range(20, 30):
            _put(g, x, 21, "#")
            _put(g, x, 24, "#")
        _rect(g, 21, 24, 2, 4, "p")
        _rect(g, 27, 24, 2, 4, "p")
        # Open pixel book on desk
        _rect(g, 22, 19, 6, 2, "q")
        _put(g, 24, 19, "p")
        _put(g, 25, 19, "p")
        if book_flip:
            _put(g, 26, 18, "q")
            _put(g, 25, 18, "#")

    # --- Optional Celebration Sparkles ---
    if sparkle_phase == 1:
        _draw_pixels(g, [(25, 4, "h"), (24, 5, "h"), (26, 5, "h"), (25, 6, "h"), (8, 6, "q")])
    elif sparkle_phase == 2:
        _draw_pixels(g, [(26, 3, "q"), (27, 4, "h"), (25, 4, "h"), (7, 5, "h"), (6, 6, "h"), (8, 6, "h")])

    # --- Optional Petting Heart ---
    if heart:
        _draw_pixels(
            g,
            [
                (23, 4, "c"),
                (25, 4, "c"),
                (22, 5, "c"),
                (23, 5, "c"),
                (24, 5, "c"),
                (25, 5, "c"),
                (26, 5, "c"),
                (23, 6, "c"),
                (24, 6, "c"),
                (25, 6, "c"),
                (24, 7, "c"),
            ],
        )

    return _freeze(g)


def _build_sleeping_dragon(z_phase: int = 0) -> tuple[str, ...]:
    """Curled-up napping dragon with floating pixel 'z's."""
    g = _blank_grid()
    # Curled body oval near bottom
    _rect(g, 8, 19, 15, 7, "b")
    _rect(g, 9, 23, 13, 3, "s")
    _rect(g, 11, 21, 7, 3, "l")
    # Outline
    for x in range(8, 23):
        _put(g, x, 18, "#")
        _put(g, x, 26, "#")
    for y in range(19, 26):
        _put(g, 7, y, "#")
        _put(g, 23, y, "#")
    # Resting wing tucked over back
    _rect(g, 11, 19, 6, 3, "w")
    # Tucked head on right
    _rect(g, 17, 17, 7, 6, "b")
    for x in range(17, 24):
        _put(g, x, 16, "#")
    for y in range(17, 23):
        _put(g, 24, y, "#")
    # Little horn
    _put(g, 18, 15, "h")
    _put(g, 18, 14, "#")
    # Closed sleeping eye + blush
    _put(g, 20, 20, "#")
    _put(g, 21, 20, "#")
    _put(g, 22, 20, "#")
    _put(g, 19, 21, "c")
    # Curled tail tip
    _put(g, 6, 23, "h")
    _put(g, 5, 23, "#")

    # Floating 'z'
    zy = 11 - z_phase
    _draw_pixels(
        g,
        [
            (23, zy, "q"),
            (24, zy, "q"),
            (25, zy, "q"),
            (24, zy + 1, "q"),
            (23, zy + 2, "q"),
            (24, zy + 2, "q"),
            (25, zy + 2, "q"),
        ],
    )
    if z_phase >= 1:
        _draw_pixels(g, [(27, zy - 3, "q"), (28, zy - 3, "q"), (27, zy - 2, "q"), (28, zy - 2, "q")])
    return _freeze(g)


def _mood_to_eye(mood: Mood) -> str:
    return {
        Mood.HAPPY: "happy",
        Mood.FOCUSED: "focused",
        Mood.CURIOUS: "curious",
        Mood.SLEEPY: "sleepy",
        Mood.BORED: "bored",
        Mood.RELAXED: "normal",
    }[mood]


_BASE_ANIMATIONS: dict[AnimationName, AnimationSpec] = {
    AnimationName.IDLE_BLINK: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, eye_mode="normal"),
            _build_standing_dragon(bob_y=0, eye_mode="blink"),
            _build_standing_dragon(bob_y=0, eye_mode="normal"),
        ),
        frame_ms=140,
        loop=False,
    ),
    AnimationName.LOOK_AROUND: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, eye_mode="look_left"),
            _build_standing_dragon(bob_y=0, eye_mode="normal"),
            _build_standing_dragon(bob_y=0, eye_mode="look_right"),
            _build_standing_dragon(bob_y=0, eye_mode="normal"),
        ),
        frame_ms=420,
        loop=False,
    ),
    AnimationName.WALK: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, wing_up=False, leg_phase=0, tail_wag=0),
            _build_standing_dragon(bob_y=-1, wing_up=True, leg_phase=1, tail_wag=-1),
            _build_standing_dragon(bob_y=0, wing_up=False, leg_phase=2, tail_wag=0),
            _build_standing_dragon(bob_y=-1, wing_up=True, leg_phase=3, tail_wag=1),
        ),
        frame_ms=150,
        loop=True,
    ),
    AnimationName.SLEEP: AnimationSpec(
        frames=(
            _build_sleeping_dragon(z_phase=0),
            _build_sleeping_dragon(z_phase=1),
            _build_sleeping_dragon(z_phase=2),
            _build_sleeping_dragon(z_phase=1),
        ),
        frame_ms=520,
        loop=True,
    ),
    AnimationName.FOCUS_WORK: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, eye_mode="focused", show_desk=True, book_flip=False),
            _build_standing_dragon(bob_y=0, eye_mode="focused", show_desk=True, book_flip=True),
            _build_standing_dragon(bob_y=1, eye_mode="focused", show_desk=True, book_flip=False),
        ),
        frame_ms=650,
        loop=True,
    ),
    AnimationName.CELEBRATE: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, wing_up=False, eye_mode="happy", sparkle_phase=1),
            _build_standing_dragon(bob_y=-2, wing_up=True, eye_mode="happy", sparkle_phase=2),
            _build_standing_dragon(bob_y=0, wing_up=False, eye_mode="happy", sparkle_phase=1),
            _build_standing_dragon(bob_y=-1, wing_up=True, eye_mode="happy", sparkle_phase=2),
        ),
        frame_ms=180,
        loop=False,
    ),
    AnimationName.PET_REACT: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, wing_up=True, eye_mode="happy", heart=True),
            _build_standing_dragon(bob_y=-1, wing_up=False, eye_mode="happy", heart=True),
            _build_standing_dragon(bob_y=0, wing_up=True, eye_mode="happy", heart=True),
        ),
        frame_ms=220,
        loop=False,
    ),
}

_IDLE_BY_MOOD: dict[Mood, AnimationSpec] = {
    mood: AnimationSpec(
        frames=(
            _build_standing_dragon(bob_y=0, wing_up=False, eye_mode=_mood_to_eye(mood), tail_wag=0),
            _build_standing_dragon(bob_y=1, wing_up=False, eye_mode=_mood_to_eye(mood), tail_wag=0),
            _build_standing_dragon(bob_y=0, wing_up=(mood == Mood.HAPPY), eye_mode=_mood_to_eye(mood), tail_wag=1),
        ),
        frame_ms=500 if mood != Mood.SLEEPY else 720,
        loop=True,
    )
    for mood in Mood
}


def get_animation(name: AnimationName, mood: Mood = Mood.RELAXED) -> AnimationSpec:
    """Return the AnimationSpec for a given animation name and mood."""
    if name == AnimationName.IDLE_BREATHE:
        return _IDLE_BY_MOOD[mood]
    return _BASE_ANIMATIONS[name]


def get_palette(name: str) -> dict[str, str]:
    """Return a semantic color palette by name, falling back to 'moss'."""
    return PALETTES.get(name, PALETTES["moss"])
