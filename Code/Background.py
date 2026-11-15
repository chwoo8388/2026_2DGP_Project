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
            / "BackGroundScreen.png"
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
    LANDING_EDGE_GRACE_RATIO = 0.15
    PLATFORM_ALPHA_THRESHOLD = 128

    def __init__(
        self,
        x: int = 0,
        y: int = 0,
        scale: float = 1.0,
        horizontal_scale: float = 1.0,
    ) -> None:
        super().__init__()
        if scale <= 0:
            raise ValueError("scale must be greater than zero")
        if horizontal_scale <= 0:
            raise ValueError("horizontal_scale must be greater than zero")

        image_path = (
            Path(__file__).resolve().parent.parent
            / "Sprite"
            / "BackGround"
            / "central_island_tile.png"
        )
        self.image = pygame.image.load(str(image_path))
        if pygame.display.get_surface() is not None:
            self.image = self.image.convert_alpha()

        if scale != 1.0 or horizontal_scale != 1.0:
            size = (
                round(self.image.get_width() * scale * horizontal_scale),
                round(self.image.get_height() * scale),
            )
            self.image = pygame.transform.smoothscale(self.image, size)

        landing_row = round(
            self.image.get_height() * self.PLATFORM_SURFACE_DEPTH_RATIO / 2
        )
        visible_pixels = [
            x
            for x in range(self.image.get_width())
            if self.image.get_at((x, landing_row)).a >= self.PLATFORM_ALPHA_THRESHOLD
        ]
        if not visible_pixels:
            raise ValueError("No visible platform pixels at the landing height")
        self._platform_x_bounds = (visible_pixels[0], visible_pixels[-1] + 1)
        self.rect = self.image.get_rect(topleft=(x, y))

    @property
    def platform_y(self) -> int:
        surface_midpoint_ratio = self.PLATFORM_SURFACE_DEPTH_RATIO / 2
        return self.rect.top + round(self.rect.height * surface_midpoint_ratio)

    @property
    def platform_rect(self) -> pygame.Rect:
        left, right = self._platform_x_bounds
        return pygame.Rect(
            self.rect.left + left,
            self.platform_y,
            right - left,
            1,
        )

    def land_player(
        self,
        player_rect: pygame.Rect,
        previous_bottom: int,
        vertical_velocity: float,
    ) -> bool:
        """Snap a falling player's feet to the platform; return whether they landed."""
        platform = self.platform_rect
        crossed_platform = previous_bottom <= platform.top <= player_rect.bottom
        edge_grace = round(player_rect.width * self.LANDING_EDGE_GRACE_RATIO)
        overlaps_platform = (
            player_rect.right > platform.left - edge_grace
            and player_rect.left < platform.right + edge_grace
        )
        if vertical_velocity < 0 or not crossed_platform or not overlaps_platform:
            return False

        player_rect.bottom = platform.top
        return True
