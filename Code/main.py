from math import ceil, exp, hypot
from pathlib import Path
from time import perf_counter

from PIL import Image as PillowImage
from pico2d import (
    SDL_KEYDOWN,
    SDL_KEYUP,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDLK_F1,
    clear_canvas,
    close_canvas,
    draw_rectangle,
    get_events,
    hide_lattice,
    load_image,
    open_canvas,
    update_canvas,
)

from Background import BackgroundScreen, CentralIslandPlatform
from Character.Dummy import Dummy
from Character.Ezra import Ezra
from Character.SpriteUtils import (
    Rect,
    SpriteImage,
    scale_region_to_visible_height,
)


SCREEN_SIZE = (2880, 1800)
CHARACTER_UI_WIDTH = 600
CHARACTER_UI_MARGIN = 24
CHARACTER_UI_DIR = Path(__file__).resolve().parents[1] / "Sprite" / "UI"
CHARACTER_MARKER_WIDTH = 48
CHARACTER_MARKER_HEIGHT = 36
CHARACTER_MARKER_GAP = 8
CHARACTER_MARKER_COLORS = ((40, 120, 255), (255, 70, 70))
CHARACTER_HIDE_DISTANCE = 1300
LIVES_PER_CHARACTER = 3
START_COUNTDOWN_DURATION = 3.0
START_COUNTDOWN_HEIGHT = 320
LIFE_ICON_HEIGHT = 32
LIFE_ICON_GAP = 6
LIFE_ICON_HORIZONTAL_OFFSET_RATIO = 0.14
LIFE_ICON_VERTICAL_OFFSET_RATIO = 0.07
LIFE_FACE_SOURCE_LEFT = 100
LIFE_FACE_SOURCE_WIDTH = 400
LIFE_FACE_SOURCE_HEIGHT = 300
RESPAWN_DELAY = 0.5
RESPAWN_HEIGHT = 100
RESPAWN_SPREAD = 200
INITIAL_CHARACTER_GAP = 200
PLAYER_START_X_OFFSET = -200
PLATFORM_WIDTH_IN_CHARACTER_HEIGHTS = 6
TILE_SIZE_MULTIPLIER = 1.5
ISLAND_VERTICAL_POSITION_RATIO = 0.8
ISLAND_HORIZONTAL_SCALE = 1.2
ISLAND_IMAGE_WIDTH = 1475
CAMERA_REFERENCE_DISTANCE = 400
CAMERA_MIN_ZOOM = 1
CAMERA_MAX_ZOOM = 2.5
DAMAGE_DIGIT_COLUMNS = 5
DAMAGE_DIGIT_ROWS = 2
DAMAGE_DIGIT_HEIGHT = 82
DAMAGE_DIGIT_GAP = -8


def _load_damage_digits() -> tuple[SpriteImage, ...]:
    digit_path = CHARACTER_UI_DIR / "숫자 UI.png"
    if not digit_path.is_file():
        raise FileNotFoundError(f"Damage digit sprite not found: {digit_path}")

    sheet = load_image(str(digit_path))
    with PillowImage.open(digit_path) as source:
        sheet_width = source.width
        sheet_height = source.height
        alpha = source.convert("RGBA").getchannel("A")

    cell_width = sheet_width // DAMAGE_DIGIT_COLUMNS
    cell_height = sheet_height // DAMAGE_DIGIT_ROWS
    digits: list[SpriteImage] = []
    for index in range(10):
        column = index % DAMAGE_DIGIT_COLUMNS
        row = index // DAMAGE_DIGIT_COLUMNS
        cell_left = column * cell_width
        cell_top = row * cell_height
        alpha_region = alpha.crop(
            (
                cell_left,
                cell_top,
                cell_left + cell_width,
                cell_top + cell_height,
            )
        )
        visible = alpha_region.getbbox()
        if visible is None:
            raise ValueError("Damage digit sprite contains an empty digit")
        left, top, right, bottom = visible
        left += cell_left
        right += cell_left
        top += cell_top
        bottom += cell_top
        source_width = right - left
        source_height = bottom - top
        source_bottom = sheet_height - bottom
        digit_width = round(
            DAMAGE_DIGIT_HEIGHT * source_width / source_height
        )
        digits.append(
            SpriteImage(
                sheet,
                digit_width,
                DAMAGE_DIGIT_HEIGHT,
                (left, source_bottom, source_width, source_height),
            )
        )
    return tuple(digits)


def _draw_damage_digits(
    digits: tuple[SpriteImage, ...],
    value: int,
    ui_center: tuple[float, float],
    ui: SpriteImage,
    on_left: bool = False,
) -> None:
    text = str(max(0, value))
    images = tuple(digits[int(character)] for character in text)
    total_width = sum(image.width for image in images)
    total_width += DAMAGE_DIGIT_GAP * (len(images) - 1)
    horizontal_offset = ui.width * 0.28
    if on_left:
        start_x = ui_center[0] - horizontal_offset - total_width / 2
    else:
        start_x = ui_center[0] + horizontal_offset - total_width / 2
    center_y = ui_center[1] - ui.height / 2 + ui.height * 0.38

    current_x = start_x
    for image in images:
        image.draw(
            current_x + image.width / 2,
            center_y,
        )
        current_x += image.width + DAMAGE_DIGIT_GAP


def _draw_life_icons(
    face: SpriteImage,
    count: int,
    ui_center: tuple[float, float],
    ui: SpriteImage,
    on_left: bool = False,
) -> None:
    total_width = face.width * count + LIFE_ICON_GAP * max(0, count - 1)
    side = -1 if on_left else 1
    center_x = (
        ui_center[0]
        + side * ui.width * LIFE_ICON_HORIZONTAL_OFFSET_RATIO
    )
    center_y = (
        ui_center[1]
        - ui.height / 2
        + ui.height * LIFE_ICON_VERTICAL_OFFSET_RATIO
    )
    current_x = center_x - total_width / 2
    for _ in range(count):
        face.draw(current_x + face.width / 2, center_y)
        current_x += face.width + LIFE_ICON_GAP


def _draw_start_countdown(
    digits: tuple[SpriteImage, ...],
    remaining: float,
    screen_rect: Rect,
) -> None:
    if remaining <= 0.0:
        return

    digit = digits[ceil(remaining)]
    height = START_COUNTDOWN_HEIGHT
    width = round(digit.width * height / digit.height)
    digit.draw(screen_rect.centerx, screen_rect.centery, width, height)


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


def _draw_camera_rect(
    rect: Rect,
    zoom: float,
    camera_offset: tuple[float, float],
    screen_height: int,
    color: tuple[int, int, int],
) -> None:
    left = rect.left * zoom + camera_offset[0]
    right = rect.right * zoom + camera_offset[0]
    bottom = screen_height - (rect.bottom * zoom + camera_offset[1])
    top = screen_height - (rect.top * zoom + camera_offset[1])
    draw_rectangle(left, bottom, right, top, *color)


def _draw_camera_triangle(
    rect: Rect,
    zoom: float,
    camera_offset: tuple[float, float],
    screen_height: int,
    color: tuple[int, int, int],
) -> None:
    center_x = rect.centerx * zoom + camera_offset[0]
    head_y = screen_height - (rect.y * zoom + camera_offset[1])
    tip_y = head_y + CHARACTER_MARKER_GAP * zoom
    marker_width = CHARACTER_MARKER_WIDTH * zoom
    marker_height = CHARACTER_MARKER_HEIGHT * zoom
    slices = 12

    for index in range(slices):
        bottom = tip_y + marker_height * index / slices
        top = tip_y + marker_height * (index + 1) / slices
        half_width = marker_width * (index + 1) / (2 * slices)
        draw_rectangle(
            center_x - half_width,
            bottom,
            center_x + half_width,
            top,
            *color,
            filled=True,
        )


def main() -> None:
    open_canvas(*SCREEN_SIZE, sync=True, full=False)
    hide_lattice()
    try:
        screen_rect = Rect(0, 0, *SCREEN_SIZE)
        background_screen = BackgroundScreen(screen_rect.size)
        ezra = Ezra(center=screen_rect.center)
        dummy = Dummy(center=screen_rect.center, visible_height=ezra.rect.height)
        blue_ui_image = load_image(
            str(CHARACTER_UI_DIR / "Blue_CharacterUI.png")
        )
        red_ui_image = load_image(
            str(CHARACTER_UI_DIR / "Red_CharacterUI.png")
        )
        blue_portrait_image = load_image(str(ezra.UI_PORTRAIT_PATH))
        red_portrait_image = load_image(str(dummy.UI_PORTRAIT_PATH))
        blue_ui_height = round(
            CHARACTER_UI_WIDTH * blue_ui_image.h / blue_ui_image.w
        )
        red_ui_height = round(
            CHARACTER_UI_WIDTH * red_ui_image.h / red_ui_image.w
        )
        blue_ui = SpriteImage(
            blue_ui_image, CHARACTER_UI_WIDTH, blue_ui_height
        )
        red_ui = SpriteImage(
            red_ui_image,
            CHARACTER_UI_WIDTH,
            red_ui_height,
            flip_horizontal=True,
        )
        blue_portrait = SpriteImage(
            blue_portrait_image,
            CHARACTER_UI_WIDTH,
            round(
                CHARACTER_UI_WIDTH
                * blue_portrait_image.h
                / blue_portrait_image.w
            ),
        )
        red_portrait = SpriteImage(
            red_portrait_image,
            CHARACTER_UI_WIDTH,
            round(
                CHARACTER_UI_WIDTH
                * red_portrait_image.h
                / red_portrait_image.w
            ),
            flip_horizontal=True,
        )
        face_source_height = LIFE_FACE_SOURCE_HEIGHT
        life_face = scale_region_to_visible_height(
            blue_portrait_image,
            ezra.UI_PORTRAIT_PATH,
            (
                LIFE_FACE_SOURCE_LEFT,
                blue_portrait_image.h - face_source_height,
                LIFE_FACE_SOURCE_WIDTH,
                face_source_height,
            ),
            LIFE_ICON_HEIGHT,
        )
        red_life_face = life_face.flipped()
        damage_digits = _load_damage_digits()
        blue_ui_center = (
            CHARACTER_UI_MARGIN + blue_ui.width / 2,
            CHARACTER_UI_MARGIN + blue_ui.height / 2,
        )
        red_ui_center = (
            screen_rect.width - CHARACTER_UI_MARGIN - red_ui.width / 2,
            CHARACTER_UI_MARGIN + red_ui.height / 2,
        )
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
            round(
                ezra.rect.right
                + dummy.rect.width / 2
                + INITIAL_CHARACTER_GAP
            ),
            island.platform_y,
        )
        ezra.rect.x += PLAYER_START_X_OFFSET
        characters = (ezra, dummy)
        lives_remaining = {
            character: LIVES_PER_CHARACTER for character in characters
        }
        respawn_x_positions = {
            ezra: ezra.rect.centerx - RESPAWN_SPREAD / 2,
            dummy: dummy.rect.centerx + RESPAWN_SPREAD / 2,
        }
        respawn_timers: dict[Ezra | Dummy, float] = {}
        eliminated_characters: set[Ezra | Dummy] = set()

        camera_zoom = 1.0
        camera_center = (
            (ezra.rect.centerx + dummy.rect.centerx) / 2,
            (ezra.rect.centery + dummy.rect.centery) / 2,
        )
        pressed_keys: set[int] = set()
        show_hitboxes = True
        dummy_hit_during_attack = False
        ezra_hit_during_attack = False
        running = True
        countdown_remaining = START_COUNTDOWN_DURATION
        previous_time = perf_counter()
        while running:
            current_time = perf_counter()
            dt = current_time - previous_time
            previous_time = current_time
            countdown_active = countdown_remaining > 0.0
            for event in get_events():
                if event.type == SDL_QUIT:
                    running = False
                elif event.type == SDL_KEYDOWN:
                    if event.key == SDLK_ESCAPE:
                        running = False
                    elif event.key is not None and not countdown_active:
                        if event.key == SDLK_F1 and event.key not in pressed_keys:
                            show_hitboxes = not show_hitboxes
                        pressed_keys.add(event.key)
                elif event.type == SDL_KEYUP and event.key is not None:
                    pressed_keys.discard(event.key)

            if not running:
                break

            if countdown_active:
                pressed_keys.clear()
                countdown_remaining = max(0.0, countdown_remaining - dt)
            else:
                for character in tuple(respawn_timers):
                    remaining = respawn_timers[character] - dt
                    if remaining <= 0.0:
                        del respawn_timers[character]
                        character.respawn(
                            respawn_x_positions[character],
                            island.platform_y - RESPAWN_HEIGHT,
                        )
                    else:
                        respawn_timers[character] = remaining

                previous_bottoms = {
                    character: character.rect.bottom for character in characters
                }
                for character in characters:
                    if (
                        character in respawn_timers
                        or character in eliminated_characters
                    ):
                        continue
                    if character is dummy:
                        if (
                            ezra in respawn_timers
                            or ezra in eliminated_characters
                        ):
                            dummy.update(dt, set(), screen_rect)
                        else:
                            dummy.update_ai(dt, ezra, screen_rect)
                    else:
                        character.update(dt, pressed_keys, screen_rect)
                    if island.land_player(
                        character.rect,
                        previous_bottoms[character],
                        character.vertical_velocity,
                    ):
                        character.vertical_velocity = 0.0
                        character.on_landed()
                    if (
                        character.rect.centery
                        >= island.platform_y + CHARACTER_HIDE_DISTANCE
                        or character.rect.centerx
                        <= island.platform_rect.left - CHARACTER_HIDE_DISTANCE
                        or character.rect.centerx
                        >= island.platform_rect.right + CHARACTER_HIDE_DISTANCE
                    ):
                        lives_remaining[character] -= 1
                        if lives_remaining[character] > 0:
                            respawn_timers[character] = RESPAWN_DELAY
                        else:
                            eliminated_characters.add(character)

            inactive_characters = set(respawn_timers) | eliminated_characters

            ezra_attack_hitbox = (
                None
                if countdown_active or ezra in inactive_characters
                else ezra.attack_hitbox
            )
            dummy_attack_hitbox = (
                None
                if countdown_active or dummy in inactive_characters
                else dummy.attack_hitbox
            )
            ezra_attack_hits_dummy = (
                ezra_attack_hitbox is not None
                and dummy not in inactive_characters
                and ezra_attack_hitbox.intersects(dummy.hitbox)
            )
            if ezra_attack_hitbox is None:
                dummy_hit_during_attack = False
            elif ezra_attack_hits_dummy and not dummy_hit_during_attack:
                knockback_direction = (
                    1.0
                    if dummy.rect.centerx >= ezra.rect.centerx
                    else -1.0
                )
                dummy.take_hit(
                    ezra.attack_damage,
                    knockback_direction,
                    ezra.attack_has_knockback,
                    guarded=dummy.is_guarding,
                )
                dummy_hit_during_attack = True
            dummy_attack_hits_ezra = (
                dummy_attack_hitbox is not None
                and ezra not in inactive_characters
                and dummy_attack_hitbox.intersects(ezra.hitbox)
            )
            if dummy_attack_hitbox is None:
                ezra_hit_during_attack = False
            elif dummy_attack_hits_ezra and not ezra_hit_during_attack:
                knockback_direction = (
                    1.0
                    if ezra.rect.centerx >= dummy.rect.centerx
                    else -1.0
                )
                ezra.take_hit(
                    dummy.attack_damage,
                    knockback_direction,
                    dummy.attack_has_knockback,
                )
                ezra_hit_during_attack = True

            camera_characters = tuple(
                character
                for character in characters
                if character not in eliminated_characters
            )
            if len(camera_characters) == 2:
                distance = hypot(
                    camera_characters[0].rect.centerx
                    - camera_characters[1].rect.centerx,
                    camera_characters[0].rect.centery
                    - camera_characters[1].rect.centery,
                )
                target_zoom = max(
                    CAMERA_MIN_ZOOM,
                    min(
                        CAMERA_MAX_ZOOM,
                        CAMERA_REFERENCE_DISTANCE / max(distance, 1),
                    ),
                )
                target_camera_center = (
                    (
                        camera_characters[0].rect.centerx
                        + camera_characters[1].rect.centerx
                    )
                    / 2,
                    (
                        camera_characters[0].rect.centery
                        + camera_characters[1].rect.centery
                    )
                    / 2,
                )
            elif camera_characters:
                target_zoom = CAMERA_MIN_ZOOM
                target_camera_center = camera_characters[0].rect.center
            else:
                target_zoom = CAMERA_MIN_ZOOM
                target_camera_center = camera_center
            camera_smoothing = 1.0 - exp(-5 * dt)
            camera_zoom += (target_zoom - camera_zoom) * camera_smoothing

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
                if (
                    character in inactive_characters
                    or not character.hit_flash_visible
                ):
                    continue
                render_image = character.image
                render_rect = character.rect
                if character.is_dashing:
                    render_image = character.dash_effect_image
                    render_rect = Rect(
                        round(
                            character.dash_effect_center[0]
                            - render_image.width / 2
                        ),
                        round(
                            character.dash_effect_center[1]
                            - render_image.height / 2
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
                for effect_image, effect_rect in character.skill_effects:
                    _draw_camera_sprite(
                        effect_image,
                        effect_rect,
                        camera_zoom,
                        camera_offset,
                        screen_rect.height,
                    )
            if show_hitboxes:
                for character in characters:
                    if character in inactive_characters:
                        continue
                    _draw_camera_rect(
                        character.hitbox,
                        camera_zoom,
                        camera_offset,
                        screen_rect.height,
                        (60, 220, 100),
                    )
                if ezra_attack_hitbox is not None:
                    _draw_camera_rect(
                        ezra_attack_hitbox,
                        camera_zoom,
                        camera_offset,
                        screen_rect.height,
                        (255, 200, 40)
                        if ezra_attack_hits_dummy
                        else (255, 70, 50),
                    )
                if dummy_attack_hitbox is not None:
                    _draw_camera_rect(
                        dummy_attack_hitbox,
                        camera_zoom,
                        camera_offset,
                        screen_rect.height,
                        (255, 200, 40)
                        if dummy_attack_hits_ezra
                        else (255, 70, 50),
                    )
            for character, color in zip(
                characters,
                CHARACTER_MARKER_COLORS,
            ):
                if character in inactive_characters:
                    continue
                _draw_camera_triangle(
                    character.rect,
                    camera_zoom,
                    camera_offset,
                    screen_rect.height,
                    color,
                )
            blue_ui.draw(*blue_ui_center)
            blue_portrait.draw(*blue_ui_center)
            _draw_damage_digits(
                damage_digits,
                ezra.damage_taken,
                blue_ui_center,
                blue_ui,
            )
            _draw_life_icons(
                life_face,
                lives_remaining[ezra],
                blue_ui_center,
                blue_ui,
            )
            red_ui.draw(*red_ui_center)
            red_portrait.draw(*red_ui_center)
            _draw_damage_digits(
                damage_digits,
                dummy.damage_taken,
                red_ui_center,
                red_ui,
                on_left=True,
            )
            _draw_life_icons(
                red_life_face,
                lives_remaining[dummy],
                red_ui_center,
                red_ui,
                on_left=True,
            )
            _draw_start_countdown(
                damage_digits,
                countdown_remaining,
                screen_rect,
            )
            update_canvas()
    finally:
        close_canvas()


if __name__ == "__main__":
    main()
