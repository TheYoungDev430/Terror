import pygame
import math
import random
import os
import sys

pygame.init()

try:
    pygame.mixer.init()
except Exception:
    pass

WIDTH = 1000
HEIGHT = 650

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Hospital 13")
clock = pygame.time.Clock()

FOV = math.pi / 3
HALF_FOV = FOV / 2
NUM_RAYS = 180
DELTA_ANGLE = FOV / NUM_RAYS
MAX_DEPTH = 32
TILE = 64

DIST = NUM_RAYS / (2 * math.tan(HALF_FOV))
PROJ_COEFF = 3 * DIST * TILE
SCALE = WIDTH // NUM_RAYS

PLAYER_SPEED = 2.4
RUN_SPEED = 3.9
ROT_SPEED = 0.045

BLACK = (0, 0, 0)
WHITE = (240, 240, 240)
RED = (190, 20, 20)
DARK_RED = (80, 0, 0)
GREEN = (80, 230, 100)
YELLOW = (230, 220, 120)
BLUE = (90, 140, 255)
GRAY = (90, 90, 90)
CYAN = (80, 240, 255)

font = pygame.font.SysFont("consolas", 24)
big_font = pygame.font.SysFont("consolas", 58, bold=True)
small_font = pygame.font.SysFont("consolas", 18)

random.seed(13)


def generate_long_hospital_map(total_doors=150):
    width = 21
    rows = []

    rows.append("#" * width)
    rows.append("#...................#")
    rows.append("#..H................#")
    rows.append("#...................#")

    doors_made = 0

    while doors_made < total_doors:
        door_x = random.choice([4, 6, 8, 10, 12, 14, 16])
        row = ["#"] * width
        row[door_x] = "D"
        rows.append("".join(row))
        doors_made += 1

        rows.append("#...................#")

        room_type = random.randint(0, 6)

        if room_type == 0:
            rows.append("#..######D######....#")
            rows.append("#..#B....M...#......#")
            rows.append("#..#....H....#......#")
            rows.append("#..#B....M...#......#")
            rows.append("#..######D######....#")

        elif room_type == 1:
            rows.append("#......#............#")
            rows.append("#..B...D.......M....#")
            rows.append("#......#............#")

        elif room_type == 2:
            rows.append("#............#......#")
            rows.append("#...M........D...B..#")
            rows.append("#............#......#")

        elif room_type == 3:
            rows.append("#..H................#")
            rows.append("#.........B.....M...#")

        elif room_type == 4:
            rows.append("#...B.......B.......#")
            rows.append("#.......M...........#")

        elif room_type == 5:
            rows.append("#...................#")
            rows.append("#....M.........B....#")

        else:
            rows.append("#...................#")
            rows.append("#...................#")

    rows.append("##########D##########")
    rows.append("#.........#.........#")
    rows.append("#.........D....F....#")
    rows.append("#.........#.........#")
    rows.append("#...................#")
    rows.append("#" * width)

    return rows


game_map = generate_long_hospital_map(150)

MAP_H = len(game_map)
MAP_W = len(game_map[0])

player_x = TILE * 2.5
player_y = TILE * 2.5
player_angle = 0.0

flashlight_on = True
battery = 100

health = 100
sanity = 100

opened_doors = set()
hiding = False

message = ""
message_timer = 0
screen_flash = 0

game_over = False
victory = False
files_taken = False

patient_x = TILE * 10.5
patient_y = TILE * (len(game_map) - 4.5)
patient_state = "standing"
patient_speed = 0.0

records_room_entered = False

ROOM_MIN_X = 11
ROOM_MAX_X = 19
ROOM_MIN_Y = len(game_map) - 5
ROOM_MAX_Y = len(game_map) - 3


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def map_at(mx, my):
    if 0 <= mx < MAP_W and 0 <= my < MAP_H:
        return game_map[my][mx]
    return "#"


def world_to_map(x, y):
    return int(x // TILE), int(y // TILE)


def distance(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


def set_message(text, timer=150):
    global message, message_timer
    message = text
    message_timer = timer


def is_wall_at(x, y):
    mx, my = world_to_map(x, y)
    cell = map_at(mx, my)

    if cell == "#":
        return True

    if cell == "D" and (mx, my) not in opened_doors:
        return True

    return False


def line_of_sight(ax, ay, bx, by):
    dist = distance(ax, ay, bx, by)
    steps = int(dist / 8)

    if steps <= 0:
        return True

    for i in range(steps):
        t = i / steps
        x = ax + (bx - ax) * t
        y = ay + (by - ay) * t

        if is_wall_at(x, y):
            return False

    return True


def player_in_records_room():
    mx, my = world_to_map(player_x, player_y)
    return ROOM_MIN_X <= mx <= ROOM_MAX_X and ROOM_MIN_Y <= my <= ROOM_MAX_Y


def resize_keep_aspect(img, max_w, max_h):
    w, h = img.get_size()
    ratio = min(max_w / w, max_h / h)
    new_w = int(w * ratio)
    new_h = int(h * ratio)
    return pygame.transform.smoothscale(img, (new_w, new_h))


def play_boot_sound():
    if os.path.exists("boot.wav"):
        try:
            pygame.mixer.Sound("boot.wav").play()
        except Exception:
            pass


def boot_screen():
    play_boot_sound()

    boot_img = None

    if os.path.exists("boot_logo.png"):
        try:
            boot_img = pygame.image.load("boot_logo.png").convert_alpha()
            boot_img = resize_keep_aspect(boot_img, 650, 350)
        except Exception:
            boot_img = None

    timer = 0

    while timer < 300:
        clock.tick(60)
        timer += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        screen.fill((3, 5, 12))

        for _ in range(900):
            x = random.randint(0, WIDTH - 1)
            y = random.randint(0, HEIGHT - 1)
            shade = random.randint(20, 85)
            screen.set_at((x, y), (shade, shade, shade))

        for y in range(0, HEIGHT, 4):
            pygame.draw.line(screen, (0, 0, 0), (0, y), (WIDTH, y), 1)

        if random.random() < 0.18:
            bar_y = random.randint(0, HEIGHT)
            pygame.draw.rect(
                screen,
                (190, 190, 190),
                (0, bar_y, WIDTH, random.randint(2, 8))
            )

        shake_x = random.randint(-8, 8)
        shake_y = random.randint(-4, 4)
        alpha = clamp(timer * 3, 0, 255)

        if boot_img:
            temp_r = boot_img.copy()
            temp_g = boot_img.copy()
            temp_b = boot_img.copy()

            temp_r.set_alpha(alpha // 2)
            temp_g.set_alpha(alpha)
            temp_b.set_alpha(alpha // 2)

            rect = boot_img.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 45))

            screen.blit(temp_r, (rect.x + shake_x - 4, rect.y + shake_y))
            screen.blit(temp_b, (rect.x + shake_x + 4, rect.y + shake_y))
            screen.blit(temp_g, (rect.x + shake_x, rect.y + shake_y))

        else:
            logo = big_font.render("HOSPITAL 13", True, WHITE)
            logo.set_alpha(alpha)
            screen.blit(
                logo,
                logo.get_rect(center=(WIDTH // 2 + shake_x, HEIGHT // 2 - 60 + shake_y))
            )

        timestamp = small_font.render(
            "CAMERA 03 // 04:17 AM // NO SIGNAL",
            True,
            (180, 180, 180)
        )
        screen.blit(timestamp, (30 + random.randint(-2, 2), 30 + random.randint(-2, 2)))

        if timer > 120:
            warning = font.render("ARCHIVE FOOTAGE RECOVERED", True, RED)
            if random.random() > 0.15:
                screen.blit(warning, warning.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 170)))

        if timer > 210:
            warning2 = small_font.render("PATIENT 13 FILE OPENED", True, (255, 80, 80))
            screen.blit(warning2, warning2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 210)))

        pygame.display.flip()


def title_screen():
    while True:
        clock.tick(60)
        screen.fill(BLACK)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                return

        title = big_font.render("HOSPITAL 13", True, RED)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 90)))

        subtitle = font.render("150 doors. One records room.", True, (160, 160, 160))
        screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 10)))

        press = font.render("PRESS ANY KEY", True, WHITE)
        screen.blit(press, press.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 105)))

        controls = small_font.render(
            "WASD move | Mouse look | E open doors/hide | F flashlight | Shift run | D take files",
            True,
            (130, 130, 130),
        )
        screen.blit(controls, controls.get_rect(center=(WIDTH // 2, HEIGHT - 40)))

        if random.random() < 0.05:
            pygame.draw.rect(screen, DARK_RED, (0, random.randint(0, HEIGHT), WIDTH, 2))

        pygame.display.flip()


def draw_floor_ceiling():
    screen.fill((15, 15, 18))
    pygame.draw.rect(screen, (8, 8, 10), (0, 0, WIDTH, HEIGHT // 2))
    pygame.draw.rect(screen, (24, 24, 24), (0, HEIGHT // 2, WIDTH, HEIGHT // 2))

    for y in range(HEIGHT // 2, HEIGHT, 28):
        shade = int(30 + (y - HEIGHT // 2) * 0.08)
        pygame.draw.line(screen, (shade, shade, shade), (0, y), (WIDTH, y), 1)


def cast_rays():
    start_angle = player_angle - HALF_FOV

    for ray in range(NUM_RAYS):
        angle = start_angle + ray * DELTA_ANGLE
        sin_a = math.sin(angle)
        cos_a = math.cos(angle)

        depth = 1
        hit_type = "#"

        while depth < MAX_DEPTH * TILE:
            x = player_x + depth * cos_a
            y = player_y + depth * sin_a

            mx, my = world_to_map(x, y)
            cell = map_at(mx, my)

            if cell == "#" or (cell == "D" and (mx, my) not in opened_doors):
                hit_type = cell
                break

            depth += 3

        depth *= math.cos(player_angle - angle)
        depth = max(depth, 0.0001)

        proj_height = min(int(PROJ_COEFF / depth), HEIGHT * 2)

        shade = 255 / (1 + depth * depth * 0.00008)
        shade = int(clamp(shade, 15, 190))

        if not flashlight_on:
            shade = int(shade * 0.18)

        if flashlight_on:
            center_dist = abs(ray - NUM_RAYS / 2) / (NUM_RAYS / 2)
            beam = 1.0 - center_dist
            shade = int(shade * (0.22 + beam * 1.35))

        shade = int(clamp(shade, 0, 220))

        if hit_type == "D":
            color = (shade // 2, shade // 3, shade // 5)
        else:
            color = (shade, shade, shade)

        x_pos = ray * SCALE
        y_pos = HEIGHT // 2 - proj_height // 2

        pygame.draw.rect(screen, color, (x_pos, y_pos, SCALE + 1, proj_height))


def sprite_position(wx, wy):
    dx = wx - player_x
    dy = wy - player_y

    theta = math.atan2(dy, dx)
    delta = theta - player_angle

    while delta > math.pi:
        delta -= math.tau

    while delta < -math.pi:
        delta += math.tau

    dist = math.hypot(dx, dy)

    if abs(delta) > HALF_FOV + 0.2:
        return None

    if dist < 20:
        return None

    if not line_of_sight(player_x, player_y, wx, wy):
        return None

    screen_x = WIDTH // 2 + int(math.tan(delta) * DIST)
    scale = max(8, int(900 / dist))

    return screen_x, scale, dist


def draw_sprite(wx, wy, color, label, size=20):
    data = sprite_position(wx, wy)

    if data is None:
        return

    screen_x, scale, dist = data
    radius = int(size * scale / 20)

    light_factor = 1.0

    if not flashlight_on:
        light_factor = 0.22

    draw_color = tuple(int(c * light_factor) for c in color)

    pygame.draw.circle(screen, draw_color, (screen_x, HEIGHT // 2), radius)

    text = small_font.render(label, True, draw_color)
    screen.blit(text, text.get_rect(center=(screen_x, HEIGHT // 2 - radius - 15)))


def draw_bed(wx, wy):
    data = sprite_position(wx, wy)

    if data is None:
        return

    screen_x, scale, dist = data

    w = int(scale * 1.1)
    h = int(scale * 0.38)
    y = HEIGHT // 2 + int(scale * 0.2)

    color = (140, 145, 150)

    if not flashlight_on:
        color = (40, 40, 45)

    pygame.draw.rect(screen, color, (screen_x - w // 2, y, w, h))
    pygame.draw.rect(screen, (210, 210, 210), (screen_x - w // 2 + 6, y - 8, w // 3, 12))
    pygame.draw.line(screen, (80, 80, 85), (screen_x - w // 2, y + h), (screen_x - w // 2, y + h + 12), 3)
    pygame.draw.line(screen, (80, 80, 85), (screen_x + w // 2, y + h), (screen_x + w // 2, y + h + 12), 3)

    text = small_font.render("BED", True, (180, 180, 180))
    screen.blit(text, text.get_rect(center=(screen_x, y - 18)))


def draw_eeg(wx, wy):
    data = sprite_position(wx, wy)

    if data is None:
        return

    screen_x, scale, dist = data

    w = int(scale * 0.6)
    h = int(scale * 0.42)
    y = HEIGHT // 2 - int(scale * 0.1)

    pygame.draw.rect(screen, (25, 25, 28), (screen_x - w // 2, y, w, h))
    pygame.draw.rect(screen, (0, 70, 80), (screen_x - w // 2 + 5, y + 5, w - 10, h - 10))

    points = []
    for i in range(0, w - 12, 6):
        px = screen_x - w // 2 + 6 + i
        py = y + h // 2 + random.randint(-8, 8)
        points.append((px, py))

    if len(points) > 1:
        pygame.draw.lines(screen, CYAN, False, points, 2)

    pygame.draw.line(screen, (90, 90, 90), (screen_x, y + h), (screen_x, y + h + 30), 3)

    text = small_font.render("EEG", True, CYAN)
    screen.blit(text, text.get_rect(center=(screen_x, y - 15)))


def draw_items():
    for y, row in enumerate(game_map):
        for x, cell in enumerate(row):
            wx = x * TILE + TILE // 2
            wy = y * TILE + TILE // 2

            if cell == "F" and not files_taken:
                draw_sprite(wx, wy, BLUE, "FILES", 18)

            elif cell == "H":
                draw_sprite(wx, wy, GRAY, "HIDE", 13)

            elif cell == "B":
                draw_bed(wx, wy)

            elif cell == "M":
                draw_eeg(wx, wy)


def draw_patient_13():
    dx = patient_x - player_x
    dy = patient_y - player_y

    theta = math.atan2(dy, dx)
    delta = theta - player_angle

    while delta > math.pi:
        delta -= math.tau

    while delta < -math.pi:
        delta += math.tau

    dist = math.hypot(dx, dy)

    if abs(delta) > HALF_FOV + 0.25:
        return

    if dist < 20:
        return

    if not line_of_sight(player_x, player_y, patient_x, patient_y):
        return

    screen_x = WIDTH // 2 + int(math.tan(delta) * DIST)

    scale = max(5, int(3000 / dist))
    h = scale
    w = max(8, scale // 3)

    y = HEIGHT // 2 - h // 2

    brightness = 190

    if not flashlight_on:
        brightness = 45

    if dist < 220:
        brightness = 230

    body_color = (brightness, brightness // 7, brightness // 7)

    pygame.draw.rect(screen, body_color, (screen_x - w // 2, y, w, h))
    pygame.draw.circle(screen, (18, 18, 18), (screen_x, y + 22), max(6, w // 2))

    eye_color = RED if random.random() > 0.22 else BLACK
    pygame.draw.circle(screen, eye_color, (screen_x - w // 5, y + 20), 3)
    pygame.draw.circle(screen, eye_color, (screen_x + w // 5, y + 20), 3)

    label = small_font.render("PATIENT 13", True, RED)
    screen.blit(label, label.get_rect(center=(screen_x, y - 18)))


def move_player():
    global player_x, player_y, player_angle, battery

    keys = pygame.key.get_pressed()

    speed = RUN_SPEED if keys[pygame.K_LSHIFT] else PLAYER_SPEED

    if hiding:
        speed = 0

    dx = 0
    dy = 0

    if keys[pygame.K_w]:
        dx += math.cos(player_angle) * speed
        dy += math.sin(player_angle) * speed

    if keys[pygame.K_s]:
        dx -= math.cos(player_angle) * speed
        dy -= math.sin(player_angle) * speed

    if keys[pygame.K_a]:
        dx += math.sin(player_angle) * speed
        dy -= math.cos(player_angle) * speed

    if keys[pygame.K_d]:
        dx -= math.sin(player_angle) * speed
        dy += math.cos(player_angle) * speed

    if keys[pygame.K_LEFT]:
        player_angle -= ROT_SPEED

    if keys[pygame.K_RIGHT]:
        player_angle += ROT_SPEED

    mx, my = pygame.mouse.get_rel()
    player_angle += mx * 0.0028

    new_x = player_x + dx
    new_y = player_y + dy

    if not is_wall_at(new_x, player_y):
        player_x = new_x

    if not is_wall_at(player_x, new_y):
        player_y = new_y

    battery = 100


def interact_e():
    global hiding

    front_x = player_x + math.cos(player_angle) * 55
    front_y = player_y + math.sin(player_angle) * 55

    mx, my = world_to_map(front_x, front_y)
    cell = map_at(mx, my)

    if cell == "D":
        opened_doors.add((mx, my))
        set_message("Master key used. Door opened.")
        return

    px, py = world_to_map(player_x, player_y)

    for yy in range(py - 1, py + 2):
        for xx in range(px - 1, px + 2):
            cell = map_at(xx, yy)

            center_x = xx * TILE + TILE // 2
            center_y = yy * TILE + TILE // 2

            if distance(player_x, player_y, center_x, center_y) > 80:
                continue

            if cell == "H":
                hiding = not hiding

                if hiding:
                    set_message("You hide. Patient 13 listens.")
                else:
                    set_message("You leave hiding.")

                return

    set_message("Nothing useful here.")


def take_files_with_d():
    global files_taken, victory, screen_flash

    if player_in_records_room() and not files_taken:
        files_taken = True
        victory = True
        screen_flash = 40
        set_message("You grabbed the records!")
    else:
        set_message("You need to be inside the records room.")


def update_patient_13():
    global patient_x, patient_y, patient_state, patient_speed
    global records_room_entered, health, game_over, sanity, screen_flash

    if player_in_records_room() and not records_room_entered:
        records_room_entered = True
        patient_state = "entering_room"
        patient_speed = 2.15
        screen_flash = 30
        set_message("Patient 13 saw you enter. PRESS D TO TAKE THE FILES!", 220)

    dist_to_player = distance(patient_x, patient_y, player_x, player_y)

    if patient_state == "standing":
        if dist_to_player < 250 and line_of_sight(patient_x, patient_y, player_x, player_y):
            sanity -= 0.06

    if patient_state == "entering_room":
        angle = math.atan2(player_y - patient_y, player_x - patient_x)

        new_x = patient_x + math.cos(angle) * patient_speed
        new_y = patient_y + math.sin(angle) * patient_speed

        if not is_wall_at(new_x, patient_y):
            patient_x = new_x

        if not is_wall_at(patient_x, new_y):
            patient_y = new_y

        if dist_to_player < 60 and not victory:
            health -= 1.5
            sanity -= 0.6
            screen_flash = 10

            if health <= 0:
                game_over = True

    sanity = clamp(sanity, 0, 100)


def draw_darkness_overlay():
    global screen_flash

    darkness = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    if flashlight_on:
        flicker = random.randint(-15, 20) if random.random() < 0.08 else 0
        radius = int(460 + flicker)
        center = (WIDTH // 2, HEIGHT // 2)

        darkness.fill((0, 0, 0, 205))

        for r in range(radius, 0, -18):
            alpha = int(205 * (1 - r / radius))
            pygame.draw.circle(darkness, (0, 0, 0, alpha), center, r)
    else:
        darkness.fill((0, 0, 0, 235))

    screen.blit(darkness, (0, 0))

    if screen_flash > 0:
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((180, 0, 0, int(clamp(screen_flash * 6, 0, 130))))
        screen.blit(flash, (0, 0))
        screen_flash -= 1


def draw_ui():
    global message_timer

    pygame.draw.rect(screen, BLACK, (0, 0, WIDTH, 72))

    hp_text = small_font.render("HEALTH " + str(int(health)), True, WHITE)
    screen.blit(hp_text, (20, 14))

    battery_text = small_font.render("BATTERY INF", True, YELLOW)
    screen.blit(battery_text, (160, 14))

    door_text = small_font.render("150 DOORS", True, GREEN)
    screen.blit(door_text, (310, 14))

    file_status = "FILES TAKEN" if files_taken else "FILES NOT TAKEN"
    files_text = small_font.render(file_status, True, BLUE if files_taken else GRAY)
    screen.blit(files_text, (465, 14))

    floor_text = small_font.render("DEPTH " + str(int(player_y // TILE)) + "/" + str(MAP_H), True, (190, 190, 190))
    screen.blit(floor_text, (665, 14))

    objective = "OPEN DOORS, REACH PATIENT 13, ENTER RECORDS ROOM, PRESS D"
    obj_text = small_font.render(objective, True, (170, 170, 170))
    screen.blit(obj_text, (20, 44))

    if hiding:
        hide_text = font.render("HIDING", True, GREEN)
        screen.blit(hide_text, hide_text.get_rect(center=(WIDTH // 2, 105)))

    if records_room_entered and not files_taken:
        warning = font.render("PRESS D! TAKE THE FILES!", True, RED)
        screen.blit(warning, warning.get_rect(center=(WIDTH // 2, HEIGHT - 88)))

    if message_timer > 0:
        msg = font.render(message, True, WHITE)
        screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT - 45)))
        message_timer -= 1

    pygame.draw.line(screen, WHITE, (WIDTH // 2 - 8, HEIGHT // 2), (WIDTH // 2 + 8, HEIGHT // 2), 1)
    pygame.draw.line(screen, WHITE, (WIDTH // 2, HEIGHT // 2 - 8), (WIDTH // 2, HEIGHT // 2 + 8), 1)


def draw_minimap():
    tile_size = 6
    radius = 12
    px_tile, py_tile = world_to_map(player_x, player_y)

    surf_size = radius * 2 * tile_size
    surf = pygame.Surface((surf_size, surf_size))
    surf.set_alpha(150)
    surf.fill(BLACK)

    for yy in range(py_tile - radius, py_tile + radius):
        for xx in range(px_tile - radius, px_tile + radius):
            cell = map_at(xx, yy)

            sx = (xx - (px_tile - radius)) * tile_size
            sy = (yy - (py_tile - radius)) * tile_size

            rect = pygame.Rect(sx, sy, tile_size, tile_size)

            if cell == "#":
                pygame.draw.rect(surf, (130, 130, 130), rect)

            elif cell == "D" and (xx, yy) not in opened_doors:
                pygame.draw.rect(surf, (120, 70, 30), rect)

            elif cell == "F":
                pygame.draw.rect(surf, BLUE, rect)

            elif cell == "H":
                pygame.draw.rect(surf, GRAY, rect)

            elif cell == "B":
                pygame.draw.rect(surf, (100, 100, 120), rect)

            elif cell == "M":
                pygame.draw.rect(surf, CYAN, rect)

    center = surf_size // 2
    pygame.draw.circle(surf, GREEN, (center, center), 4)

    mx = int((patient_x // TILE - (px_tile - radius)) * tile_size)
    my = int((patient_y // TILE - (py_tile - radius)) * tile_size)

    if 0 <= mx < surf_size and 0 <= my < surf_size:
        pygame.draw.circle(surf, RED, (mx, my), 4)

    screen.blit(surf, (WIDTH - surf_size - 15, 85))


def death_screen():
    pygame.event.set_grab(False)
    pygame.mouse.set_visible(True)

    while True:
        clock.tick(60)
        screen.fill(BLACK)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                pygame.quit()
                sys.exit()

        txt = big_font.render("PATIENT 13 ENTERED", True, RED)
        screen.blit(txt, txt.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50)))

        sub = font.render("You were too late.", True, WHITE)
        screen.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))

        exit_text = small_font.render("Press any key to exit", True, GRAY)
        screen.blit(exit_text, exit_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 80)))

        pygame.display.flip()


def outside_records_screen():
    pygame.event.set_grab(False)
    pygame.mouse.set_visible(True)

    scroll = 0
    incinerated = False
    burn_timer = 0
    fire_particles = []

    records_text = [
        "OUTSIDE - 4:17 AM",
        "",
        "Rain hits the old hospital gate.",
        "You open the stolen patient folder under the streetlight.",
        "",
        "================ PATIENT RECORDS ================",
        "",
        "PATIENT 01",
        "Name: Henry Miles",
        "Condition: Severe sleep disorder",
        "Note: Reported hearing footsteps in empty corridors.",
        "",
        "PATIENT 04",
        "Name: Clara Evans",
        "Condition: Memory loss",
        "Note: Drew the same black doorway every night.",
        "",
        "PATIENT 07",
        "Name: Thomas Reid",
        "Condition: Unknown fever",
        "Note: Repeated phrase: The room behind him is not empty.",
        "",
        "PATIENT 11",
        "Name: Margaret Shaw",
        "Condition: Extreme paranoia",
        "Note: Claimed a tall patient watched from the records room.",
        "",
        "PATIENT 13",
        "Name: NO REGISTERED NAME",
        "Admission Date: NONE",
        "Discharge Date: NONE",
        "Room: Records Archive",
        "",
        "Doctor's Note:",
        "Patient 13 was never admitted.",
        "Patient 13 was never discharged.",
        "Patient 13 appears only after the records are disturbed.",
        "",
        "Final Entry:",
        "If this file is removed from the hospital,",
        "Patient 13 will follow the reader.",
        "",
        "You hear a footstep behind you.",
        "",
        "Press I to incinerate the hospital.",
        "",
        "================ END OF FILE ================",
        "",
        "UP/DOWN scroll | I incinerate | ESC exit",
    ]

    while True:
        clock.tick(60)
        screen.fill((3, 5, 7))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

                if event.key == pygame.K_DOWN:
                    scroll -= 28

                if event.key == pygame.K_UP:
                    scroll += 28

                if event.key == pygame.K_i and not incinerated:
                    incinerated = True
                    burn_timer = 1

                scroll = clamp(scroll, -600, 0)

        pygame.draw.rect(screen, (10, 15, 20), (0, HEIGHT // 2, WIDTH, HEIGHT // 2))
        pygame.draw.circle(screen, (180, 180, 140), (WIDTH - 120, 90), 45)

        hospital_x = 80
        hospital_y = 275
        hospital_w = 310
        hospital_h = 190

        if not incinerated:
            for i in range(80):
                x = (i * 97) % WIDTH
                y = (i * 41 + pygame.time.get_ticks() // 5) % HEIGHT
                pygame.draw.line(screen, (60, 70, 90), (x, y), (x - 5, y + 12), 1)

            pygame.draw.rect(screen, (18, 18, 22), (hospital_x, hospital_y, hospital_w, hospital_h))
            pygame.draw.rect(screen, (12, 12, 15), (hospital_x + 95, hospital_y - 70, 120, 70))
            pygame.draw.rect(screen, (25, 25, 30), (hospital_x + 130, hospital_y + 90, 50, 100))

            for wx in range(110, 350, 55):
                for wy in range(295, 420, 45):
                    pygame.draw.rect(screen, (70, 75, 80), (wx, wy, 22, 28))

            sign = small_font.render("ST. MARY'S", True, (90, 90, 90))
            screen.blit(sign, (hospital_x + 95, hospital_y + 20))

        if incinerated:
            burn_timer += 1

            pygame.draw.rect(screen, (35, 18, 10), (hospital_x, hospital_y, hospital_w, hospital_h))
            pygame.draw.rect(screen, (25, 12, 8), (hospital_x + 95, hospital_y - 70, 120, 70))
            pygame.draw.rect(screen, (20, 10, 8), (hospital_x + 130, hospital_y + 90, 50, 100))

            for _ in range(12):
                px = random.randint(hospital_x, hospital_x + hospital_w)
                py = random.randint(hospital_y - 60, hospital_y + hospital_h)
                size = random.randint(8, 22)
                speed = random.uniform(1.5, 4.5)
                color = random.choice([
                    (255, 80, 0),
                    (255, 140, 0),
                    (255, 210, 60),
                    (180, 20, 0),
                ])
                fire_particles.append([px, py, size, speed, color])

            new_particles = []

            for p in fire_particles:
                p[1] -= p[3]
                p[2] -= 0.18

                if p[2] > 1:
                    pygame.draw.circle(screen, p[4], (int(p[0]), int(p[1])), int(p[2]))
                    new_particles.append(p)

            fire_particles = new_particles[-500:]

            for _ in range(8):
                sx = random.randint(hospital_x, hospital_x + hospital_w)
                sy = random.randint(hospital_y - 140, hospital_y + 40)
                r = random.randint(18, 45)
                smoke = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(smoke, (35, 35, 35, 80), (r, r), r)
                screen.blit(smoke, (sx, sy))

            patient_screen_x = hospital_x + hospital_w // 2
            patient_screen_y = hospital_y + hospital_h - 35

            pygame.draw.rect(
                screen,
                (20, 0, 0),
                (patient_screen_x - 14, patient_screen_y - 85, 28, 85)
            )

            pygame.draw.circle(
                screen,
                (10, 0, 0),
                (patient_screen_x, patient_screen_y - 95),
                18
            )

            pygame.draw.circle(screen, (255, 0, 0), (patient_screen_x - 6, patient_screen_y - 98), 3)
            pygame.draw.circle(screen, (255, 0, 0), (patient_screen_x + 6, patient_screen_y - 98), 3)

            for _ in range(8):
                fx = patient_screen_x + random.randint(-25, 25)
                fy = patient_screen_y + random.randint(-100, 0)
                flame_color = random.choice([
                    (255, 70, 0),
                    (255, 160, 0),
                    (255, 220, 70),
                ])
                pygame.draw.circle(screen, flame_color, (fx, fy), random.randint(5, 14))

            if burn_timer < 260:
                if random.random() < 0.25:
                    y = random.randint(0, HEIGHT)
                    pygame.draw.rect(screen, (120, 30, 0), (0, y, WIDTH, 3))

            if burn_timer > 120:
                burn_text = big_font.render("THE HOSPITAL BURNS", True, (255, 100, 20))
                screen.blit(burn_text, burn_text.get_rect(center=(WIDTH // 2, 95)))

            if burn_timer > 260:
                final_text = font.render("Patient 13 screams once. Then silence.", True, RED)
                screen.blit(final_text, final_text.get_rect(center=(WIDTH // 2, 150)))

            if burn_timer > 420:
                true_end = big_font.render("TRUE ENDING", True, GREEN)
                screen.blit(true_end, true_end.get_rect(center=(WIDTH // 2, 220)))

                sub = font.render("Hospital 13 has been erased.", True, WHITE)
                screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 285)))

                hint = small_font.render("Press ESC to exit", True, GRAY)
                screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 30)))

        if not incinerated:
            title = big_font.render("YOU ESCAPED", True, GREEN)
            screen.blit(title, title.get_rect(center=(WIDTH // 2, 70)))

            panel = pygame.Surface((760, 470), pygame.SRCALPHA)
            panel.fill((0, 0, 0, 190))
            screen.blit(panel, (120, 135))

            y = 155 + scroll

            for line in records_text:
                color = WHITE

                if "PATIENT 13" in line:
                    color = RED

                if "never" in line.lower():
                    color = RED

                if "follow" in line.lower():
                    color = RED

                if "incinerate" in line.lower():
                    color = (255, 120, 20)

                if line.startswith("PATIENT ") and "13" not in line:
                    color = BLUE

                rendered = small_font.render(line, True, color)
                screen.blit(rendered, (150, y))
                y += 25

            hint = small_font.render("UP/DOWN scroll | I incinerate hospital | ESC exit", True, GRAY)
            screen.blit(hint, hint.get_rect(center=(WIDTH // 2, HEIGHT - 25)))

        pygame.display.flip()


def game_loop():
    global flashlight_on

    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)
    pygame.mouse.get_rel()

    set_message("Open 150 doors. Find Patient 13. Press D in the records room.", 300)

    while True:
        clock.tick(60)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

                if event.key == pygame.K_f:
                    flashlight_on = not flashlight_on

                    if flashlight_on:
                        set_message("Flashlight on.")
                    else:
                        set_message("Flashlight off.")

                if event.key == pygame.K_e:
                    interact_e()

                if event.key == pygame.K_d:
                    take_files_with_d()

        move_player()
        update_patient_13()

        if game_over:
            death_screen()

        if victory:
            outside_records_screen()

        draw_floor_ceiling()
        cast_rays()
        draw_items()
        draw_patient_13()
        draw_darkness_overlay()
        draw_ui()
        draw_minimap()

        if random.random() < 0.002:
            spooky_messages = [
                "Patient 13 is waiting.",
                "The records room is breathing.",
                "Do not remove the file.",
                "Something moved behind the door.",
                "You hear an EEG machine beeping.",
                "A hospital bed moved by itself.",
                "The hallway is longer than before.",
            ]
            set_message(random.choice(spooky_messages), 90)

        pygame.display.flip()


boot_screen()
title_screen()
game_loop()