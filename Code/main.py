import pygame

from Background import CentralIslandPlatform


WINDOW_SIZE = (1280, 720)
WINDOW_COLOR = (16, 20, 31)
ISLAND_WIDTH_RATIO = 0.82


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Central Island")
    clock = pygame.time.Clock()

    island_scale = WINDOW_SIZE[0] * ISLAND_WIDTH_RATIO / 1475
    island = CentralIslandPlatform(scale=island_scale)
    island.rect.center = (WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] // 2)
    islands = pygame.sprite.Group(island)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill(WINDOW_COLOR)
        islands.draw(screen)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()