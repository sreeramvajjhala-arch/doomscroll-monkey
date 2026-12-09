"""Nearest-neighbor QPixmap compiler and cache for code-defined 32x32 pixel sprites."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap

from doomscroll_dragon.core.models import AnimationName, Mood
from doomscroll_dragon.core.sprites import GLYPH_ROLES, SPRITE_SIZE, get_animation, get_palette


class SpriteRenderer:
    """Compiles 32x32 code-defined frames into cached, crisp nearest-neighbor QPixmaps."""

    def __init__(self) -> None:
        self._cache: dict[tuple[AnimationName, int, Mood, str, int, bool], QPixmap] = {}

    def render_frame(
        self,
        animation: AnimationName,
        frame_index: int,
        mood: Mood,
        palette_name: str,
        scale: int = 3,
        facing_left: bool = False,
    ) -> QPixmap:
        clamped_scale = max(1, min(6, int(scale)))
        spec = get_animation(animation, mood)
        idx = frame_index % len(spec.frames)
        key = (animation, idx, mood, palette_name, clamped_scale, facing_left)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        frame = spec.frames[idx]
        palette = get_palette(palette_name)
        img = QImage(SPRITE_SIZE, SPRITE_SIZE, QImage.Format.Format_ARGB32)
        img.fill(Qt.GlobalColor.transparent)

        color_map = {
            glyph: QColor(palette[role])
            for glyph, role in GLYPH_ROLES.items()
            if role != "transparent"
        }

        for y, row in enumerate(frame):
            for x, ch in enumerate(row):
                color = color_map.get(ch)
                if color is not None:
                    px = (SPRITE_SIZE - 1 - x) if facing_left else x
                    img.setPixelColor(px, y, color)

        target_px = SPRITE_SIZE * clamped_scale
        scaled = img.scaled(
            target_px,
            target_px,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )
        pm = QPixmap.fromImage(scaled)
        self._cache[key] = pm
        return pm

    def render_icon(self, palette_name: str = "moss") -> QIcon:
        pm = self.render_frame(AnimationName.IDLE_BREATHE, 0, Mood.HAPPY, palette_name, scale=2)
        return QIcon(pm)
