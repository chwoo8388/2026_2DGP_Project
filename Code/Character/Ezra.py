from math import hypot
from pathlib import Path

import pygame


EZRA_SPRITE_DIR = Path(__file__).resolve().parents[2] / "Sprite" / "Ezra_Sprite"


class Ezra(pygame.sprite.Sprite):
    """Ezra character controlled with WASD."""

    GRAVITY = 1800.0
    MAX_FALL_SPEED = 1200.0

    def __init__(
        self,
        center: tuple[int, int],
        speed: float = 280.0,
        image_height: int = 180,
    ) -> None:
        super().__init__()
        if speed <= 0:
            raise ValueError("speed must be greater than zero")
        if image_height <= 0:
            raise ValueError("image_height must be greater than zero")

        self.speed = speed
        self.vertical_velocity = 0.0
        self._idle_image = self._load_image("idle.png", image_height)
        self._move_image = self._load_image("move.png", image_height)
        self._move_left_image = pygame.transform.flip(self._move_image, True, False)
        self.image = self._idle_image
        self.rect = self.image.get_rect(center=center)

    @staticmethod
    def _load_image(filename: str, height: int) -> pygame.Surface:
        image_path = EZRA_SPRITE_DIR / filename
        if not image_path.is_file():
            raise FileNotFoundError(f"Ezra sprite image not found: {image_path}")

        image = pygame.image.load(str(image_path))
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()

        width = round(image.get_width() * height / image.get_height())
        return pygame.transform.smoothscale(image, (width, height))

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        bounds: pygame.Rect,
    ) -> None:
        horizontal = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        vertical = int(keys[pygame.K_s]) - int(keys[pygame.K_w])
        moving = horizontal != 0 or vertical != 0

        if moving:
            distance = hypot(horizontal, vertical)
            horizontal /= distance
            vertical /= distance
            next_image = (
                self._move_left_image if horizontal < 0 else self._move_image
            )
        else:
            next_image = self._idle_image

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
