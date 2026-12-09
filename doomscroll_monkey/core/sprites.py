"""Handcrafted 32x32 pixel-art monkey sprites with multi-tone shading and palettes."""

from __future__ import annotations

from dataclasses import dataclass

from doomscroll_monkey.core.models import AnimationName, Mood

SPRITE_SIZE = 32

GLYPH_ROLES: dict[str, str] = {
    ".": "transparent",
    "#": "outline",
    "t": "body_highlight",
    "b": "body",
    "s": "body_shadow",
    "l": "belly",
    "m": "belly_shadow",
    "w": "wing",
    "a": "accent_shadow",
    "h": "horn",
    "e": "eye",
    "c": "cheek",
    "p": "prop_primary",
    "q": "prop_secondary",
}

PALETTES: dict[str, dict[str, str]] = {
    "moss": {
        "outline": "#221712",
        "body_highlight": "#B47A53",
        "body": "#8F5A3C",
        "body_shadow": "#613924",
        "belly": "#F7DEC0",
        "belly_shadow": "#DFB88E",
        "wing": "#63B37E",
        "accent_shadow": "#3F7D55",
        "horn": "#F7D969",
        "eye": "#1A120E",
        "cheek": "#F09094",
        "prop_primary": "#B8784A",
        "prop_secondary": "#FAF2E1",
    },
    "ember": {
        "outline": "#261513",
        "body_highlight": "#CF7654",
        "body": "#AB5339",
        "body_shadow": "#753220",
        "belly": "#FCE3C5",
        "belly_shadow": "#E5BC93",
        "wing": "#F08365",
        "accent_shadow": "#BA553C",
        "horn": "#FAE078",
        "eye": "#1E110F",
        "cheek": "#FF9B95",
        "prop_primary": "#A66A43",
        "prop_secondary": "#FFF5E4",
    },
    "dusk": {
        "outline": "#1C1726",
        "body_highlight": "#937CA6",
        "body": "#6E5A80",
        "body_shadow": "#4B3B59",
        "belly": "#F1E5FA",
        "belly_shadow": "#D4C0E3",
        "wing": "#B296E0",
        "accent_shadow": "#7D62AD",
        "horn": "#F5DE93",
        "eye": "#171321",
        "cheek": "#F29BB9",
        "prop_primary": "#9E7354",
        "prop_secondary": "#FAF2E8",
    },
    "slate": {
        "outline": "#181F29",
        "body_highlight": "#9FB0C2",
        "body": "#768799",
        "body_shadow": "#505E6E",
        "belly": "#EDF3F8",
        "belly_shadow": "#CBD8E4",
        "wing": "#7EB4E0",
        "accent_shadow": "#5282AB",
        "horn": "#F5DA82",
        "eye": "#131921",
        "cheek": "#F29BA8",
        "prop_primary": "#A67653",
        "prop_secondary": "#F7F1E4",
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


def _auto_outline(grid: list[list[str]], skip: set[str] | None = None) -> None:
    """Add crisp 1px dark outline around non-transparent pixels without overwriting sprite interior."""
    ignored = {".", "#"} | (skip or set())
    to_outline: list[tuple[int, int]] = []
    for y in range(SPRITE_SIZE):
        for x in range(SPRITE_SIZE):
            if grid[y][x] != ".":
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SPRITE_SIZE and 0 <= ny < SPRITE_SIZE:
                    if grid[ny][nx] not in ignored:
                        to_outline.append((x, y))
                        break
    for x, y in to_outline:
        grid[y][x] = "#"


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
    """Compose a rounded, shaded 32x32 chibi pixel-art monkey."""
    g = _blank_grid()
    by = bob_y

    # --- 1. Lively Curly Tail (left side, smooth S-curve with highlight & shadow) ---
    ty = 21 + by + tail_wag
    _draw_pixels(
        g,
        [
            # Base attached to lower back
            (9, ty + 1, "s"),
            (8, ty + 1, "s"),
            (7, ty + 1, "b"),
            (6, ty + 1, "s"),
            (6, ty, "b"),
            (5, ty, "s"),
            (5, ty - 1, "b"),
            (4, ty - 2, "b"),
            (4, ty - 3, "t"),
            (5, ty - 4, "t"),
            (6, ty - 4, "t"),
            (7, ty - 4, "b"),
            (7, ty - 3, "b"),
            (6, ty - 2, "s"),
        ],
    )

    # --- 2. Rounded Torso, Plump Belly & Shaded Bandana ---
    _rect(g, 11, 18 + by, 10, 7, "b")
    _rect(g, 12, 17 + by, 8, 9, "b")
    # Shading on sides & lower torso
    _rect(g, 11, 22 + by, 2, 3, "s")
    _rect(g, 19, 22 + by, 2, 3, "s")
    _rect(g, 12, 24 + by, 8, 2, "s")
    # Rounded belly patch with warm shadow rim
    _rect(g, 13, 20 + by, 6, 4, "l")
    _rect(g, 14, 19 + by, 4, 5, "l")
    _rect(g, 14, 24 + by, 4, 1, "m")
    _put(g, 13, 23 + by, "m")
    _put(g, 18, 23 + by, "m")
    # Cozy bandana with fold shadow & little knot tail
    _rect(g, 12, 17 + by, 8, 2, "w")
    _rect(g, 12, 18 + by, 8, 1, "a")
    _draw_pixels(g, [(14, 19 + by, "w"), (15, 19 + by, "w"), (14, 20 + by, "a")])

    # --- 3. Rounded Monkey Arms & Paws ---
    if show_desk:
        # Left arm relaxed, right arm resting toward desk/book
        _draw_pixels(
            g,
            [
                (10, 19 + by, "b"),
                (10, 20 + by, "b"),
                (10, 21 + by, "s"),
                (10, 22 + by, "l"),
                (20, 19 + by, "t"),
                (21, 19 + by, "b"),
                (22, 20 + by, "l"),
            ],
        )
    elif arms_up:
        _draw_pixels(
            g,
            [
                (10, 17 + by, "t"),
                (9, 16 + by, "b"),
                (9, 15 + by, "l"),
                (10, 15 + by, "l"),
                (21, 17 + by, "t"),
                (22, 16 + by, "b"),
                (21, 15 + by, "l"),
                (22, 15 + by, "l"),
            ],
        )
    else:
        _draw_pixels(
            g,
            [
                (10, 19 + by, "t"),
                (10, 20 + by, "b"),
                (10, 21 + by, "b"),
                (10, 22 + by, "s"),
                (10, 23 + by, "l"),
                (21, 19 + by, "t"),
                (21, 20 + by, "b"),
                (21, 21 + by, "b"),
                (21, 22 + by, "s"),
                (21, 23 + by, "l"),
            ],
        )

    # --- 4. Rounded Feet / Paws ---
    l_shift = -1 if leg_phase == 1 else (1 if leg_phase == 3 else 0)
    r_shift = 1 if leg_phase == 1 else (-1 if leg_phase == 3 else 0)
    # Left foot
    _rect(g, 12 + l_shift, 25, 3, 2, "s")
    _put(g, 12 + l_shift, 26, "l")
    _put(g, 13 + l_shift, 26, "m")
    # Right foot
    _rect(g, 17 + r_shift, 25, 3, 2, "b")
    _put(g, 18 + r_shift, 26, "l")
    _put(g, 19 + r_shift, 26, "l")

    # --- 5. Big Cute Round Monkey Ears (cupped with inner tan + highlight) ---
    # Left ear
    _rect(g, 8, 9 + by, 3, 4, "b")
    _put(g, 9, 8 + by, "t")
    _put(g, 10, 8 + by, "t")
    _put(g, 8, 9 + by, "t")
    _rect(g, 9, 10 + by, 2, 2, "l")
    _put(g, 9, 11 + by, "m")
    _put(g, 9, 12 + by, "s")
    # Right ear
    _rect(g, 21, 9 + by, 3, 4, "b")
    _put(g, 21, 8 + by, "t")
    _put(g, 22, 8 + by, "t")
    _put(g, 23, 9 + by, "t")
    _rect(g, 21, 10 + by, 2, 2, "l")
    _put(g, 22, 11 + by, "m")
    _put(g, 22, 12 + by, "s")

    # --- 6. Plump Rounded Chibi Head with Forehead Highlight & Curled Tuft ---
    _rect(g, 11, 7 + by, 10, 9, "b")
    _rect(g, 12, 6 + by, 8, 11, "b")
    _rect(g, 10, 8 + by, 12, 7, "b")
    # Sunlit crown highlight
    _rect(g, 13, 6 + by, 6, 1, "t")
    _rect(g, 12, 7 + by, 8, 1, "t")
    # Cute curled hair tuft on top
    _draw_pixels(
        g,
        [
            (15, 5 + by, "t"),
            (16, 5 + by, "t"),
            (16, 4 + by, "t"),
            (17, 4 + by, "b"),
            (17, 5 + by, "b"),
        ],
    )
    # Soft side shading on cheeks/jaw
    _put(g, 10, 14 + by, "s")
    _put(g, 21, 14 + by, "s")
    _put(g, 11, 15 + by, "s")
    _put(g, 20, 15 + by, "s")

    # --- 7. Classic Heart-Shaped Monkey Face Mask & Rounded Muzzle ---
    # Two rounded eye arches
    _rect(g, 12, 9 + by, 4, 4, "l")
    _rect(g, 16, 9 + by, 4, 4, "l")
    _rect(g, 13, 8 + by, 2, 1, "l")
    _rect(g, 17, 8 + by, 2, 1, "l")
    # Wider lower muzzle
    _rect(g, 11, 12 + by, 10, 4, "l")
    _rect(g, 12, 15 + by, 8, 2, "l")
    # Subtle muzzle bottom shading
    _rect(g, 13, 16 + by, 6, 1, "m")
    _put(g, 11, 15 + by, "m")
    _put(g, 20, 15 + by, "m")
    # Widow's peak fur dip between eye arches
    _put(g, 15, 8 + by, "b")
    _put(g, 16, 8 + by, "b")
    _put(g, 15, 9 + by, "b")
    _put(g, 16, 9 + by, "b")

    # --- 8. Cute Button Nose & Expressive Smile ---
    _put(g, 15, 12 + by, "s")
    _put(g, 16, 12 + by, "s")
    if eye_mode in {"happy", "curious"}:
        # Cheerful curved smile cleanly separated from nose
        _draw_pixels(
            g,
            [
                (14, 14 + by, "s"),
                (15, 15 + by, "s"),
                (16, 15 + by, "s"),
                (17, 14 + by, "s"),
            ],
        )
    elif eye_mode == "bored":
        _draw_pixels(g, [(15, 14 + by, "s"), (16, 14 + by, "s")])
    else:
        # Gentle warm smile
        _draw_pixels(g, [(14, 14 + by, "m"), (15, 15 + by, "s"), (16, 15 + by, "s"), (17, 14 + by, "m")])

    # --- 9. Expressive Eyes (left eye x=13..14, right eye x=17..18) ---
    if eye_mode == "normal":
        _rect(g, 13, 10 + by, 2, 2, "e")
        _rect(g, 17, 10 + by, 2, 2, "e")
        _put(g, 13, 10 + by, "q")
        _put(g, 17, 10 + by, "q")
    elif eye_mode == "blink":
        _draw_pixels(
            g,
            [
                (13, 11 + by, "e"),
                (14, 11 + by, "e"),
                (17, 11 + by, "e"),
                (18, 11 + by, "e"),
            ],
        )
    elif eye_mode == "happy":
        # Warm curved ^ ^ happy squint
        _draw_pixels(
            g,
            [
                (12, 11 + by, "e"),
                (13, 10 + by, "e"),
                (14, 10 + by, "e"),
                (15, 11 + by, "e"),
                (16, 11 + by, "e"),
                (17, 10 + by, "e"),
                (18, 10 + by, "e"),
                (19, 11 + by, "e"),
            ],
        )
    elif eye_mode == "focused":
        _draw_pixels(
            g,
            [
                (13, 10 + by, "s"),
                (14, 10 + by, "e"),
                (13, 11 + by, "e"),
                (14, 11 + by, "e"),
                (17, 10 + by, "e"),
                (18, 10 + by, "s"),
                (17, 11 + by, "e"),
                (18, 11 + by, "e"),
                (13, 11 + by, "q"),
                (17, 11 + by, "q"),
            ],
        )
    elif eye_mode == "curious":
        _rect(g, 13, 9 + by, 2, 3, "e")
        _rect(g, 17, 9 + by, 2, 3, "e")
        _put(g, 13, 9 + by, "q")
        _put(g, 17, 9 + by, "q")
    elif eye_mode == "look_left":
        _rect(g, 12, 10 + by, 2, 2, "e")
        _rect(g, 16, 10 + by, 2, 2, "e")
        _put(g, 12, 10 + by, "q")
        _put(g, 16, 10 + by, "q")
    elif eye_mode == "look_right":
        _rect(g, 14, 10 + by, 2, 2, "e")
        _rect(g, 18, 10 + by, 2, 2, "e")
        _put(g, 15, 10 + by, "q")
        _put(g, 19, 10 + by, "q")
    elif eye_mode == "sleepy":
        _draw_pixels(
            g,
            [
                (13, 10 + by, "m"),
                (14, 10 + by, "m"),
                (13, 11 + by, "e"),
                (14, 11 + by, "e"),
                (17, 10 + by, "m"),
                (18, 10 + by, "m"),
                (17, 11 + by, "e"),
                (18, 11 + by, "e"),
            ],
        )
    elif eye_mode == "bored":
        _draw_pixels(
            g,
            [
                (13, 10 + by, "s"),
                (14, 10 + by, "s"),
                (13, 11 + by, "e"),
                (14, 11 + by, "e"),
                (17, 10 + by, "s"),
                (18, 10 + by, "s"),
                (17, 11 + by, "e"),
                (18, 11 + by, "e"),
            ],
        )

    # --- 10. Rosy Oval Cheeks ---
    if blush:
        _draw_pixels(
            g,
            [
                (11, 13 + by, "c"),
                (12, 13 + by, "c"),
                (19, 13 + by, "c"),
                (20, 13 + by, "c"),
            ],
        )

    # --- 11. Optional Focus Desk, Open Book & Curved Banana ---
    if show_desk:
        _rect(g, 21, 22, 10, 2, "p")
        _rect(g, 22, 24, 2, 4, "p")
        _rect(g, 28, 24, 2, 4, "p")
        # Open pixel book
        _rect(g, 22, 19, 6, 3, "q")
        _put(g, 24, 20, "m")
        _put(g, 25, 20, "m")
        if book_flip:
            _draw_pixels(g, [(26, 18, "q"), (27, 18, "q")])
        # Cute curved banana on desk corner
        _draw_pixels(g, [(28, 21, "h"), (29, 21, "h"), (30, 20, "h"), (30, 19, "s")])

    # Crisp 1px outline around the whole monkey + desk
    _auto_outline(g)

    # --- 12. Floating Effects (drawn after outline so sparkles & hearts stay bright) ---
    if sparkle_phase == 1:
        _draw_pixels(
            g,
            [
                (26, 4, "h"),
                (25, 5, "h"),
                (26, 5, "q"),
                (27, 5, "h"),
                (26, 6, "h"),
                (5, 5, "q"),
                (4, 6, "h"),
                (6, 6, "h"),
            ],
        )
    elif sparkle_phase == 2:
        _draw_pixels(
            g,
            [
                (27, 3, "q"),
                (26, 4, "h"),
                (27, 4, "q"),
                (28, 4, "h"),
                (27, 5, "h"),
                (5, 4, "h"),
                (4, 5, "h"),
                (5, 5, "q"),
                (6, 5, "h"),
                (5, 6, "h"),
            ],
        )

    if heart:
        _draw_pixels(
            g,
            [
                (24, 3, "c"),
                (26, 3, "c"),
                (23, 4, "c"),
                (24, 4, "q"),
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
    """Cozy curled-up napping monkey with rounded back, ear, tucked paws, and floating 'z's."""
    g = _blank_grid()

    # Curled plush body
    _rect(g, 9, 19, 14, 7, "b")
    _rect(g, 10, 18, 12, 8, "b")
    # Highlight along top curve of back
    _rect(g, 11, 18, 7, 1, "t")
    _rect(g, 10, 19, 6, 1, "t")
    # Lower shadow
    _rect(g, 10, 24, 13, 2, "s")
    # Soft belly peek & bandana
    _rect(g, 11, 21, 5, 3, "l")
    _rect(g, 12, 23, 4, 1, "m")
    _rect(g, 16, 20, 2, 3, "w")
    _put(g, 16, 22, "a")

    # Tucked round monkey head resting on paws
    _rect(g, 18, 18, 7, 7, "b")
    _rect(g, 19, 17, 5, 8, "b")
    _rect(g, 19, 17, 4, 1, "t")
    # Face mask
    _rect(g, 20, 19, 5, 5, "l")
    _rect(g, 21, 23, 3, 1, "m")
    # Round ear on top-left of head
    _rect(g, 17, 15, 3, 3, "b")
    _put(g, 18, 15, "t")
    _put(g, 18, 16, "l")
    # Peaceful closed sleeping eye & rosy cheek
    _draw_pixels(
        g,
        [
            (21, 21, "e"),
            (22, 21, "e"),
            (23, 21, "e"),
            (20, 22, "c"),
            (21, 22, "c"),
        ],
    )
    # Tucked little front paw under chin
    _rect(g, 21, 24, 3, 2, "l")
    _put(g, 22, 25, "m")

    # Curly tail snugly wrapped on left
    _draw_pixels(
        g,
        [
            (8, 24, "s"),
            (7, 23, "b"),
            (6, 22, "b"),
            (6, 21, "t"),
            (7, 20, "t"),
            (8, 20, "b"),
        ],
    )

    _auto_outline(g)

    # Floating crisp pixel 'Z's
    zy = 11 - z_phase
    _draw_pixels(
        g,
        [
            (22, zy, "q"),
            (23, zy, "q"),
            (24, zy, "q"),
            (23, zy + 1, "q"),
            (22, zy + 2, "q"),
            (23, zy + 2, "q"),
            (24, zy + 2, "q"),
        ],
    )
    if z_phase >= 1:
        _draw_pixels(
            g,
            [
                (26, zy - 3, "q"),
                (27, zy - 3, "q"),
                (26, zy - 2, "q"),
                (27, zy - 2, "q"),
            ],
        )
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
