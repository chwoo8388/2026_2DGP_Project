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
    HIT_STUN_DURATION = 0.3
    MAX_HEALTH = 100
    KNOCKBACK_BASE_SPEED = 180.0
    KNOCKBACK_SPEED_PER_DAMAGE = 18.0
    KNOCKBACK_UP_BASE_SPEED = 220.0
    KNOCKBACK_UP_PER_DAMAGE = 14.0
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
        self._damage_image = self._load_image(
            EZRA_DAMAGE_SPRITE_PATH, visible_height
        )
        self._damage_left_image = self._damage_image.flipped()
        self._facing_left = False
        self._stun_remaining = 0.0
        self._knockback_velocity_x = 0.0
        self.health = self.MAX_HEALTH
        self.damage_taken = 0
        self.image = self._idle_image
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
    ) -> None:
        self.health = max(0, self.health - damage)
        self.damage_taken += damage
        self._stun_remaining = self.HIT_STUN_DURATION
        if apply_knockback:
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
        damage_image = (
            self._damage_left_image
            if self._facing_left
            else self._damage_image
        )
        self._set_image(damage_image)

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

    def update(
        self,
        dt: float,
        keys: set[int],
        bounds: Rect,
    ) -> None:
        if self._stun_remaining > 0:
            stun_time = min(dt, self._stun_remaining)
            self._stun_remaining = max(
                0.0,
                self._stun_remaining - stun_time,
            )
            self.vertical_velocity = min(
                self.vertical_velocity + self.GRAVITY * stun_time,
                self.MAX_FALL_SPEED,
            )
            self.rect.x += round(self._knockback_velocity_x * stun_time)
            self.rect.y += round(self.vertical_velocity * stun_time)
            self._knockback_velocity_x *= max(0.0, 1.0 - 4.0 * stun_time)
            dt -= stun_time
            if self._stun_remaining > 0:
                self.rect.x = min(
                    max(self.rect.x, bounds.left),
                    bounds.right - self.rect.width,
                )
                self.rect.y = min(
                    max(self.rect.y, bounds.top),
                    bounds.bottom - self.rect.height,
                )
                return

        horizontal = int(SDLK_RIGHT in keys) - int(SDLK_LEFT in keys)
        vertical = int(SDLK_DOWN in keys)
        moving = horizontal != 0 or vertical != 0
        if horizontal != 0:
            self._facing_left = horizontal < 0

        if moving:
            distance = hypot(horizontal, vertical)
            horizontal /= distance
            vertical /= distance
            next_image = (
                self._move_left_image if self._facing_left else self._move_image
            )
        else:
            next_image = (
                self._idle_left_image if self._facing_left else self._idle_image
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
        self.rect.y = min(
            max(self.rect.y, bounds.top),
            bounds.bottom - self.rect.height,
        )
