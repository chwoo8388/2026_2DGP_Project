import pygame

from Background import CentralIslandPlatform
from Character.Ezra import Ezra


WINDOW_SIZE = (1280, 720)
WINDOW_COLOR = (16, 20, 31)
ISLAND_WIDTH_RATIO = 0.41


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Central Island")
    clock = pygame.time.Clock()

    island_scale = WINDOW_SIZE[0] * ISLAND_WIDTH_RATIO / 1475
    island = CentralIslandPlatform(scale=island_scale)
    island.rect.center = (WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] // 2)
    islands = pygame.sprite.Group(island)
    ezra = Ezra(center=(WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] // 2))
    characters = pygame.sprite.Group(ezra)

    running = True
    while running:
        dt = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        characters.update(dt, pygame.key.get_pressed(), screen.get_rect())
        screen.fill(WINDOW_COLOR)
        islands.draw(screen)
        characters.draw(screen)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()