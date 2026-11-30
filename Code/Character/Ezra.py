from math import hypot
from pathlib import Path

from pico2d import SDLK_a, SDLK_d, SDLK_j, SDLK_l, SDLK_s, load_image

from Character.SpriteUtils import (
    Rect,
    SpriteImage,
    load_sprite_image,
    scale_region_to_visible_height,
    scale_to_visible_height,
)


EZRA_SPRITE_DIR = Path(__file__).resolve().parents[2] / "Sprite" / "Ezra_Sprite"
EZRA_UI_PORTRAIT_PATH = (
    Path(__file__).resolve().parents[2]
    / "Sprite"
    / "UI"
    / "Ezra_CharacterPortrait.png"
)
DASH_EFFECT_SPRITE_PATH = (
    Path(__file__).resolve().parents[2] / "Sprite" / "VFX" / "dash_effect(red).png"
)


class Ezra:
    """Ezra uses A/D to move, S to guard, and L to dash."""

    UI_PORTRAIT_PATH = EZRA_UI_PORTRAIT_PATH
    GRAVITY = 1800.0
    MAX_FALL_SPEED = 1200.0
    DASH_DURATION = 0.2
    DASH_COOLDOWN = 0.3
    DASH_SPEED_MULTIPLIER = 5.0
    DASH_FRAME_COUNT = 8
    DASH_FRAME_ROWS = 4
    SKILL_COMBO_WINDOW = 1
    SKILL_FINISHER_WINDOW = 0.5
    SKILL_COOLDOWN = 0.4
    SKILL_FRAME_DURATIONS = (0.18, 0.28)
    SKILL_DAMAGE = (6, 6, 10)
    HITBOX_WIDTH_RATIO = 0.7
    HITBOX_HEIGHT_RATIO = 0.9
    ATTACK_WIDTH_RATIO = 1.5
    ATTACK_HEIGHT_RATIO = 0.85
    ATTACK_OVERLAP_RATIO = 1 / 2
    HAMMER_IMPACT_ANCHOR = (0.995, 0.985)
    HAMMER_IMPACT_LEFT_OFFSET_RATIO = 0.05
    SWING_EFFECT_FORWARD_OFFSET_RATIO = 0.09
    HAMMER_WIDTH_RATIO = 60 / 479
    KNOCKBACK_BASE_SPEED = 180.0
    KNOCKBACK_SPEED_PER_DAMAGE = 9.0
    KNOCKBACK_UP_BASE_SPEED = 140.0
    KNOCKBACK_UP_PER_DAMAGE = 4.0
    HIT_STUN_DURATION = 0.55
    DAMAGE_DISPLAY_DURATION = 0.55
    HIT_FLASH_INTERVAL = 0.08

    def __init__(
        self,
        center: tuple[int, int],
        speed: float = 420.0,
        visible_height: int = 180,
    ) -> None:
        if speed <= 0:
            raise ValueError("speed must be greater than zero")
        if visible_height <= 0:
            raise ValueError("visible_height must be greater than zero")

        self.speed = speed
        self.vertical_velocity = 0.0
        self._idle_image = self._load_image("skill2_1.png", visible_height)
        self._idle_left_image = self._idle_image.flipped()
        self._move_image = self._load_image("move.png", visible_height)
        self._damage_image = self._load_image("dmg.png", visible_height)
        self._damage_left_image = self._damage_image.flipped()
        self._guard_image = self._load_image("gud.png", visible_height)
        self._guard_left_image = self._guard_image.flipped()
        self._move_left_image = self._move_image.flipped()
        self._dash_effect_frames = self._load_dash_effect_frames(visible_height)
        self._dash_effect_frames_left = tuple(
            frame.flipped() for frame in self._dash_effect_frames
        )
        self._skill_frame_images = tuple(
            self._load_image(filename, visible_height)
            for filename in (
                "skill2_2_#87828.png",
                "skill2_3_#87745.png",
            )
        )
        self._skill_frame_images_left = tuple(
            image.flipped() for image in self._skill_frame_images
        )
        self._skill_combo_frame_images = tuple(
            self._load_image(filename, visible_height)
            for filename in (
                "skill2_4_#84965.png",
                "skill2_5_#86187.png",
            )
        )
        self._skill_combo_frame_images_left = tuple(
            image.flipped() for image in self._skill_combo_frame_images
        )
        self._skill_finisher_frame_images = tuple(
            self._load_image(filename, visible_height)
            for filename in (
                "skill2_6_#86904.png",
                "skill2_7_#85789.png",
            )
        )
        self._skill_finisher_frame_images_left = tuple(
            image.flipped() for image in self._skill_finisher_frame_images
        )
        self._skill_swing_effect = scale_to_visible_height(
            load_sprite_image(EZRA_SPRITE_DIR / "skill2_3_e2_#85825.png"),
            round(visible_height * 1.5),
        )
        self._skill_swing_effect_left = self._skill_swing_effect.flipped()
        self._skill_combo_effect = scale_to_visible_height(
            load_sprite_image(EZRA_SPRITE_DIR / "skill2_5_e2_#84196.png"),
            round(visible_height * 0.45),
        )
        self._skill_combo_effect_left = self._skill_combo_effect.flipped()
        self._skill_finisher_effect = scale_to_visible_height(
            load_sprite_image(EZRA_SPRITE_DIR / "skill2_7_e_#87621.png"),
            round(visible_height * 0.45),
        )
        self._skill_finisher_effect_left = self._skill_finisher_effect.flipped()
        self._skill_impact_effect = scale_to_visible_height(
            load_sprite_image(EZRA_SPRITE_DIR / "skill2_3_e_#87872.png"),
            round(visible_height * 0.45),
        )
        self._skill_impact_effect_left = self._skill_impact_effect.flipped()
        self._dash_frame_index = 0
        self._last_direction = (1.0, 0.0)
        self._facing_left = False
        self._dash_key_was_pressed = False
        self._is_dashing = False
        self._dash_elapsed = 0.0
        self._dash_cooldown_remaining = 0.0
        self._dash_start_center = (0, 0)
        self._dash_direction = (0.0, 0.0)
        self._skill_key_was_pressed = False
        self._skill_cooldown_remaining = 0.0
        self._is_skilling = False
        self._skill_stage = 0
        self._skill_combo_available = False
        self._skill_combo_requested = False
        self._skill_chain_elapsed = 0.0
        self._skill_finisher_available = False
        self._skill_finisher_requested = False
        self._skill_finisher_elapsed = 0.0
        self._skill_elapsed = 0.0
        self._skill_frame_index = 0
        self.health = 100
        self.damage_taken = 0
        self._is_guarding = False
        self._stun_remaining = 0.0
        self._damage_display_remaining = 0.0
        self._hit_flash_elapsed = 0.0
        self._knockback_velocity_x = 0.0
        self._is_knocked_back = False
        self.image = self._idle_image
        self.rect = Rect(
            round(center[0] - self.image.width / 2),
            round(center[1] - self.image.height / 2),
            self.image.width,
            self.image.height,
        )

    @staticmethod
    def _load_image(filename: str, visible_height: int) -> SpriteImage:
        image_path = EZRA_SPRITE_DIR / filename
        image = load_sprite_image(image_path)
        return scale_to_visible_height(image, visible_height)

    @staticmethod
    def _load_dash_effect_frames(
        visible_height: int,
    ) -> tuple[SpriteImage, ...]:
        if not DASH_EFFECT_SPRITE_PATH.is_file():
            raise FileNotFoundError(
                f"Dash effect sprite sheet not found: {DASH_EFFECT_SPRITE_PATH}"
            )
        sheet = load_image(str(DASH_EFFECT_SPRITE_PATH))
        if (
            sheet.w % Ezra.DASH_FRAME_COUNT != 0
            or sheet.h % Ezra.DASH_FRAME_ROWS != 0
        ):
            raise ValueError("Dash effect sprite sheet must have an 8-by-4 frame grid")

        frame_width = sheet.w // Ezra.DASH_FRAME_COUNT
        frame_height = sheet.h // Ezra.DASH_FRAME_ROWS
        top_row_bottom = sheet.h - frame_height
        return tuple(
            scale_region_to_visible_height(
                sheet,
                DASH_EFFECT_SPRITE_PATH,
                (index * frame_width, top_row_bottom, frame_width, frame_height),
                visible_height,
            )
            for index in range(Ezra.DASH_FRAME_COUNT)
        )

    @property
    def is_dashing(self) -> bool:
        return self._is_dashing

    @property
    def is_attacking(self) -> bool:
        return self._is_skilling

    def take_hit(
        self,
        damage: int,
        knockback_direction: float = 1.0,
        apply_knockback: bool = True,
        guarded: bool = False,
    ) -> None:
        if self.is_invulnerable:
            return
        guarded = guarded or self.is_guarding
        if guarded:
            damage = 1
        self.health = max(0, self.health - damage)
        self.damage_taken += damage
        if guarded:
            self._stun_remaining = 0.0
            self._damage_display_remaining = 0.0
            self._is_knocked_back = False
            self._hit_flash_elapsed = 0.0
            self._knockback_velocity_x = 0.0
            guard_image = (
                self._guard_left_image
                if self._facing_left
                else self._guard_image
            )
            self._set_image_preserving_feet(guard_image)
            return

        self._is_dashing = False
        self._is_skilling = False
        self._skill_stage = 0
        self._damage_display_remaining = self.DAMAGE_DISPLAY_DURATION
        damage_image = (
            self._damage_left_image
            if self._facing_left
            else self._damage_image
        )
        self._set_image_preserving_feet(damage_image)
        if apply_knockback:
            self._stun_remaining = self.HIT_STUN_DURATION
            self._is_knocked_back = True
            self._hit_flash_elapsed = 0.0
            direction = 1.0 if knockback_direction >= 0 else -1.0
            self._knockback_velocity_x = direction * (
                self.KNOCKBACK_BASE_SPEED
                + self.damage_taken * self.KNOCKBACK_SPEED_PER_DAMAGE
            )
            self.vertical_velocity = -(
                self.KNOCKBACK_UP_BASE_SPEED
                + self.damage_taken * self.KNOCKBACK_UP_PER_DAMAGE
            )
        else:
            self._stun_remaining = 0.0
            self._is_knocked_back = False
            self._hit_flash_elapsed = 0.0
            self._knockback_velocity_x = 0.0

    @property
    def is_knocked_back(self) -> bool:
        return self._is_knocked_back

    @property
    def is_guarding(self) -> bool:
        return self._is_guarding

    def on_landed(self) -> None:
        self._is_knocked_back = False

    def respawn(self, center_x: float, bottom_y: float) -> None:
        self.vertical_velocity = 0.0
        self._is_guarding = False
        self._stun_remaining = 0.0
        self._damage_display_remaining = 0.0
        self._hit_flash_elapsed = 0.0
        self._knockback_velocity_x = 0.0
        self._is_knocked_back = False
        self._is_dashing = False
        self._dash_elapsed = 0.0
        self._dash_frame_index = 0
        self._dash_key_was_pressed = True
        self._is_skilling = False
        self._skill_stage = 0
        self._skill_combo_available = False
        self._skill_combo_requested = False
        self._skill_chain_elapsed = 0.0
        self._skill_finisher_available = False
        self._skill_finisher_requested = False
        self._skill_finisher_elapsed = 0.0
        self._skill_elapsed = 0.0
        self._skill_frame_index = 0
        self._skill_key_was_pressed = True
        idle_image = (
            self._idle_left_image if self._facing_left else self._idle_image
        )
        self._set_image_preserving_feet(idle_image)
        self.rect.centerx = center_x
        self.rect.bottom = bottom_y

    @property
    def is_invulnerable(self) -> bool:
        return self._stun_remaining > 0.0

    @property
    def hit_flash_visible(self) -> bool:
        if not self.is_invulnerable:
            return True
        return int(self._hit_flash_elapsed / self.HIT_FLASH_INTERVAL) % 2 == 0

    @property
    def hitbox(self) -> Rect:
        width = max(1, round(self.rect.width * self.HITBOX_WIDTH_RATIO))
        height = max(1, round(self.rect.height * self.HITBOX_HEIGHT_RATIO))
        return Rect(
            round(self.rect.centerx - width / 2),
            round(self.rect.bottom - height),
            width,
            height,
        )

    @property
    def attack_hitbox(self) -> Rect | None:
        if not self._is_skilling or self._skill_frame_index != 1:
            return None

        body = self.hitbox
        width = max(1, round(body.width * self.ATTACK_WIDTH_RATIO))
        height = max(1, round(body.height * self.ATTACK_HEIGHT_RATIO))
        overlap = round(width * self.ATTACK_OVERLAP_RATIO)
        left = (
            body.left - width + overlap
            if self._facing_left
            else body.right - overlap
        )
        return Rect(
            round(left),
            round(body.centery - height / 2),
            width,
            height,
        )

    @property
    def attack_damage(self) -> int:
        return self.SKILL_DAMAGE[self._skill_stage]

    @property
    def attack_has_knockback(self) -> bool:
        return self._skill_stage == 2

    @property
    def dash_effect_image(self) -> SpriteImage:
        frames = (
            self._dash_effect_frames_left
            if self._facing_left
            else self._dash_effect_frames
        )
        return frames[self._dash_frame_index]

    @property
    def dash_effect_center(self) -> tuple[int, int]:
        return self._dash_start_center

    @property
    def skill_effects(self) -> tuple[tuple[SpriteImage, Rect], ...]:
        if not self._is_skilling or self._skill_frame_index != 1:
            return ()

        direction = -1 if self._facing_left else 1
        if self._skill_stage == 1:
            effect_image = (
                self._skill_combo_effect_left
                if self._facing_left
                else self._skill_combo_effect
            )
            effect_center = (
                self.rect.centerx + direction * self.rect.width * 0.2,
                self.rect.centery + self.rect.height * 0.2 - 50,
                #평타 2의 이펙트 스프라이트 위치 조절
            )
            return (
                (
                    effect_image,
                    Rect(
                        effect_center[0] - effect_image.width / 2,
                        effect_center[1] - effect_image.height / 2,
                        effect_image.width,
                        effect_image.height,
                    ),
                ),
            )

        if self._skill_stage == 2:
            effect_image = (
                self._skill_finisher_effect_left
                if self._facing_left
                else self._skill_finisher_effect
            )
            effect_center = (
                self.rect.centerx + direction * self.rect.width * 0.2,
                self.rect.centery + self.rect.height * 0.2 - 50,
            )
            return (
                (
                    effect_image,
                    Rect(
                        effect_center[0] - effect_image.width / 2,
                        effect_center[1] - effect_image.height / 2,
                        effect_image.width,
                        effect_image.height,
                    ),
                ),
            )

        swing_image = (
            self._skill_swing_effect_left
            if self._facing_left
            else self._skill_swing_effect
        )
        impact_image = (
            self._skill_impact_effect_left
            if self._facing_left
            else self._skill_impact_effect
        )
        anchor_x_ratio, anchor_y_ratio = self.HAMMER_IMPACT_ANCHOR
        if self._facing_left:
            anchor_x_ratio = 1 - anchor_x_ratio
        impact_anchor = (
            self.rect.left
            + self.rect.width * anchor_x_ratio
            - direction
            * self.rect.width
            * self.HAMMER_IMPACT_LEFT_OFFSET_RATIO,
            self.rect.top + self.rect.height * anchor_y_ratio,
        )
        swing_center = (
            impact_anchor[0]
            - direction * swing_image.width / 2
            + direction
            * self.rect.width
            * (
                self.SWING_EFFECT_FORWARD_OFFSET_RATIO
                + self.HAMMER_WIDTH_RATIO
            ),
            impact_anchor[1] - swing_image.height / 2,
        )
        return (
            (
                swing_image,
                Rect(
                    swing_center[0] - swing_image.width / 2,
                    swing_center[1] - swing_image.height / 2,
                    swing_image.width,
                    swing_image.height,
                ),
            ),
            (
                impact_image,
                Rect(
                    impact_anchor[0] - impact_image.width / 2,
                    impact_anchor[1] - impact_image.height,
                    impact_image.width,
                    impact_image.height,
                ),
            ),
        )

    def _set_image_preserving_feet(self, image: SpriteImage) -> None:
        if self.image is image:
            return
        bottom_center = self.rect.midbottom
        self.image = image
        self.rect = Rect(0, 0, image.width, image.height)
        self.rect.midbottom = bottom_center

    def _start_skill(self) -> None:
        self._is_skilling = True
        self._skill_stage = 0
        self._skill_combo_available = True
        self._skill_combo_requested = False
        self._skill_chain_elapsed = 0.0
        self._skill_finisher_available = False
        self._skill_finisher_requested = False
        self._skill_finisher_elapsed = 0.0
        self._skill_elapsed = 0.0
        self._skill_frame_index = 0
        self.vertical_velocity = 0.0
        initial_frames = (
            self._skill_frame_images_left
            if self._facing_left
            else self._skill_frame_images
        )
        self._set_image_preserving_feet(initial_frames[0])

    def _start_skill_combo(self) -> None:
        self._is_skilling = True
        self._skill_stage = 1
        self._skill_combo_available = False
        self._skill_combo_requested = False
        self._skill_elapsed = 0.0
        self._skill_frame_index = 0
        self.vertical_velocity = 0.0
        combo_frames = (
            self._skill_combo_frame_images_left
            if self._facing_left
            else self._skill_combo_frame_images
        )
        self._set_image_preserving_feet(combo_frames[0])

    def _start_skill_finisher(self) -> None:
        self._is_skilling = True
        self._skill_stage = 2
        self._skill_finisher_available = False
        self._skill_finisher_requested = False
        self._skill_elapsed = 0.0
        self._skill_frame_index = 0
        self.vertical_velocity = 0.0
        finisher_frames = (
            self._skill_finisher_frame_images_left
            if self._facing_left
            else self._skill_finisher_frame_images
        )
        self._set_image_preserving_feet(finisher_frames[0])

    def _update_skill(self, dt: float, bounds: Rect) -> None:
        self._skill_elapsed += dt
        if self._skill_elapsed >= sum(self.SKILL_FRAME_DURATIONS):
            if self._skill_stage == 0 and self._skill_combo_requested:
                self._start_skill_combo()
            elif self._skill_stage == 1 and self._skill_finisher_requested:
                self._start_skill_finisher()
            else:
                self._is_skilling = False
                self._skill_stage = 0
                self._skill_cooldown_remaining = self.SKILL_COOLDOWN
                idle_image = (
                    self._idle_left_image
                    if self._facing_left
                    else self._idle_image
                )
                self._set_image_preserving_feet(idle_image)
        else:
            previous_frame_index = self._skill_frame_index
            self._skill_frame_index = (
                0 if self._skill_elapsed < self.SKILL_FRAME_DURATIONS[0] else 1
            )
            if self._skill_stage == 1:
                skill_frames = (
                    self._skill_combo_frame_images_left
                    if self._facing_left
                    else self._skill_combo_frame_images
                )
                if self._skill_frame_index == 1 and previous_frame_index == 0:
                    self._skill_finisher_available = True
                    self._skill_finisher_elapsed = max(
                        0.0,
                        self._skill_elapsed - self.SKILL_FRAME_DURATIONS[0],
                    )
            elif self._skill_stage == 2:
                skill_frames = (
                    self._skill_finisher_frame_images_left
                    if self._facing_left
                    else self._skill_finisher_frame_images
                )
            else:
                skill_frames = (
                    self._skill_frame_images_left
                    if self._facing_left
                    else self._skill_frame_images
                )
            skill_image = skill_frames[self._skill_frame_index]
            self._set_image_preserving_feet(skill_image)

        self.vertical_velocity = min(
            self.vertical_velocity + self.GRAVITY * dt,
            self.MAX_FALL_SPEED,
        )
        self.rect.y += round(self.vertical_velocity * dt)

    def _start_dash(self, direction: tuple[float, float]) -> None:
        self._dash_start_center = self.rect.center
        self._dash_direction = direction
        self._dash_elapsed = 0.0
        self._dash_frame_index = 0
        self._is_dashing = True
        self.vertical_velocity = 0.0

    def _update_dash(self, dt: float, bounds: Rect) -> None:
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
        self.rect.y = max(self.rect.y, bounds.top)

    def _update_knockback(self, dt: float) -> None:
        if abs(self._knockback_velocity_x) < 1.0:
            self._knockback_velocity_x = 0.0
            return

        self.rect.x += round(self._knockback_velocity_x * dt)
        self._knockback_velocity_x *= max(0.0, 1.0 - 2.0 * dt)

    def update(
        self,
        dt: float,
        keys: set[int],
        bounds: Rect,
    ) -> None:
        self._is_guarding = False
        self._update_knockback(dt)
        self._damage_display_remaining = max(
            0.0,
            self._damage_display_remaining - dt,
        )
        skill_pressed = SDLK_j in keys
        skill_just_pressed = skill_pressed and not self._skill_key_was_pressed
        if self._stun_remaining > 0:
            stun_time = min(dt, self._stun_remaining)
            self._hit_flash_elapsed += stun_time
            self._stun_remaining = max(
                0.0,
                self._stun_remaining - stun_time,
            )
            self.vertical_velocity = min(
                self.vertical_velocity + self.GRAVITY * stun_time,
                self.MAX_FALL_SPEED,
            )
            self.rect.y += round(self.vertical_velocity * stun_time)
            self._skill_key_was_pressed = skill_pressed
            self._dash_key_was_pressed = SDLK_l in keys
            return

        self._skill_cooldown_remaining = max(
            0.0,
            self._skill_cooldown_remaining - dt,
        )
        if self._skill_combo_available:
            self._skill_chain_elapsed += dt
            if self._skill_chain_elapsed > self.SKILL_COMBO_WINDOW:
                self._skill_combo_available = False
        if self._skill_finisher_available:
            self._skill_finisher_elapsed += dt
            if self._skill_finisher_elapsed > self.SKILL_FINISHER_WINDOW:
                self._skill_finisher_available = False

        if self._is_dashing:
            self._update_dash(dt, bounds)
            self._dash_key_was_pressed = SDLK_l in keys
            self._skill_key_was_pressed = skill_pressed
            if self._dash_elapsed >= self.DASH_DURATION:
                self._is_dashing = False
                self._dash_cooldown_remaining = self.DASH_COOLDOWN
            return

        if (
            self._skill_combo_available
            and skill_just_pressed
            and self._skill_cooldown_remaining == 0.0
            and self._skill_chain_elapsed <= self.SKILL_COMBO_WINDOW
            and SDLK_s not in keys
        ):
            if self._is_skilling:
                self._skill_combo_requested = True
                self._skill_combo_available = False
            else:
                self._start_skill_combo()

        if (
            self._skill_finisher_available
            and skill_just_pressed
            and self._skill_cooldown_remaining == 0.0
            and self._skill_finisher_elapsed <= self.SKILL_FINISHER_WINDOW
            and SDLK_s not in keys
        ):
            if self._is_skilling:
                self._skill_finisher_requested = True
                self._skill_finisher_available = False
            else:
                self._start_skill_finisher()

        if self._is_skilling:
            self._update_skill(dt, bounds)
            self._skill_key_was_pressed = skill_pressed
            return

        self._dash_cooldown_remaining = max(
            0.0,
            self._dash_cooldown_remaining - dt,
        )
        guarding = SDLK_s in keys
        self._is_guarding = guarding
        input_horizontal = int(SDLK_d in keys) - int(SDLK_a in keys)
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

        dash_pressed = SDLK_l in keys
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
        if (
            skill_pressed
            and not self._skill_key_was_pressed
            and self._skill_cooldown_remaining == 0.0
            and not guarding
        ):
            self._skill_key_was_pressed = True
            self._start_skill()
            return
        self._skill_key_was_pressed = skill_pressed

        if guarding:
            next_image = (
                self._guard_left_image if self._facing_left else self._guard_image
            )
        elif self._damage_display_remaining > 0.0:
            next_image = (
                self._damage_left_image
                if self._facing_left
                else self._damage_image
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
            self.rect = Rect(0, 0, self.image.width, self.image.height)
            self.rect.midbottom = bottom_center

        self.rect.x += round(horizontal * self.speed * dt)
        self.rect.y += round(self.vertical_velocity * dt)
        self.rect.y = max(self.rect.y, bounds.top)
