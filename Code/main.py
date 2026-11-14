import pygame

from Background import CentralIslandPlatform
from Character.Dummy import Dummy
from Character.Ezra import Ezra


WINDOW_COLOR = (16, 20, 31)
PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS = 6
TILE_SIZE_MULTIPLIER = 1.5
ISLAND_VERTICAL_POSITION_RATIO = 0.8
ISLAND_IMAGE_WIDTH = 1475


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Central Island")
    clock = pygame.time.Clock()

    screen_rect = screen.get_rect()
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

        screen.fill(WINDOW_COLOR)
        backgrounds.draw(screen)
        characters.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()