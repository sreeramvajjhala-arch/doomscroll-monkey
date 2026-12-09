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
