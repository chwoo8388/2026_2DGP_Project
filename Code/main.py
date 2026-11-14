from math import hypot

import pygame

from Background import CentralIslandPlatform
from Character.Dummy import Dummy
from Character.Ezra import Ezra


WINDOW_COLOR = (16, 20, 31)
PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS = 6
TILE_SIZE_MULTIPLIER = 1.5
ISLAND_VERTICAL_POSITION_RATIO = 0.8
ISLAND_IMAGE_WIDTH = 1475
CAMERA_REFERENCE_DISTANCE = 400
CAMERA_MIN_ZOOM = 0.6
CAMERA_MAX_ZOOM = 2.0


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Central Island")
    clock = pygame.time.Clock()

    screen_rect = screen.get_rect()
    scene_surface = pygame.Surface(screen_rect.size)
    ezra = Ezra(center=screen_rect.center)
    dummy = Dummy(center=screen_rect.center, size=ezra.rect.size)
    platform_width = ezra.rect.height * PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS
    island_scale = platform_width / (
        ISLAND_IMAGE_WIDTH * CentralIslandPlatform.PLATFORM_WIDTH_RATIO
    ) * TILE_SIZE_MULTIPLIER
    island = CentralIslandPlatform(scale=island_scale)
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
    running = True
    while running:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        previous_bottom = ezra.rect.bottom
        characters.update(dt, pygame.key.get_pressed(), screen_rect)
        if island.land_player(ezra.rect, previous_bottom, ezra.vertical_velocity):
            ezra.vertical_velocity = 0.0

        distance = hypot(
            ezra.rect.centerx - dummy.rect.centerx,
            ezra.rect.centery - dummy.rect.centery,
        )
        target_zoom = max(
            CAMERA_MIN_ZOOM,
            min(CAMERA_MAX_ZOOM, CAMERA_REFERENCE_DISTANCE / max(distance, 1)),
        )
        camera_zoom += (target_zoom - camera_zoom) * min(1.0, dt * 5)

        scene_surface.fill(WINDOW_COLOR)
        backgrounds.draw(scene_surface)
        characters.draw(scene_surface)

        scaled_size = (
            round(screen_rect.width * camera_zoom),
            round(screen_rect.height * camera_zoom),
        )
        zoomed_scene = pygame.transform.smoothscale(scene_surface, scaled_size)
        camera_center = (
            (ezra.rect.centerx + dummy.rect.centerx) / 2,
            (ezra.rect.centery + dummy.rect.centery) / 2,
        )
        camera_offset = (
            round(screen_rect.centerx - camera_center[0] * camera_zoom),
            round(screen_rect.centery - camera_center[1] * camera_zoom),
        )
        screen.fill(WINDOW_COLOR)
        screen.blit(zoomed_scene, camera_offset)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()