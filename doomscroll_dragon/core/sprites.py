"""Code-defined 32x32 pixel-art monkey sprites and semantic color palettes."""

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
        "outline": "#231914",
        "body": "#8E5B3E",
        "body_shadow": "#633D28",
        "belly": "#F2D3AD",
        "wing": "#5FA777",
        "horn": "#F2D06B",
        "eye": "#1C1410",
        "cheek": "#E88D8D",
        "prop_primary": "#B5784C",
        "prop_secondary": "#F5ECD7",
    },
    "ember": {
        "outline": "#291815",
        "body": "#AE553B",
        "body_shadow": "#7D3724",
        "belly": "#F7D9B4",
        "wing": "#E87A5D",
        "horn": "#F5D97E",
        "eye": "#201311",
        "cheek": "#FF9E94",
        "prop_primary": "#9E6B47",
        "prop_secondary": "#FFF3DE",
    },
    "dusk": {
        "outline": "#1F1A29",
        "body": "#6F5C7E",
        "body_shadow": "#4E3E5C",
        "belly": "#E9DCF2",
        "wing": "#A88ED4",
        "horn": "#F0D999",
        "eye": "#191524",
        "cheek": "#F09CB8",
        "prop_primary": "#9C7354",
        "prop_secondary": "#F7EFE3",
    },
    "slate": {
        "outline": "#1A2029",
        "body": "#7B8A99",
        "body_shadow": "#556370",
        "belly": "#E4EBF2",
        "wing": "#7AAAD4",
        "horn": "#F0D58C",
        "eye": "#141A22",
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


def _build_standing_monkey(
    *,
    bob_y: int = 0,
    arms_up: bool = False,
    eye_mode: str = "normal",
    tail_wag: int = 0,
    leg_phase: int = 0,
    show_desk: bool = False,
    book_flip: bool = False,
    sparkle_phase: int = 0,
    heart: bool = False,
    blush: bool = True,
) -> tuple[str, ...]:
    """Compose a cute 32x32 chibi monkey facing right."""
    g = _blank_grid()
    by = bob_y

    # --- Curly Monkey Tail (left side, looping upward) ---
    ty = 21 + by + tail_wag
    _draw_pixels(
        g,
        [
            # Tail base connecting to torso
            (9, ty + 1, "s"),
            (8, ty + 1, "b"),
            (7, ty + 1, "b"),
            (6, ty, "b"),
            (5, ty - 1, "b"),
            (5, ty - 2, "b"),
            (5, ty - 3, "b"),
            (6, ty - 4, "b"),
            (7, ty - 4, "b"),
            (7, ty - 3, "s"),
            # Tail outline
            (9, ty + 2, "#"),
            (8, ty + 2, "#"),
            (7, ty + 2, "#"),
            (6, ty + 1, "#"),
            (5, ty, "#"),
            (4, ty - 1, "#"),
            (4, ty - 2, "#"),
            (4, ty - 3, "#"),
            (5, ty - 4, "#"),
            (6, ty - 5, "#"),
            (7, ty - 5, "#"),
            (8, ty - 4, "#"),
            (8, ty - 3, "#"),
            (6, ty - 2, "#"),
            (7, ty, "#"),
            (8, ty, "#"),
        ],
    )

    # --- Torso & Round Belly ---
    _rect(g, 11, 17 + by, 9, 8, "b")
    _rect(g, 11, 22 + by, 9, 3, "s")
    _rect(g, 13, 19 + by, 6, 5, "l")
    # Cozy bandana / scarf accent at neck
    _rect(g, 12, 17 + by, 8, 2, "w")
    _put(g, 14, 19 + by, "w")
    # Torso outline
    for x in range(11, 20):
        _put(g, x, 16 + by, "#")
        _put(g, x, 25 + by, "#")
    for y in range(17 + by, 25 + by):
        _put(g, 10, y, "#")
        _put(g, 20, y, "#")

    # --- Left Ear (big round monkey ear) ---
    _rect(g, 9, 9 + by, 3, 4, "b")
    _rect(g, 10, 10 + by, 2, 2, "l")
    for y in range(9 + by, 13 + by):
        _put(g, 8, y, "#")
    _put(g, 9, 8 + by, "#")
    _put(g, 10, 8 + by, "#")
    _put(g, 9, 13 + by, "#")
    _put(g, 10, 13 + by, "#")

    # --- Right Ear (big round monkey ear) ---
    _rect(g, 22, 9 + by, 3, 4, "b")
    _rect(g, 22, 10 + by, 2, 2, "l")
    for y in range(9 + by, 13 + by):
        _put(g, 25, y, "#")
    _put(g, 23, 8 + by, "#")
    _put(g, 24, 8 + by, "#")
    _put(g, 23, 13 + by, "#")
    _put(g, 24, 13 + by, "#")

    # --- Head (round chibi monkey head) ---
    _rect(g, 11, 6 + by, 12, 10, "b")
    # Cute top hair tuft
    _draw_pixels(
        g,
        [
            (16, 5 + by, "b"),
            (17, 5 + by, "b"),
            (17, 4 + by, "b"),
            (15, 5 + by, "#"),
            (16, 4 + by, "#"),
            (17, 3 + by, "#"),
            (18, 4 + by, "#"),
            (18, 5 + by, "#"),
        ],
    )
    # Head outline
    for x in range(12, 22):
        _put(g, x, 5 + by, "#")
    _put(g, 11, 6 + by, "#")
    _put(g, 22, 6 + by, "#")
    for y in range(7 + by, 16 + by):
        _put(g, 11, y, "#")
        _put(g, 22, y, "#")
    for x in range(12, 22):
        _put(g, x, 16 + by, "#")

    # --- Light Monkey Face Mask & Muzzle ---
    # Classic heart-shaped monkey face mask
    _rect(g, 13, 8 + by, 4, 4, "l")
    _rect(g, 18, 8 + by, 4, 4, "l")
    _rect(g, 13, 11 + by, 9, 5, "l")
    _put(g, 17, 9 + by, "b")  # widow's peak dip between eyes

    # Little nose & smile
    _put(g, 18, 12 + by, "s")
    _put(g, 17, 14 + by, "#")
    _put(g, 18, 14 + by, "#")
    _put(g, 19, 14 + by, "#")

    # --- Eyes & Expressions (left eye x=14..15, right eye x=19..20) ---
    if eye_mode == "normal":
        _rect(g, 14, 9 + by, 2, 2, "e")
        _rect(g, 19, 9 + by, 2, 2, "e")
        _put(g, 14, 9 + by, "q")
        _put(g, 19, 9 + by, "q")
    elif eye_mode == "blink":
        _put(g, 14, 10 + by, "#")
        _put(g, 15, 10 + by, "#")
        _put(g, 19, 10 + by, "#")
        _put(g, 20, 10 + by, "#")
    elif eye_mode == "happy":
        _put(g, 14, 10 + by, "#")
        _put(g, 15, 9 + by, "#")
        _put(g, 16, 10 + by, "#")
        _put(g, 19, 10 + by, "#")
        _put(g, 20, 9 + by, "#")
        _put(g, 21, 10 + by, "#")
    elif eye_mode == "focused":
        _put(g, 14, 9 + by, "#")
        _put(g, 15, 9 + by, "#")
        _put(g, 19, 9 + by, "#")
        _put(g, 20, 9 + by, "#")
        _rect(g, 14, 10 + by, 2, 1, "e")
        _rect(g, 19, 10 + by, 2, 1, "e")
    elif eye_mode == "curious":
        _rect(g, 14, 9 + by, 2, 3, "e")
        _rect(g, 19, 9 + by, 2, 3, "e")
        _put(g, 15, 9 + by, "q")
        _put(g, 20, 9 + by, "q")
    elif eye_mode == "look_left":
        _rect(g, 13, 9 + by, 2, 2, "e")
        _rect(g, 18, 9 + by, 2, 2, "e")
        _put(g, 13, 9 + by, "q")
        _put(g, 18, 9 + by, "q")
    elif eye_mode == "look_right":
        _rect(g, 15, 9 + by, 2, 2, "e")
        _rect(g, 20, 9 + by, 2, 2, "e")
        _put(g, 16, 9 + by, "q")
        _put(g, 21, 9 + by, "q")
    elif eye_mode == "sleepy":
        _put(g, 14, 9 + by, "s")
        _put(g, 15, 9 + by, "s")
        _put(g, 19, 9 + by, "s")
        _put(g, 20, 9 + by, "s")
        _put(g, 14, 10 + by, "e")
        _put(g, 15, 10 + by, "e")
        _put(g, 19, 10 + by, "e")
        _put(g, 20, 10 + by, "e")
    elif eye_mode == "bored":
        _put(g, 14, 9 + by, "#")
        _put(g, 15, 9 + by, "#")
        _put(g, 19, 9 + by, "#")
        _put(g, 20, 9 + by, "#")
        _put(g, 14, 10 + by, "e")
        _put(g, 19, 10 + by, "e")

    # --- Cheek blush ---
    if blush:
        _put(g, 13, 12 + by, "c")
        _put(g, 21, 12 + by, "c")

    # --- Monkey Arms ---
    if arms_up:
        _rect(g, 9, 16 + by, 2, 3, "b")
        _put(g, 9, 15 + by, "l")
        _rect(g, 20, 16 + by, 2, 3, "b")
        _put(g, 21, 15 + by, "l")
    else:
        _rect(g, 9, 19 + by, 2, 4, "b")
        _put(g, 9, 23 + by, "l")
        _rect(g, 20, 19 + by, 2, 4, "b")
        _put(g, 21, 23 + by, "l")

    # --- Legs / Feet ---
    l_shift = -1 if leg_phase == 1 else (1 if leg_phase == 3 else 0)
    r_shift = 1 if leg_phase == 1 else (-1 if leg_phase == 3 else 0)
    # Left foot
    _rect(g, 12 + l_shift, 25, 3, 2, "s")
    _rect(g, 12 + l_shift, 27, 3, 1, "#")
    # Right foot
    _rect(g, 17 + r_shift, 25, 3, 2, "b")
    _rect(g, 17 + r_shift, 27, 3, 1, "#")

    # --- Optional Focus Desk, Open Book & Tiny Banana ---
    if show_desk:
        _rect(g, 21, 22, 10, 2, "p")
        for x in range(21, 31):
            _put(g, x, 21, "#")
            _put(g, x, 24, "#")
        _rect(g, 22, 24, 2, 4, "p")
        _rect(g, 28, 24, 2, 4, "p")
        # Open pixel book on desk
        _rect(g, 22, 19, 6, 2, "q")
        _put(g, 24, 19, "p")
        _put(g, 25, 19, "p")
        if book_flip:
            _put(g, 26, 18, "q")
            _put(g, 25, 18, "#")
        # Tiny banana snack on right edge of desk
        _draw_pixels(g, [(29, 20, "h"), (30, 19, "h"), (28, 20, "h")])

    # --- Optional Celebration Sparkles ---
    if sparkle_phase == 1:
        _draw_pixels(g, [(26, 4, "h"), (25, 5, "h"), (27, 5, "h"), (26, 6, "h"), (7, 5, "q")])
    elif sparkle_phase == 2:
        _draw_pixels(g, [(27, 3, "q"), (28, 4, "h"), (26, 4, "h"), (6, 4, "h"), (5, 5, "h"), (7, 5, "h")])

    # --- Optional Petting Heart ---
    if heart:
        _draw_pixels(
            g,
            [
                (24, 3, "c"),
                (26, 3, "c"),
                (23, 4, "c"),
                (24, 4, "c"),
                (25, 4, "c"),
                (26, 4, "c"),
                (27, 4, "c"),
                (24, 5, "c"),
                (25, 5, "c"),
                (26, 5, "c"),
                (25, 6, "c"),
            ],
        )

    return _freeze(g)


def _build_sleeping_monkey(z_phase: int = 0) -> tuple[str, ...]:
    """Curled-up napping monkey with round ear, curly tail, and floating 'z's."""
    g = _blank_grid()
    # Curled body near bottom
    _rect(g, 9, 19, 14, 7, "b")
    _rect(g, 10, 23, 12, 3, "s")
    _rect(g, 11, 21, 6, 3, "l")
    # Bandana peeking out
    _rect(g, 15, 20, 3, 2, "w")
    # Outline
    for x in range(9, 23):
        _put(g, x, 18, "#")
        _put(g, x, 26, "#")
    for y in range(19, 26):
        _put(g, 8, y, "#")
        _put(g, 23, y, "#")
    # Tucked round monkey head on right
    _rect(g, 17, 17, 7, 6, "b")
    _rect(g, 19, 19, 5, 4, "l")
    for x in range(17, 24):
        _put(g, x, 16, "#")
    for y in range(17, 23):
        _put(g, 24, y, "#")
    # Round monkey ear on top-left of head
    _rect(g, 16, 15, 3, 3, "b")
    _put(g, 17, 16, "l")
    _put(g, 16, 14, "#")
    _put(g, 17, 14, "#")
    _put(g, 18, 14, "#")
    # Closed sleeping eye + blush
    _put(g, 20, 20, "#")
    _put(g, 21, 20, "#")
    _put(g, 22, 20, "#")
    _put(g, 19, 21, "c")
    # Curly tail tucked on left
    _draw_pixels(g, [(7, 23, "b"), (6, 22, "b"), (6, 21, "b"), (7, 20, "b"), (5, 22, "#"), (5, 21, "#"), (6, 20, "#")])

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
            _build_standing_monkey(bob_y=0, eye_mode="normal"),
            _build_standing_monkey(bob_y=0, eye_mode="blink"),
            _build_standing_monkey(bob_y=0, eye_mode="normal"),
        ),
        frame_ms=140,
        loop=False,
    ),
    AnimationName.LOOK_AROUND: AnimationSpec(
        frames=(
            _build_standing_monkey(bob_y=0, eye_mode="look_left"),
            _build_standing_monkey(bob_y=0, eye_mode="normal"),
            _build_standing_monkey(bob_y=0, eye_mode="look_right"),
            _build_standing_monkey(bob_y=0, eye_mode="normal"),
        ),
        frame_ms=420,
        loop=False,
    ),
    AnimationName.WALK: AnimationSpec(
        frames=(
            _build_standing_monkey(bob_y=0, arms_up=False, leg_phase=0, tail_wag=0),
            _build_standing_monkey(bob_y=-1, arms_up=True, leg_phase=1, tail_wag=-1),
            _build_standing_monkey(bob_y=0, arms_up=False, leg_phase=2, tail_wag=0),
            _build_standing_monkey(bob_y=-1, arms_up=True, leg_phase=3, tail_wag=1),
        ),
        frame_ms=150,
        loop=True,
    ),
    AnimationName.SLEEP: AnimationSpec(
        frames=(
            _build_sleeping_monkey(z_phase=0),
            _build_sleeping_monkey(z_phase=1),
            _build_sleeping_monkey(z_phase=2),
            _build_sleeping_monkey(z_phase=1),
        ),
        frame_ms=520,
        loop=True,
    ),
    AnimationName.FOCUS_WORK: AnimationSpec(
        frames=(
            _build_standing_monkey(bob_y=0, eye_mode="focused", show_desk=True, book_flip=False),
            _build_standing_monkey(bob_y=0, eye_mode="focused", show_desk=True, book_flip=True),
            _build_standing_monkey(bob_y=1, eye_mode="focused", show_desk=True, book_flip=False),
        ),
        frame_ms=650,
        loop=True,
    ),
    AnimationName.CELEBRATE: AnimationSpec(
        frames=(
            _build_standing_monkey(bob_y=0, arms_up=False, eye_mode="happy", sparkle_phase=1),
            _build_standing_monkey(bob_y=-2, arms_up=True, eye_mode="happy", sparkle_phase=2),
            _build_standing_monkey(bob_y=0, arms_up=False, eye_mode="happy", sparkle_phase=1),
            _build_standing_monkey(bob_y=-1, arms_up=True, eye_mode="happy", sparkle_phase=2),
        ),
        frame_ms=180,
        loop=False,
    ),
    AnimationName.PET_REACT: AnimationSpec(
        frames=(
            _build_standing_monkey(bob_y=0, arms_up=True, eye_mode="happy", heart=True),
            _build_standing_monkey(bob_y=-1, arms_up=False, eye_mode="happy", heart=True),
            _build_standing_monkey(bob_y=0, arms_up=True, eye_mode="happy", heart=True),
        ),
        frame_ms=220,
        loop=False,
    ),
}

_IDLE_BY_MOOD: dict[Mood, AnimationSpec] = {
    mood: AnimationSpec(
        frames=(
            _build_standing_monkey(bob_y=0, arms_up=False, eye_mode=_mood_to_eye(mood), tail_wag=0),
            _build_standing_monkey(bob_y=1, arms_up=False, eye_mode=_mood_to_eye(mood), tail_wag=0),
            _build_standing_monkey(bob_y=0, arms_up=(mood == Mood.HAPPY), eye_mode=_mood_to_eye(mood), tail_wag=1),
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
