from pathlib import Path

import pygame


class BackgroundScreen(pygame.sprite.Sprite):
    """Draw a fixed full-screen background image."""

    def __init__(self, size: tuple[int, int]) -> None:
        super().__init__()
        if size[0] <= 0 or size[1] <= 0:
            raise ValueError("size dimensions must be greater than zero")

        image_path = (
            Path(__file__).resolve().parent.parent
            / "Sprite"
            / "BackGround"
            / "BackgroundScreen.png"
        )
        if not image_path.is_file():
            raise FileNotFoundError(f"Background image not found: {image_path}")

        self.image = pygame.image.load(str(image_path))
        if pygame.display.get_surface() is not None:
            self.image = self.image.convert_alpha()
        if self.image.get_size() != size:
            self.image = pygame.transform.smoothscale(self.image, size)

        self.rect = self.image.get_rect(topleft=(0, 0))


class CentralIslandPlatform(pygame.sprite.Sprite):
    """Draw the central island and provide a horizontal landing surface."""

    PLATFORM_SURFACE_DEPTH_RATIO = 0.63
    PLATFORM_WIDTH_RATIO = 0.84

    def __init__(self, x: int = 0, y: int = 0, scale: float = 1.0) -> None:
        super().__init__()
        if scale <= 0:
            raise ValueError("scale must be greater than zero")

        image_path = (
            Path(__file__).resolve().parent.parent
            / "Sprite"
            / "BackGround"
            / "central_island_tile.png"
        )
        self.image = pygame.image.load(str(image_path))
        if pygame.display.get_surface() is not None:
            self.image = self.image.convert_alpha()

        if scale != 1.0:
            size = (
                round(self.image.get_width() * scale),
                round(self.image.get_height() * scale),
            )
            self.image = pygame.transform.smoothscale(self.image, size)

        self.rect = self.image.get_rect(topleft=(x, y))

    @property
    def platform_y(self) -> int:
        surface_midpoint_ratio = self.PLATFORM_SURFACE_DEPTH_RATIO / 2
        return self.rect.top + round(self.rect.height * surface_midpoint_ratio)

    @property
    def platform_rect(self) -> pygame.Rect:
        width = round(self.rect.width * self.PLATFORM_WIDTH_RATIO)
        left = self.rect.left + (self.rect.width - width) // 2
        return pygame.Rect(left, self.platform_y, width, 1)

    def land_player(
        self,
        player_rect: pygame.Rect,
        previous_bottom: int,
        vertical_velocity: float,
    ) -> bool:
        """Snap a falling player's feet to the platform; return whether they landed."""
        platform = self.platform_rect
        crossed_platform = previous_bottom <= platform.top <= player_rect.bottom
        overlaps_platform = (
            player_rect.right > platform.left and player_rect.left < platform.right
        )
        if vertical_velocity < 0 or not crossed_platform or not overlaps_platform:
            return False

        player_rect.bottom = platform.top
        return True
