from math import hypot
from pathlib import Path

import pygame

from Character.SpriteUtils import scale_to_visible_height


EZRA_SPRITE_DIR = Path(__file__).resolve().parents[2] / "Sprite" / "Ezra_Sprite"
DASH_EFFECT_SPRITE_PATH = (
    Path(__file__).resolve().parents[2] / "Sprite" / "VFX" / "dash_effect(red).png"
)


class Ezra(pygame.sprite.Sprite):
    """Ezra uses A/D to move, S to guard, and L to dash."""

    GRAVITY = 1800.0
    MAX_FALL_SPEED = 1200.0
    DASH_DURATION = 0.2
    DASH_COOLDOWN = 0.3
    DASH_SPEED_MULTIPLIER = 5.0
    DASH_FRAME_COUNT = 8
    DASH_FRAME_ROWS = 4

    def __init__(
        self,
        center: tuple[int, int],
        speed: float = 420.0,
        visible_height: int = 180,
    ) -> None:
        super().__init__()
        if speed <= 0:
            raise ValueError("speed must be greater than zero")
        if visible_height <= 0:
            raise ValueError("visible_height must be greater than zero")

        self.speed = speed
        self.vertical_velocity = 0.0
        self._idle_image = self._load_image("idle.png", visible_height)
        self._idle_left_image = pygame.transform.flip(
            self._idle_image, True, False
        )
        self._move_image = self._load_image("move.png", visible_height)
        self._guard_image = self._load_image("gud.png", visible_height)
        self._guard_left_image = pygame.transform.flip(
            self._guard_image, True, False
        )
        self._move_left_image = pygame.transform.flip(self._move_image, True, False)
        self._dash_effect_frames = self._load_dash_effect_frames(visible_height)
        self._dash_effect_frames_left = tuple(
            pygame.transform.flip(frame, True, False)
            for frame in self._dash_effect_frames
        )
        self._dash_frame_index = 0
        self._last_direction = (1.0, 0.0)
        self._facing_left = False
        self._dash_key_was_pressed = False
        self._is_dashing = False
        self._dash_elapsed = 0.0
        self._dash_cooldown_remaining = 0.0
        self._dash_start_center = (0, 0)
        self._dash_direction = (0.0, 0.0)
        self.image = self._idle_image
        self.rect = self.image.get_rect(center=center)

    @staticmethod
    def _load_image(filename: str, visible_height: int) -> pygame.Surface:
        image_path = EZRA_SPRITE_DIR / filename
        if not image_path.is_file():
            raise FileNotFoundError(f"Ezra sprite image not found: {image_path}")

        image = pygame.image.load(str(image_path))
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()

        return scale_to_visible_height(image, visible_height)

    @staticmethod
    def _load_dash_effect_frames(
        visible_height: int,
    ) -> tuple[pygame.Surface, ...]:
        if not DASH_EFFECT_SPRITE_PATH.is_file():
            raise FileNotFoundError(
                f"Dash effect sprite sheet not found: {DASH_EFFECT_SPRITE_PATH}"
            )

        sheet = pygame.image.load(str(DASH_EFFECT_SPRITE_PATH))
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        if (
            sheet.get_width() % Ezra.DASH_FRAME_COUNT != 0
            or sheet.get_height() % Ezra.DASH_FRAME_ROWS != 0
        ):
            raise ValueError("Dash effect sprite sheet must have an 8-by-4 frame grid")

        frame_width = sheet.get_width() // Ezra.DASH_FRAME_COUNT
        frame_height = sheet.get_height() // Ezra.DASH_FRAME_ROWS
        return tuple(
            scale_to_visible_height(
                sheet.subsurface(
                    (index * frame_width, 0, frame_width, frame_height)
                ).copy(),
                visible_height,
            )
            for index in range(Ezra.DASH_FRAME_COUNT)
        )

    @property
    def is_dashing(self) -> bool:
        return self._is_dashing

    @property
    def dash_effect_image(self) -> pygame.Surface:
        frames = (
            self._dash_effect_frames_left
            if self._facing_left
            else self._dash_effect_frames
        )
        return frames[self._dash_frame_index]

    @property
    def dash_effect_center(self) -> tuple[int, int]:
        return self._dash_start_center

    def _start_dash(self, direction: tuple[float, float]) -> None:
        self._dash_start_center = self.rect.center
        self._dash_direction = direction
        self._dash_elapsed = 0.0
        self._dash_frame_index = 0
        self._is_dashing = True
        self.vertical_velocity = 0.0

    def _update_dash(self, dt: float, bounds: pygame.Rect) -> None:
        self._dash_elapsed = min(
            self._dash_elapsed + dt,
            self.DASH_DURATION,
        )
        progress = self._dash_elapsed / self.DASH_DURATION
        self._dash_frame_index = min(
            int(progress * self.DASH_FRAME_COUNT),
            self.DASH_FRAME_COUNT - 1,
        )
        distance = self.speed * self.DASH_SPEED_MULTIPLIER * self.DASH_DURATION
        self.rect.center = (
            round(
                self._dash_start_center[0]
                + self._dash_direction[0] * distance * progress
            ),
            round(
                self._dash_start_center[1]
                + self._dash_direction[1] * distance * progress
            ),
        )
        self.rect.y = min(
            max(self.rect.y, bounds.top),
            bounds.bottom - self.rect.height,
        )

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        bounds: pygame.Rect,
    ) -> None:
        if self._is_dashing:
            self._update_dash(dt, bounds)
            self._dash_key_was_pressed = keys[pygame.K_l]
            if self._dash_elapsed >= self.DASH_DURATION:
                self._is_dashing = False
                self._dash_cooldown_remaining = self.DASH_COOLDOWN
            return

        self._dash_cooldown_remaining = max(
            0.0,
            self._dash_cooldown_remaining - dt,
        )
        guarding = keys[pygame.K_s]
        input_horizontal = int(keys[pygame.K_d]) - int(keys[pygame.K_a])
        if input_horizontal != 0:
            self._facing_left = input_horizontal < 0
        horizontal = 0 if guarding else input_horizontal
        vertical = 0
        moving = horizontal != 0

        if moving:
            direction_length = hypot(horizontal, vertical)
            direction = (
                horizontal / direction_length,
                vertical / direction_length,
            )
            self._last_direction = direction
        else:
            direction = self._last_direction

        dash_pressed = keys[pygame.K_l]
        if (
            dash_pressed
            and not self._dash_key_was_pressed
            and not guarding
            and self._dash_cooldown_remaining == 0.0
        ):
            self._start_dash(direction)
            self._dash_key_was_pressed = True
            return
        self._dash_key_was_pressed = dash_pressed

        if guarding:
            next_image = (
                self._guard_left_image if self._facing_left else self._guard_image
            )
        elif horizontal != 0:
            distance = hypot(horizontal, vertical)
            horizontal /= distance
            vertical /= distance
            next_image = (
                self._move_left_image if self._facing_left else self._move_image
            )
        else:
            next_image = (
                self._idle_left_image if self._facing_left else self._idle_image
            )

        if vertical != 0:
            self.vertical_velocity = vertical * self.speed
        else:
            self.vertical_velocity = min(
                self.vertical_velocity + self.GRAVITY * dt,
                self.MAX_FALL_SPEED,
            )

        if self.image is not next_image:
            bottom_center = self.rect.midbottom
            self.image = next_image
            self.rect = self.image.get_rect(midbottom=bottom_center)

        self.rect.x += round(horizontal * self.speed * dt)
        self.rect.y += round(self.vertical_velocity * dt)
        self.rect.y = min(
            max(self.rect.y, bounds.top),
            bounds.bottom - self.rect.height,
        )
