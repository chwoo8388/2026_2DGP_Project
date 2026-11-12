import pygame

from Background import CentralIslandPlatform
from Character.Ezra import Ezra


WINDOW_COLOR = (16, 20, 31)
ISLAND_WIDTH_RATIO = 0.41
ISLAND_IMAGE_WIDTH = 1475


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("Central Island")
    clock = pygame.time.Clock()

    screen_rect = screen.get_rect()
    island_scale = screen_rect.width * ISLAND_WIDTH_RATIO / ISLAND_IMAGE_WIDTH
    island = CentralIslandPlatform(scale=island_scale)
    island.rect.center = screen_rect.center
    backgrounds = pygame.sprite.Group(island)

    ezra = Ezra(center=screen_rect.center)
    ezra.rect.bottom = island.platform_y
    characters = pygame.sprite.Group(ezra)

    running = True
    while running:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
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