from math import exp, hypot
from time import perf_counter

from pico2d import (
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_QUIT,
    SDLK_ESCAPE,
    clear_canvas,
    close_canvas,
    get_events,
    hide_lattice,
    open_canvas,
    update_canvas,
)

from Background import BackgroundScreen, CentralIslandPlatform
from Character.Dummy import Dummy
from Character.Ezra import Ezra
from Character.SpriteUtils import Rect, SpriteImage


SCREEN_SIZE = (1440, 900)
PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS = 6
TILE_SIZE_MULTIPLIER = 1.5
ISLAND_VERTICAL_POSITION_RATIO = 0.8
ISLAND_HORIZONTAL_SCALE = 1.2
ISLAND_IMAGE_WIDTH = 1475
CAMERA_REFERENCE_DISTANCE = 400
CAMERA_MIN_ZOOM = 0.5
CAMERA_MAX_ZOOM = 1.3


def _draw_camera_sprite(
    image: SpriteImage,
    rect: Rect,
    zoom: float,
    camera_offset: tuple[float, float],
    screen_height: int,
) -> None:
    center_x = rect.centerx * zoom + camera_offset[0]
    center_y = screen_height - (rect.centery * zoom + camera_offset[1])
    image.draw(
        center_x,
        center_y,
        max(1, round(rect.width * zoom)),
        max(1, round(rect.height * zoom)),
    )


def main() -> None:
    open_canvas(*SCREEN_SIZE, sync=True, full=False)
    hide_lattice()
    try:
        screen_rect = Rect(0, 0, *SCREEN_SIZE)
        background_screen = BackgroundScreen(screen_rect.size)
        ezra = Ezra(center=screen_rect.center)
        dummy = Dummy(center=screen_rect.center, visible_height=ezra.rect.height)
        platform_width = ezra.rect.height * PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS
        island_scale = (
            platform_width
            / (ISLAND_IMAGE_WIDTH * CentralIslandPlatform.PLATFORM_WIDTH_RATIO)
            * TILE_SIZE_MULTIPLIER
        )
        island = CentralIslandPlatform(
            scale=island_scale,
            horizontal_scale=ISLAND_HORIZONTAL_SCALE,
        )
        island.rect.center = (
            screen_rect.centerx,
            round(screen_rect.height * ISLAND_VERTICAL_POSITION_RATIO),
        )

        ezra.rect.bottom = island.platform_y
        dummy.rect.midbottom = (
            round(ezra.rect.right + dummy.rect.width / 2 + 24),
            island.platform_y,
        )
        characters = (ezra, dummy)

        camera_zoom = 1.0
        camera_center = (
            (ezra.rect.centerx + dummy.rect.centerx) / 2,
            (ezra.rect.centery + dummy.rect.centery) / 2,
        )
        pressed_keys: set[int] = set()
        running = True
        previous_time = perf_counter()
        while running:
            current_time = perf_counter()
            dt = current_time - previous_time
            previous_time = current_time
            for event in get_events():
                if event.type == SDL_QUIT:
                    running = False
                elif event.type == SDL_KEYDOWN:
                    if event.key == SDLK_ESCAPE:
                        running = False
                    elif event.key is not None:
                        pressed_keys.add(event.key)
                elif event.type == SDL_KEYUP and event.key is not None:
                    pressed_keys.discard(event.key)

            if not running:
                break

            previous_bottoms = {
                character: character.rect.bottom for character in characters
            }
            for character in characters:
                character.update(dt, pressed_keys, screen_rect)
                if island.land_player(
                    character.rect,
                    previous_bottoms[character],
                    character.vertical_velocity,
                ):
                    character.vertical_velocity = 0.0

            distance = hypot(
                ezra.rect.centerx - dummy.rect.centerx,
                ezra.rect.centery - dummy.rect.centery,
            )
            target_zoom = max(
                CAMERA_MIN_ZOOM,
                min(
                    CAMERA_MAX_ZOOM,
                    CAMERA_REFERENCE_DISTANCE / max(distance, 1),
                ),
            )
            camera_smoothing = 1.0 - exp(-5 * dt)
            camera_zoom += (target_zoom - camera_zoom) * camera_smoothing

            target_camera_center = (
                (ezra.rect.centerx + dummy.rect.centerx) / 2,
                (ezra.rect.centery + dummy.rect.centery) / 2,
            )
            camera_center = (
                camera_center[0]
                + (target_camera_center[0] - camera_center[0])
                * camera_smoothing,
                camera_center[1]
                + (target_camera_center[1] - camera_center[1])
                * camera_smoothing,
            )
            camera_offset = (
                screen_rect.centerx - camera_center[0] * camera_zoom,
                screen_rect.centery - camera_center[1] * camera_zoom,
            )

            clear_canvas()
            background_screen.image.draw(
                screen_rect.centerx,
                screen_rect.height / 2,
                screen_rect.width,
                screen_rect.height,
            )
            _draw_camera_sprite(
                island.image,
                island.rect,
                camera_zoom,
                camera_offset,
                screen_rect.height,
            )
            for character in characters:
                render_image = character.image
                render_rect = character.rect
                if character is ezra and ezra.is_dashing:
                    render_image = ezra.dash_effect_image
                    render_rect = Rect(
                        round(
                            ezra.dash_effect_center[0] - render_image.width / 2
                        ),
                        round(
                            ezra.dash_effect_center[1] - render_image.height / 2
                        ),
                        render_image.width,
                        render_image.height,
                    )
                _draw_camera_sprite(
                    render_image,
                    render_rect,
                    camera_zoom,
                    camera_offset,
                    screen_rect.height,
                )
                if character is ezra:
                    for effect_image, effect_rect in ezra.skill_effects:
                        _draw_camera_sprite(
                            effect_image,
                            effect_rect,
                            camera_zoom,
                            camera_offset,
                            screen_rect.height,
                        )
            update_canvas()
    finally:
        close_canvas()


if __name__ == "__main__":
    main()
