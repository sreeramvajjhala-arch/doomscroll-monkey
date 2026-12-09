"""Autonomous dragon animation and gentle desktop movement controller."""

from __future__ import annotations

import random
from dataclasses import dataclass

from doomscroll_dragon.core.models import AnimationName, AppSettings, Mood
from doomscroll_dragon.core.sprites import get_animation


@dataclass(frozen=True)
class WorkArea:
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class DragonRenderState:
    animation: AnimationName
    frame_index: int
    mood: Mood
    facing_left: bool
    x: int
    y: int


class BehaviorController:
    """Drives natural idle animations, reactions, and bounded desktop wandering."""

    def __init__(
        self,
        x: int,
        y: int,
        sprite_px: int = 96,
        rng: random.Random | None = None,
    ) -> None:
        self._x = float(x)
        self._y = float(y)
        self._sprite_px = max(32, sprite_px)
        self._rng = rng or random.Random()

        self._animation = AnimationName.IDLE_BREATHE
        self._frame_index = 0
        self._frame_elapsed_ms = 0
        self._facing_left = False

        self._reaction_animation: AnimationName | None = None
        self._reaction_remaining_ms = 0

        self._walk_target_x: float | None = None
        self._action_cooldown_ms = 2400

    def set_position(self, x: int, y: int) -> None:
        self._x = float(x)
        self._y = float(y)
        self._walk_target_x = None

    def set_sprite_px(self, px: int) -> None:
        self._sprite_px = max(32, px)

    def trigger_pet(self) -> None:
        self._reaction_animation = AnimationName.PET_REACT
        self._reaction_remaining_ms = 1200
        self._walk_target_x = None
        self._switch_animation(AnimationName.PET_REACT)

    def trigger_celebrate(self) -> None:
        self._reaction_animation = AnimationName.CELEBRATE
        self._reaction_remaining_ms = 1800
        self._walk_target_x = None
        self._switch_animation(AnimationName.CELEBRATE)

    def tick(
        self,
        dt_ms: int,
        mood: Mood,
        focus_active: bool,
        is_idle: bool,
        settings: AppSettings,
        work_area: WorkArea,
    ) -> DragonRenderState:
        dt = max(1, dt_ms)
        self._clamp_position(work_area)

        # 1. Temporary one-shot reactions (pet / celebrate) take top visual priority
        if self._reaction_animation is not None:
            self._reaction_remaining_ms -= dt
            if self._reaction_remaining_ms <= 0:
                self._reaction_animation = None
            else:
                self._advance_frame(dt, mood)
                return self._render_state(mood)

        # 2. Active Focus Mode keeps dragon calmly working at its pixel desk
        if focus_active:
            self._walk_target_x = None
            self._switch_animation(AnimationName.FOCUS_WORK)
            self._advance_frame(dt, mood)
            return self._render_state(mood)

        # 3. Idle user or Sleepy mood curls up to nap
        if is_idle or (mood == Mood.SLEEPY and self._animation == AnimationName.SLEEP):
            self._walk_target_x = None
            self._switch_animation(AnimationName.SLEEP)
            self._advance_frame(dt, mood)
            return self._render_state(mood)

        # 4. Ongoing walk toward target
        if self._walk_target_x is not None:
            if not settings.allow_wandering:
                self._walk_target_x = None
                self._switch_animation(AnimationName.IDLE_BREATHE)
            else:
                self._step_walk(dt, work_area)
                self._advance_frame(dt, mood)
                return self._render_state(mood)

        # 5. Autonomous idle behavior decisions
        self._action_cooldown_ms -= dt
        spec = get_animation(self._animation, mood)
        finished_once = self._advance_frame(dt, mood)

        if not spec.loop and finished_once:
            self._switch_animation(AnimationName.IDLE_BREATHE)

        if self._action_cooldown_ms <= 0 and self._animation == AnimationName.IDLE_BREATHE:
            self._choose_next_idle_action(mood, settings, work_area)

        return self._render_state(mood)

    def _switch_animation(self, anim: AnimationName) -> None:
        if self._animation != anim:
            self._animation = anim
            self._frame_index = 0
            self._frame_elapsed_ms = 0

    def _advance_frame(self, dt_ms: int, mood: Mood) -> bool:
        spec = get_animation(self._animation, mood)
        self._frame_elapsed_ms += dt_ms
        finished = False
        while self._frame_elapsed_ms >= spec.frame_ms:
            self._frame_elapsed_ms -= spec.frame_ms
            if self._frame_index + 1 < len(spec.frames):
                self._frame_index += 1
            elif spec.loop:
                self._frame_index = 0
            else:
                finished = True
                break
        return finished

    def _choose_next_idle_action(self, mood: Mood, settings: AppSettings, work_area: WorkArea) -> None:
        base_cooldown = 4500 if settings.calm_mode else 2600
        self._action_cooldown_ms = self._rng.randint(base_cooldown, base_cooldown + 3000)

        roll = self._rng.random()
        if mood == Mood.SLEEPY and roll < 0.45:
            self._switch_animation(AnimationName.SLEEP)
            return
        if roll < 0.35:
            self._switch_animation(AnimationName.IDLE_BLINK)
            return
        if roll < 0.62:
            self._switch_animation(AnimationName.LOOK_AROUND)
            return
        if settings.allow_wandering and not settings.calm_mode and roll < 0.85:
            max_x = max(work_area.x, work_area.x + work_area.width - self._sprite_px)
            delta = self._rng.choice([-1, 1]) * self._rng.randint(48, 160)
            target = max(float(work_area.x), min(float(max_x), self._x + delta))
            if abs(target - self._x) >= 16:
                self._walk_target_x = target
                self._facing_left = target < self._x
                self._switch_animation(AnimationName.WALK)

    def _step_walk(self, dt_ms: int, work_area: WorkArea) -> None:
        assert self._walk_target_x is not None
        speed_px_per_sec = 46.0
        step = speed_px_per_sec * (dt_ms / 1000.0)
        diff = self._walk_target_x - self._x
        if abs(diff) <= step:
            self._x = self._walk_target_x
            self._walk_target_x = None
            self._switch_animation(AnimationName.IDLE_BREATHE)
        else:
            self._x += step if diff > 0 else -step
            self._facing_left = diff < 0
        self._clamp_position(work_area)

    def _clamp_position(self, area: WorkArea) -> None:
        max_x = max(area.x, area.x + area.width - self._sprite_px)
        max_y = max(area.y, area.y + area.height - self._sprite_px)
        self._x = max(float(area.x), min(float(max_x), self._x))
        self._y = max(float(area.y), min(float(max_y), self._y))

    def _render_state(self, mood: Mood) -> DragonRenderState:
        return DragonRenderState(
            animation=self._animation,
            frame_index=self._frame_index,
            mood=mood,
            facing_left=self._facing_left,
            x=int(round(self._x)),
            y=int(round(self._y)),
        )
