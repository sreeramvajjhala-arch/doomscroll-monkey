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


def test_wandering_stays_within_work_area_bounds():
    ctrl = BehaviorController(x=1850, y=1000, sprite_px=96, rng=random.Random(7))
    area = WorkArea(0, 0, 1920, 1080)
    for _ in range(300):
        state = ctrl.tick(100, Mood.CURIOUS, False, False, AppSettings(allow_wandering=True), area)
        assert area.x <= state.x <= area.x + area.width - 96
        assert area.y <= state.y <= area.y + area.height - 96
