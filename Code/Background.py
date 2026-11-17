from pathlib import Path

from pico2d import load_image

from Character.SpriteUtils import Rect, SpriteImage, alpha_row_bounds


class BackgroundScreen:
    """Draw a fixed full-screen background image."""

    def __init__(self, size: tuple[int, int]) -> None:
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

        image = load_image(str(image_path))
        self.image = SpriteImage(image, size[0], size[1])
        self.rect = Rect(0, 0, *size)


class CentralIslandPlatform:
    """Draw the central island and provide a horizontal landing surface."""

    PLATFORM_SURFACE_DEPTH_RATIO = 0.63
    PLATFORM_WIDTH_RATIO = 0.84
    LANDING_EDGE_GRACE_RATIO = 0.15

    def __init__(
        self,
        x: int = 0,
        y: int = 0,
        scale: float = 1.0,
        horizontal_scale: float = 1.0,
    ) -> None:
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
        if not image_path.is_file():
            raise FileNotFoundError(f"Island image not found: {image_path}")

        image = load_image(str(image_path))
        width = max(1, round(image.w * scale * horizontal_scale))
        height = max(1, round(image.h * scale))
        self.image = SpriteImage(image, width, height)
        self.rect = Rect(x, y, width, height)
        landing_row = round(
            image.h * self.PLATFORM_SURFACE_DEPTH_RATIO / 2
        )
        source_left, source_right = alpha_row_bounds(
            image_path,
            image.w,
            landing_row,
            128,
        )
        horizontal_scale_factor = width / image.w
        self._platform_x_bounds = (
            round(source_left * horizontal_scale_factor),
            round(source_right * horizontal_scale_factor),
        )

    @property
    def platform_y(self) -> int:
        surface_midpoint_ratio = self.PLATFORM_SURFACE_DEPTH_RATIO / 2
        return self.rect.top + round(self.rect.height * surface_midpoint_ratio)

    @property
    def platform_rect(self) -> Rect:
        left, right = self._platform_x_bounds
        return Rect(
            self.rect.left + left,
            self.platform_y,
            right - left,
            1,
        )

    def land_player(
        self,
        player_rect: Rect,
        previous_bottom: float,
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
