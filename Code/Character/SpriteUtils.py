import pygame


def scale_to_visible_height(image: pygame.Surface, height: int) -> pygame.Surface:
    if height <= 0:
        raise ValueError("height must be greater than zero")

    visible_bounds = image.get_bounding_rect(min_alpha=1)
    if visible_bounds.width == 0 or visible_bounds.height == 0:
        raise ValueError("image must contain visible pixels")

    visible_image = image.subsurface(visible_bounds).copy()
    width = max(
        1,
        round(visible_image.get_width() * height / visible_image.get_height()),
    )
    return pygame.transform.smoothscale(visible_image, (width, height))
