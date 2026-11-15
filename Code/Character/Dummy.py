from math import hypot
from pathlib import Path

import pygame

from Character.SpriteUtils import scale_to_visible_height


DUMMY_SPRITE_DIR = Path(__file__).resolve().parents[2] / "Sprite" / "Dummy"
DUMMY_IDLE_SPRITE_PATH = DUMMY_SPRITE_DIR / "idle.png"
DUMMY_MOVE_SPRITE_PATH = DUMMY_SPRITE_DIR / "mov.png"


class Dummy(pygame.sprite.Sprite):
    """A character controlled with the arrow keys."""

    GRAVITY = 1800.0
    MAX_FALL_SPEED = 1200.0

    def __init__(
        self,
        center: tuple[int, int],
        visible_height: int,
        speed: float = 420.0,
    ) -> None:
        super().__init__()
        if visible_height <= 0:
            raise ValueError("visible_height must be greater than zero")
        if speed <= 0:
            raise ValueError("speed must be greater than zero")

        self.speed = speed
        self.vertical_velocity = 0.0
        self._idle_image = self._load_image(
            DUMMY_IDLE_SPRITE_PATH, visible_height
        )
        self._idle_left_image = pygame.transform.flip(
            self._idle_image, True, False
        )
        self._move_image = self._load_image(
            DUMMY_MOVE_SPRITE_PATH, visible_height
        )
        self._move_left_image = pygame.transform.flip(
            self._move_image, True, False
        )
        self._facing_left = False
        self.image = self._idle_image
        self.rect = self.image.get_rect(center=center)

    @staticmethod
    def _load_image(image_path: Path, visible_height: int) -> pygame.Surface:
        if not image_path.is_file():
            raise FileNotFoundError(f"Dummy sprite image not found: {image_path}")

        image = pygame.image.load(str(image_path))
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()

        return scale_to_visible_height(image, visible_height)

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        bounds: pygame.Rect,
    ) -> None:
        horizontal = int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])
        vertical = int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])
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

        if self.image is not next_image:
            bottom_center = self.rect.midbottom
            self.image = next_image
            self.rect = self.image.get_rect(midbottom=bottom_center)

        self.rect.x += round(horizontal * self.speed * dt)
        self.rect.y += round(self.vertical_velocity * dt)
        self.rect.y = min(
            max(self.rect.y, bounds.top),
            bounds.bottom - self.rect.height,
        )
