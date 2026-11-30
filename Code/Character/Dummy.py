from pico2d import SDLK_DOWN, SDLK_a, SDLK_d, SDLK_j, SDLK_l, SDLK_s

from Character.Ezra import EZRA_UI_PORTRAIT_PATH, Ezra
from Character.SpriteUtils import Rect


class Dummy(Ezra):
    """An AI-controlled Ezra opponent."""

    UI_PORTRAIT_PATH = EZRA_UI_PORTRAIT_PATH
    ATTACK_RANGE_RATIO = 1.15
    GUARD_RANGE_RATIO = 2.2
    DASH_START_RANGE_RATIO = 2.6
    AI_REACTION_SPEED = 2 / 3
    AI_GUARD_REACTION_THRESHOLD = Ezra.SKILL_FRAME_DURATIONS[0]

    def __init__(
        self,
        center: tuple[int, int],
        visible_height: int,
        speed: float = 420.0,
    ) -> None:
        super().__init__(center, speed, visible_height)
        self._ai_skill_key_held = False
        self._ai_guard_reaction_progress = 0.0
        self._facing_left = True
        self._last_direction = (-1.0, 0.0)
        self._set_image_preserving_feet(self._idle_left_image)

    def respawn(self, center_x: float, bottom_y: float) -> None:
        super().respawn(center_x, bottom_y)
        self._ai_skill_key_held = False
        self._ai_guard_reaction_progress = 0.0
        self._skill_key_was_pressed = False
        self._dash_key_was_pressed = False
        self._facing_left = True
        self._last_direction = (-1.0, 0.0)
        self._set_image_preserving_feet(self._idle_left_image)

    def update_ai(self, dt: float, target: Ezra, bounds: Rect) -> None:
        offset_x = target.rect.centerx - self.rect.centerx
        distance = abs(offset_x)
        if offset_x != 0:
            self._facing_left = offset_x < 0
            self._last_direction = (
                -1.0 if self._facing_left else 1.0,
                0.0,
            )

        guard_threat = (
            target.is_attacking
            and distance <= self.rect.width * self.GUARD_RANGE_RATIO
        )
        if guard_threat:
            self._ai_guard_reaction_progress += dt * self.AI_REACTION_SPEED
        else:
            self._ai_guard_reaction_progress = 0.0

        keys: set[int] = set()
        if self._ai_skill_key_held:
            self._ai_skill_key_held = False
        elif self._is_skilling:
            if (
                self._skill_combo_available
                and self._skill_elapsed >= self.SKILL_FRAME_DURATIONS[0]
            ) or (
                self._skill_finisher_available
                and self._skill_elapsed >= self.SKILL_FRAME_DURATIONS[0]
            ):
                keys.add(SDLK_j)
                self._ai_skill_key_held = True
        elif self.is_invulnerable or self.is_dashing:
            pass
        elif guard_threat:
            if (
                self._ai_guard_reaction_progress
                >= self.AI_GUARD_REACTION_THRESHOLD
            ):
                keys.add(SDLK_DOWN)
        elif distance <= self.rect.width * self.ATTACK_RANGE_RATIO:
            if self._skill_cooldown_remaining == 0.0:
                keys.add(SDLK_j)
                self._ai_skill_key_held = True
        elif (
            distance >= self.rect.width * self.DASH_START_RANGE_RATIO
            and self._dash_cooldown_remaining == 0.0
        ):
            keys.add(SDLK_l)
        elif offset_x != 0:
            keys.add(SDLK_d if offset_x > 0 else SDLK_a)

        self.update(dt, keys, bounds)

    def update(self, dt: float, keys: set[int], bounds: Rect) -> None:
        if SDLK_DOWN in keys:
            keys = (keys - {SDLK_DOWN}) | {SDLK_s}
        super().update(dt, keys, bounds)
