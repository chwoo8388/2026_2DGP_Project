from math import hypot
from pathlib import Path

from pico2d import SDLK_DOWN, SDLK_LEFT, SDLK_RIGHT

from Character.SpriteUtils import (
    Rect,
    SpriteImage,
    load_sprite_image,
    scale_to_visible_height,
)


EZRA_SPRITE_DIR = Path(__file__).resolve().parents[2] / "Sprite" / "Ezra_Sprite"
EZRA_IDLE_SPRITE_PATH = EZRA_SPRITE_DIR / "skill2_1.png"
EZRA_MOVE_SPRITE_PATH = EZRA_SPRITE_DIR / "move.png"
EZRA_DAMAGE_SPRITE_PATH = EZRA_SPRITE_DIR / "dmg.png"


class Dummy:
    """A character controlled with the arrow keys."""

    UI_PORTRAIT_PATH = EZRA_SPRITE_DIR.parent / "UI" / "Ezra_CharacterPortrait.png"
    GRAVITY = 1800.0
    MAX_FALL_SPEED = 1200.0
    HIT_STUN_DURATION = 0.55
    DAMAGE_DISPLAY_DURATION = 0.55
    DAMAGE_HIT_STOP_DURATION = 0.45
    HIT_FLASH_INTERVAL = 0.08
    MAX_HEALTH = 100
    KNOCKBACK_BASE_SPEED = 180.0
    KNOCKBACK_SPEED_PER_DAMAGE = 9.0
    KNOCKBACK_UP_BASE_SPEED = 140.0
    KNOCKBACK_UP_PER_DAMAGE = 4.0
    HITBOX_WIDTH_RATIO = 0.7
    HITBOX_HEIGHT_RATIO = 0.9

    def __init__(
        self,
        center: tuple[int, int],
        visible_height: int,
        speed: float = 420.0,
    ) -> None:
        if visible_height <= 0:
            raise ValueError("visible_height must be greater than zero")
        if speed <= 0:
            raise ValueError("speed must be greater than zero")

        self.speed = speed
        self.vertical_velocity = 0.0
        self._idle_image = self._load_image(
            EZRA_IDLE_SPRITE_PATH, visible_height
        )
        self._idle_left_image = self._idle_image.flipped()
        self._move_image = self._load_image(
            EZRA_MOVE_SPRITE_PATH, visible_height
        )
        self._move_left_image = self._move_image.flipped()
        self._guard_image = self._load_image(
            EZRA_SPRITE_DIR / "gud.png", visible_height
        )
        self._guard_left_image = self._guard_image.flipped()
        self._damage_image = self._load_image(
            EZRA_DAMAGE_SPRITE_PATH, visible_height
        )
        self._damage_left_image = self._damage_image.flipped()
        self._facing_left = True
        self._stun_remaining = 0.0
        self._hit_flash_elapsed = 0.0
        self._damage_display_remaining = 0.0
        self._hit_stop_remaining = 0.0
        self._is_guarding = False
        self._knockback_velocity_x = 0.0
        self._is_knocked_back = False
        self.health = self.MAX_HEALTH
        self.damage_taken = 0
        self.image = self._idle_left_image
        self.rect = Rect(
            round(center[0] - self.image.width / 2),
            round(center[1] - self.image.height / 2),
            self.image.width,
            self.image.height,
        )

    def take_hit(
        self,
        damage: int,
        knockback_direction: float = 1.0,
        apply_knockback: bool = True,
        guarded: bool = False,
    ) -> None:
        if self.is_invulnerable:
            return
        if guarded:
            damage = 1
        self.health = max(0, self.health - damage)
        self.damage_taken += damage
        if guarded:
            self._damage_display_remaining = 0.0
            self._stun_remaining = 0.0
            self._is_knocked_back = False
            self._hit_flash_elapsed = 0.0
            self._hit_stop_remaining = 0.0
            self._knockback_velocity_x = 0.0
            guard_image = (
                self._guard_left_image
                if self._facing_left
                else self._guard_image
            )
            self._set_image(guard_image)
            return

        self._damage_display_remaining = self.DAMAGE_DISPLAY_DURATION
        damage_image = (
            self._damage_left_image
            if self._facing_left
            else self._damage_image
        )
        self._set_image(damage_image)
        if apply_knockback:
            self._stun_remaining = self.HIT_STUN_DURATION
            self._is_knocked_back = True
            self._hit_flash_elapsed = 0.0
            direction = 1.0 if knockback_direction >= 0 else -1.0
            self._knockback_velocity_x = direction * (
                self.KNOCKBACK_BASE_SPEED
                + self.damage_taken * self.KNOCKBACK_SPEED_PER_DAMAGE
            )
            self.vertical_velocity = -(
                self.KNOCKBACK_UP_BASE_SPEED
                + self.damage_taken * self.KNOCKBACK_UP_PER_DAMAGE
            )
        else:
            self._knockback_velocity_x = 0.0
            self._stun_remaining = 0.0
            self._hit_flash_elapsed = 0.0
            self._hit_stop_remaining = self.DAMAGE_HIT_STOP_DURATION

    @property
    def is_invulnerable(self) -> bool:
        return self._stun_remaining > 0.0

    @property
    def is_guarding(self) -> bool:
        return self._is_guarding

    @property
    def hit_flash_visible(self) -> bool:
        if not self.is_invulnerable:
            return True
        return int(self._hit_flash_elapsed / self.HIT_FLASH_INTERVAL) % 2 == 0

    @property
    def is_knocked_back(self) -> bool:
        return self._is_knocked_back

    def on_landed(self) -> None:
        self._is_knocked_back = False
        self._damage_display_remaining = 0.0

    def respawn(self, center_x: float, bottom_y: float) -> None:
        self.vertical_velocity = 0.0
        self._stun_remaining = 0.0
        self._hit_flash_elapsed = 0.0
        self._damage_display_remaining = 0.0
        self._hit_stop_remaining = 0.0
        self._is_guarding = False
        self._knockback_velocity_x = 0.0
        self._is_knocked_back = False
        self._facing_left = True
        self._set_image(self._idle_left_image)
        self.rect.centerx = center_x
        self.rect.bottom = bottom_y

    @property
    def hitbox(self) -> Rect:
        width = max(1, round(self.rect.width * self.HITBOX_WIDTH_RATIO))
        height = max(1, round(self.rect.height * self.HITBOX_HEIGHT_RATIO))
        return Rect(
            round(self.rect.centerx - width / 2),
            round(self.rect.bottom - height),
            width,
            height,
        )

    @staticmethod
    def _load_image(image_path: Path, visible_height: int) -> SpriteImage:
        image = load_sprite_image(image_path)
        return scale_to_visible_height(image, visible_height)

    def _set_image(self, image: SpriteImage) -> None:
        if self.image is image:
            return
        bottom_center = self.rect.midbottom
        self.image = image
        self.rect = Rect(0, 0, image.width, image.height)
        self.rect.midbottom = bottom_center

    def _update_knockback(self, dt: float) -> None:
        if abs(self._knockback_velocity_x) < 1.0:
            self._knockback_velocity_x = 0.0
            return

        self.rect.x += round(self._knockback_velocity_x * dt)
        self._knockback_velocity_x *= max(0.0, 1.0 - 2.0 * dt)

    def update(
        self,
        dt: float,
        keys: set[int],
        bounds: Rect,
    ) -> None:
        self._is_guarding = False
        if self._is_knocked_back:
            damage_image = (
                self._damage_left_image
                if self._facing_left
                else self._damage_image
            )
            self._set_image(damage_image)

        if self._hit_stop_remaining > 0:
            hit_stop_time = min(dt, self._hit_stop_remaining)
            self._hit_stop_remaining = max(
                0.0,
                self._hit_stop_remaining - hit_stop_time,
            )
            self._damage_display_remaining = max(
                0.0,
                self._damage_display_remaining - hit_stop_time,
            )
            dt -= hit_stop_time
            if dt <= 0:
                return

        self._update_knockback(dt)
        if self._stun_remaining > 0:
            stun_time = min(dt, self._stun_remaining)
            self._hit_flash_elapsed += stun_time
            self._damage_display_remaining = max(
                0.0,
                self._damage_display_remaining - stun_time,
            )
            self._stun_remaining = max(
                0.0,
                self._stun_remaining - stun_time,
            )
            self.vertical_velocity = min(
                self.vertical_velocity + self.GRAVITY * stun_time,
                self.MAX_FALL_SPEED,
            )
            self.rect.y += round(self.vertical_velocity * stun_time)
            dt -= stun_time
            if self._stun_remaining > 0:
                return

        self._damage_display_remaining = max(
            0.0,
            self._damage_display_remaining - dt,
        )

        guarding = SDLK_DOWN in keys
        self._is_guarding = guarding
        input_horizontal = int(SDLK_RIGHT in keys) - int(SDLK_LEFT in keys)
        if input_horizontal != 0:
            self._facing_left = input_horizontal < 0
        horizontal = 0 if guarding else input_horizontal
        vertical = 0
        moving = horizontal != 0

        if guarding:
            next_image = (
                self._guard_left_image
                if self._facing_left
                else self._guard_image
            )
        elif moving:
            distance = hypot(horizontal, vertical)
            horizontal /= distance
            vertical /= distance
            if self._damage_display_remaining > 0:
                next_image = (
                    self._damage_left_image
                    if self._facing_left
                    else self._damage_image
                )
            else:
                next_image = (
                    self._move_left_image
                    if self._facing_left
                    else self._move_image
                )
        else:
            if self._damage_display_remaining > 0:
                next_image = (
                    self._damage_left_image
                    if self._facing_left
                    else self._damage_image
                )
            else:
                next_image = (
                    self._idle_left_image
                    if self._facing_left
                    else self._idle_image
                )

        if vertical != 0:
            self.vertical_velocity = vertical * self.speed
        else:
            self.vertical_velocity = min(
                self.vertical_velocity + self.GRAVITY * dt,
                self.MAX_FALL_SPEED,
            )

        self._set_image(next_image)

        self.rect.x += round(horizontal * self.speed * dt)
        self.rect.y += round(self.vertical_velocity * dt)
        self.rect.y = max(self.rect.y, bounds.top)
