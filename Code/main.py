from math import exp, hypot

import pygame

from Background import BackgroundScreen, CentralIslandPlatform
from Character.Dummy import Dummy
from Character.Ezra import Ezra


WINDOW_COLOR = (16, 20, 31)
SCREEN_SIZE = (1440, 900)
PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS = 6
TILE_SIZE_MULTIPLIER = 1.5
ISLAND_VERTICAL_POSITION_RATIO = 0.8
ISLAND_HORIZONTAL_SCALE = 1.2
ISLAND_IMAGE_WIDTH = 1475
CAMERA_REFERENCE_DISTANCE = 400
CAMERA_MIN_ZOOM = 0.5
CAMERA_MAX_ZOOM = 1.3


def main() -> None:
    pygame.init()
    monitor_size = pygame.display.get_desktop_sizes()[0]
    screen = pygame.display.set_mode(SCREEN_SIZE, pygame.FULLSCREEN)
    pygame.display.set_caption("Central Island")
    clock = pygame.time.Clock()

    screen_rect = screen.get_rect()
    print(f"모니터 해상도: {monitor_size[0]}x{monitor_size[1]}")
    print(f"게임 해상도: {screen_rect.width}x{screen_rect.height}")
    background_screen = BackgroundScreen(screen_rect.size)
    ezra = Ezra(center=screen_rect.center)
    dummy = Dummy(center=screen_rect.center, visible_height=ezra.rect.height)
    platform_width = ezra.rect.height * PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS
    island_scale = platform_width / (
        ISLAND_IMAGE_WIDTH * CentralIslandPlatform.PLATFORM_WIDTH_RATIO
    ) * TILE_SIZE_MULTIPLIER
    island = CentralIslandPlatform(
        scale=island_scale,
        horizontal_scale=ISLAND_HORIZONTAL_SCALE,
    )
    island.rect.center = (
        screen_rect.centerx,
        round(screen_rect.height * ISLAND_VERTICAL_POSITION_RATIO),
    )
    backgrounds = pygame.sprite.Group(island)

    ezra.rect.bottom = island.platform_y
    dummy.rect.midbottom = (
        ezra.rect.right + dummy.rect.width // 2 + 24,
        island.platform_y,
    )
    characters = pygame.sprite.Group(ezra, dummy)

    camera_zoom = 1.0
    camera_center = (
        (ezra.rect.centerx + dummy.rect.centerx) / 2,
        (ezra.rect.centery + dummy.rect.centery) / 2,
    )
    running = True
    while running:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        previous_bottoms = {
            character: character.rect.bottom for character in characters
        }
        characters.update(dt, pygame.key.get_pressed(), screen_rect)
        for character in characters:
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
            min(CAMERA_MAX_ZOOM, CAMERA_REFERENCE_DISTANCE / max(distance, 1)),
        )
        camera_smoothing = 1.0 - exp(-5 * dt)
        camera_zoom += (target_zoom - camera_zoom) * camera_smoothing

        target_camera_center = (
            (ezra.rect.centerx + dummy.rect.centerx) / 2,
            (ezra.rect.centery + dummy.rect.centery) / 2,
        )
        camera_center = (
            camera_center[0]
            + (target_camera_center[0] - camera_center[0]) * camera_smoothing,
            camera_center[1]
            + (target_camera_center[1] - camera_center[1]) * camera_smoothing,
        )
        camera_offset = (
            screen_rect.centerx - camera_center[0] * camera_zoom,
            screen_rect.centery - camera_center[1] * camera_zoom,
        )
        screen.fill(WINDOW_COLOR)
        screen.blit(background_screen.image, background_screen.rect)
        for group in (backgrounds, characters):
            for sprite in group:
                render_image = sprite.image
                render_rect = sprite.rect
                if sprite is ezra and ezra.is_dashing:
                    render_image = ezra.dash_effect_image
                    render_rect = render_image.get_rect(
                        center=ezra.dash_effect_center
                    )
                scaled_size = (
                    max(1, round(render_rect.width * camera_zoom)),
                    max(1, round(render_rect.height * camera_zoom)),
                )
                scaled_image = pygame.transform.smoothscale(
                    render_image, scaled_size
                )
                sprite_position = (
                    round(render_rect.x * camera_zoom + camera_offset[0]),
                    round(render_rect.y * camera_zoom + camera_offset[1]),
                )
                screen.blit(scaled_image, sprite_position)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()