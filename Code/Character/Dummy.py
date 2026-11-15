from pathlib import Path

import pygame

from Character.SpriteUtils import scale_to_visible_height


DUMMY_SPRITE_PATH = (
    Path(__file__).resolve().parents[2] / "Sprite" / "Dummy" / "idle.png"
)


class Dummy(pygame.sprite.Sprite):
    """A stationary character displayed with the Dummy idle sprite."""

    def __init__(self, center: tuple[int, int], visible_height: int) -> None:
        super().__init__()
        if visible_height <= 0:
            raise ValueError("visible_height must be greater than zero")
        if not DUMMY_SPRITE_PATH.is_file():
            raise FileNotFoundError(
                f"Dummy sprite image not found: {DUMMY_SPRITE_PATH}"
            )

        image = pygame.image.load(str(DUMMY_SPRITE_PATH))
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()

        self.image = scale_to_visible_height(image, visible_height)
        self.rect = self.image.get_rect(center=center)

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        bounds: pygame.Rect,
    ) -> None:
        pass
