from pathlib import Path

from PIL import Image as PillowImage
from pico2d import Image, load_image


class Rect:
    def __init__(self, x: float, y: float, width: int, height: int) -> None:
        self.x = x
        self.y = y
        self.width = width
        self.height = height

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height

    @property
    def left(self) -> float:
        return self.x

    @left.setter
    def left(self, value: float) -> None:
        self.x = value

    @property
    def right(self) -> float:
        return self.x + self.width

    @right.setter
    def right(self, value: float) -> None:
        self.x = value - self.width

    @property
    def top(self) -> float:
        return self.y

    @top.setter
    def top(self, value: float) -> None:
        self.y = value

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @bottom.setter
    def bottom(self, value: float) -> None:
        self.y = value - self.height

    @property
    def centerx(self) -> float:
        return self.x + self.width / 2

    @centerx.setter
    def centerx(self, value: float) -> None:
        self.x = round(value - self.width / 2)

    @property
    def centery(self) -> float:
        return self.y + self.height / 2

    @centery.setter
    def centery(self, value: float) -> None:
        self.y = round(value - self.height / 2)

    @property
    def center(self) -> tuple[float, float]:
        return self.centerx, self.centery

    @center.setter
    def center(self, value: tuple[float, float]) -> None:
        self.centerx, self.centery = value

    @property
    def midbottom(self) -> tuple[float, float]:
        return self.centerx, self.bottom

    @midbottom.setter
    def midbottom(self, value: tuple[float, float]) -> None:
        self.centerx, self.bottom = value

    def intersects(self, other: "Rect") -> bool:
        return (
            self.left < other.right
            and self.right > other.left
            and self.top < other.bottom
            and self.bottom > other.top
        )


class SpriteImage:
    def __init__(
        self,
        image: Image,
        width: int,
        height: int,
        source_rect: tuple[int, int, int, int] | None = None,
        flip_horizontal: bool = False,
    ) -> None:
        self._image = image
        self.width = width
        self.height = height
        self._source_rect = source_rect
        self._flip_horizontal = flip_horizontal

    @property
    def source_rect(self) -> tuple[int, int, int, int] | None:
        return self._source_rect

    def flipped(self) -> "SpriteImage":
        return SpriteImage(
            self._image,
            self.width,
            self.height,
            self._source_rect,
            not self._flip_horizontal,
        )

    def draw(
        self,
        center_x: float,
        center_y: float,
        width: float | None = None,
        height: float | None = None,
    ) -> None:
        draw_width = self.width if width is None else width
        draw_height = self.height if height is None else height
        flip = "h" if self._flip_horizontal else ""

        if self._source_rect is None:
            if self._flip_horizontal:
                self._image.composite_draw(
                    0, flip, center_x, center_y, draw_width, draw_height
                )
            else:
                self._image.draw(center_x, center_y, draw_width, draw_height)
            return

        left, bottom, source_width, source_height = self._source_rect
        self._image.clip_composite_draw(
            left,
            bottom,
            source_width,
            source_height,
            0,
            flip,
            center_x,
            center_y,
            draw_width,
            draw_height,
        )


def _visible_source_rect(
    image_path: Path,
    image_height: int,
    region: tuple[int, int, int, int] | None = None,
) -> tuple[int, int, int, int]:
    with PillowImage.open(image_path) as source:
        alpha = source.convert("RGBA").getchannel("A")
        if region is None:
            left, top, right, bottom = alpha.getbbox() or (0, 0, 0, 0)
            source_left = left
            source_bottom = image_height - bottom
        else:
            region_left, region_bottom, region_width, region_height = region
            region_top = image_height - region_bottom - region_height
            alpha_region = alpha.crop(
                (
                    region_left,
                    region_top,
                    region_left + region_width,
                    region_top + region_height,
                )
            )
            left, top, right, bottom = (
                alpha_region.getbbox() or (0, 0, 0, 0)
            )
            source_left = region_left + left
            source_bottom = region_bottom + region_height - bottom

    width = right - left
    height = bottom - top
    if width <= 0 or height <= 0:
        raise ValueError("image region must contain visible pixels")
    return source_left, source_bottom, width, height


def load_sprite_image(image_path: Path) -> SpriteImage:
    if not image_path.is_file():
        raise FileNotFoundError(f"Sprite image not found: {image_path}")
    image = load_image(str(image_path))
    source_rect = _visible_source_rect(image_path, image.h)
    return SpriteImage(image, source_rect[2], source_rect[3], source_rect)


def scale_to_visible_height(image: SpriteImage, height: int) -> SpriteImage:
    if height <= 0:
        raise ValueError("height must be greater than zero")
    source_rect = image.source_rect
    if source_rect is None:
        source_rect = (0, 0, image._image.w, image._image.h)
    width = max(1, round(source_rect[2] * height / source_rect[3]))
    return SpriteImage(image._image, width, height, source_rect)


def scale_region_to_visible_height(
    image: Image,
    image_path: Path,
    source_rect: tuple[int, int, int, int],
    height: int,
) -> SpriteImage:
    if height <= 0:
        raise ValueError("height must be greater than zero")
    visible_rect = _visible_source_rect(image_path, image.h, source_rect)
    width = max(1, round(visible_rect[2] * height / visible_rect[3]))
    return SpriteImage(image, width, height, visible_rect)


def alpha_row_bounds(
    image_path: Path,
    image_width: int,
    row: int,
    alpha_threshold: int,
) -> tuple[int, int]:
    with PillowImage.open(image_path) as source:
        alpha = source.convert("RGBA").getchannel("A")
        pixels = alpha.crop((0, row, image_width, row + 1)).getdata()
        visible_x = [
            x for x, opacity in enumerate(pixels) if opacity >= alpha_threshold
        ]
    if not visible_x:
        raise ValueError("No visible platform pixels at the landing height")
    return visible_x[0], visible_x[-1] + 1
