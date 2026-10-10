import json
import os
import random

import pygame

from settings import *
from map_data import COLS, ROWS, START, EXIT, WALLS, PATROL, PROFESSOR2_SPAWN, PICKUPS
from pathfinding import astar, get_neighbors, chase_step


pygame.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Escape the Professor")

clock = pygame.time.Clock()


# --------------------------------
# Fonts (one family, a few consistent sizes)
# --------------------------------

font_title = pygame.font.SysFont(None, 72)
font_heading = pygame.font.SysFont(None, 44)
font_text = pygame.font.SysFont(None, 28)
font_small = pygame.font.SysFont(None, 24)


# --------------------------------
# Screen states
# --------------------------------

MENU = "MENU"
INSTRUCTIONS = "INSTRUCTIONS"
PLAYING = "PLAYING"
PAUSED = "PAUSED"
GAME_OVER = "GAME_OVER"
WIN = "WIN"

state = MENU
fade_alpha = 0  # > 0 while a screen transition (fade-in) is running


def change_state(new_state):

    global state, fade_alpha

    # Pausing/resuming should not flash, every other change fades in
    if {state, new_state} != {PLAYING, PAUSED}:
        fade_alpha = 255

    state = new_state


# --------------------------------
# Game variables
# --------------------------------

difficulty = DEFAULT_DIFFICULTY
professor_delay = DIFFICULTIES[difficulty]  # ms per professor step, set by difficulty
chase_range = 5  # Manhattan distance at which the professor notices the student
student_delay = 180  # minimum ms between player steps while a key is held

student = START
# --------------------------------
# Timer, steps and score
# --------------------------------

HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")
DIFFICULTY_MULTIPLIER = {"EASY": 1.0, "MEDIUM": 1.5, "HARD": 2.0}


def load_best_scores():

    try:
        with open(HIGHSCORE_FILE) as f:
            return {k: int(v) for k, v in json.load(f).items()}
    except (OSError, ValueError, AttributeError):
        return {}


def save_best_scores():

    try:
        with open(HIGHSCORE_FILE, "w") as f:
            json.dump(best_scores, f)
    except OSError:
        pass  # the game works fine without saving


def calculate_score():

    # Faster and fewer steps score higher, pickups add a bonus,
    # and harder difficulties multiply the total
    seconds = elapsed_ms / 1000
    collected = len(PICKUPS) - len(pickups)
    base = max(2000 - 10 * seconds - 5 * steps, 0) + 100 * collected

    return int(base * DIFFICULTY_MULTIPLIER[difficulty])


best_scores = load_best_scores()
elapsed_ms = 0   # play time, only counts while PLAYING
steps = 0        # cells the student has walked
final_score = 0
new_best = False

KEY_CELL = next(cell for cell, kind in PICKUPS.items() if kind == "KEY")

professors = [PATROL[0], PROFESSOR2_SPAWN]
professors_previous = list(professors)
professor_timer = 0
student_timer = 0
pickups = dict(PICKUPS)  # cells still holding a pickup
has_key = False
boost_timer = 0   # ms of coffee speed boost left
freeze_timer = 0  # ms of professor freeze left
search_stats = {"explored": 0}
recalculations = 0
path = []


# --------------------------------
# A* path (avoids the professor)
# --------------------------------

def find_path():

    global recalculations

    recalculations += 1

    # The exit is locked, so the hint leads to the key first
    return astar(
        student,
        EXIT if has_key else KEY_CELL,
        COLS,
        ROWS,
        WALLS,
        professors,
        search_stats
    )


# --------------------------------
# Reset everything for a new game
# --------------------------------

def reset_game():

    global student, professors, professors_previous
    global professor_timer, student_timer
    global search_stats, recalculations, path
    global pickups, has_key, boost_timer, freeze_timer
    global elapsed_ms, steps, final_score, new_best

    global professor_delay
    professor_delay = DIFFICULTIES[difficulty]

    elapsed_ms = 0
    steps = 0
    final_score = 0
    new_best = False

    pickups = dict(PICKUPS)
    has_key = False
    boost_timer = 0
    freeze_timer = 0

    student = START

    professors = [PATROL[0], PROFESSOR2_SPAWN]
    professors_previous = list(professors)

    professor_timer = 0
    student_timer = 0

    search_stats = {"explored": 0}
    recalculations = 0

    path = find_path()

    print("Initial A* path:", path)
    print("Professors:", professors)


reset_game()


# --------------------------------
# Check movement
# --------------------------------

def can_move(position):

    x, y = position

    if x < 0 or x >= COLS:
        return False

    if y < 0 or y >= ROWS:
        return False

    if position in WALLS:
        return False

    return True


# --------------------------------
# Player input (WASD / arrow keys)
# --------------------------------

def get_input_direction():

    keys = pygame.key.get_pressed()

    if keys[pygame.K_w] or keys[pygame.K_UP]:
        return (0, -1)
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        return (0, 1)
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
        return (-1, 0)
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
        return (1, 0)

    return None


# --------------------------------
# Pickups
# --------------------------------

def collect_pickup():

    global has_key, boost_timer, freeze_timer

    kind = pickups.pop(student, None)

    if kind == "KEY":
        has_key = True
    elif kind == "COFFEE":
        boost_timer = BOOST_TIME
    elif kind == "BOOK":
        freeze_timer = FREEZE_TIME


# --------------------------------
# One step of the game (runs only while PLAYING)
# --------------------------------

def update_game():

    global student, professors, professors_previous
    global professor_timer, student_timer, path
    global boost_timer, freeze_timer
    global elapsed_ms, steps, final_score, new_best

    caught = False

    dt = clock.get_time()
    elapsed_ms += dt
    boost_timer = max(boost_timer - dt, 0)
    freeze_timer = max(freeze_timer - dt, 0)

    # --------------------------------
    # Move student
    # --------------------------------

    student_timer += dt

    direction = get_input_direction()

    # Holding a key repeats the step every step_delay ms (shorter with coffee)
    step_delay = BOOST_DELAY if boost_timer > 0 else student_delay

    if direction and student_timer >= step_delay:

        target = (student[0] + direction[0], student[1] + direction[1])

        if can_move(target):

            student_timer = 0
            student = target
            steps += 1

            collect_pickup()

            # Student walked into the professor
            if student in professors:
                caught = True

            # Recalculate the A* hint path
            path = find_path()

    # --------------------------------
    # Move professor
    # --------------------------------

    if freeze_timer > 0:
        professor_timer = 0  # frozen: no time builds up toward a step
    else:
        professor_timer += dt

    if professor_timer >= professor_delay:

        # Keep the leftover time so the speed stays accurate, but never
        # bank more than one step: at most one cell is moved per frame
        professor_timer = min(professor_timer - professor_delay, professor_delay)

        for i, professor in enumerate(professors):

            distance = abs(student[0] - professor[0]) + abs(student[1] - professor[1])

            if distance <= chase_range:
                # Student noticed: take one step along the A* route
                new_cell = chase_step(professor, student, COLS, ROWS, WALLS)
            else:
                # Wander randomly, avoiding turning straight back
                options = get_neighbors(professor, COLS, ROWS, WALLS)
                forward = [c for c in options if c != professors_previous[i]]
                new_cell = random.choice(forward or options)

            professors_previous[i] = professor
            professors[i] = new_cell

            # Professor reached the student
            if student == new_cell:
                caught = True

        # Professor moved, so the safest route may have changed
        path = find_path()

    # --------------------------------
    # Check collision (also checked right after each move above)
    # --------------------------------

    if student in professors:
        caught = True

    if caught:

        print("CAUGHT BY PROFESSOR!")
        change_state(GAME_OVER)

    # --------------------------------
    # Check exit
    # --------------------------------

    elif student == EXIT and has_key:

        print("YOU ESCAPED!")

        final_score = calculate_score()

        if final_score > best_scores.get(difficulty, 0):
            best_scores[difficulty] = final_score
            new_best = True
            save_best_scores()

        change_state(WIN)


# --------------------------------
# Drawing helpers
# --------------------------------

def draw_text(text, font, color, center=None, topleft=None, topright=None):

    image = font.render(text, True, color)

    if center:
        rect = image.get_rect(center=center)
    elif topright:
        rect = image.get_rect(topright=topright)
    else:
        rect = image.get_rect(topleft=topleft)

    screen.blit(image, rect)


def draw_cell(cell, color):

    x, y = cell

    rect = pygame.Rect(
        x * TILE_SIZE,
        y * TILE_SIZE + BAR_HEIGHT,  # the info bar sits above the map
        TILE_SIZE - 1,
        TILE_SIZE - 1
    )

    pygame.draw.rect(screen, color, rect)


# --------------------------------
# Map art: drawn once into map_surface, then blitted every frame
# --------------------------------

def draw_brick(surface, rect):

    surface.fill(BRICK, rect)

    # Mortar lines, with every other course shifted half a brick
    for i, y in enumerate(range(rect.top, rect.bottom, 10)):
        pygame.draw.line(surface, BRICK_MORTAR, (rect.left, y), (rect.right, y))
        offset = 10 if i % 2 else 0
        for x in range(rect.left + offset, rect.right, 20):
            pygame.draw.line(surface, BRICK_MORTAR, (x, y), (x, min(y + 10, rect.bottom)))


def draw_locker(surface, rect):

    surface.fill(LOCKER, rect)
    pygame.draw.rect(surface, LOCKER_DARK, rect, 2)

    # Air vents near the top and a handle
    for i in range(3):
        y = rect.top + 7 + i * 4
        pygame.draw.line(surface, LOCKER_DARK, (rect.left + 9, y), (rect.right - 10, y), 2)

    pygame.draw.rect(surface, (200, 200, 210), (rect.right - 12, rect.centery + 2, 3, 8))


def build_map_surface():

    surface = pygame.Surface((WIDTH, HEIGHT))

    for y in range(ROWS):
        for x in range(COLS):

            rect = pygame.Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)

            if (x, y) in WALLS:
                if x in (0, COLS - 1) or y in (0, ROWS - 1):
                    draw_brick(surface, rect)
                else:
                    surface.fill(FLOOR, rect)
                    draw_locker(surface, rect)
            else:
                # Checkerboard floor tiles
                surface.fill(FLOOR if (x + y) % 2 == 0 else FLOOR_ALT, rect)

    return surface


map_surface = build_map_surface()


def draw_exit():

    x = EXIT[0] * TILE_SIZE
    y = EXIT[1] * TILE_SIZE + BAR_HEIGHT

    pygame.draw.rect(screen, EXIT_COLOR, (x, y, TILE_SIZE, TILE_SIZE))

    # Door with two panels and a knob
    door = pygame.Rect(x + 6, y + 3, TILE_SIZE - 12, TILE_SIZE - 3)
    pygame.draw.rect(screen, (120, 80, 45), door)
    pygame.draw.rect(screen, (70, 45, 25), door, 2)
    pygame.draw.rect(screen, (95, 62, 34), (x + 10, y + 7, TILE_SIZE - 20, 11), 1)
    pygame.draw.rect(screen, (95, 62, 34), (x + 10, y + 22, TILE_SIZE - 20, 11), 1)
    pygame.draw.circle(screen, (230, 190, 70), (x + TILE_SIZE - 12, y + TILE_SIZE // 2 + 2), 2)

    # Padlock while the key has not been found
    if not has_key:
        cx = x + TILE_SIZE // 2
        cy = y + TILE_SIZE // 2
        pygame.draw.rect(screen, (230, 190, 70), (cx - 5, cy - 6, 3, 6), 2)
        pygame.draw.rect(screen, (230, 190, 70), (cx + 2, cy - 6, 3, 6), 2)
        pygame.draw.rect(screen, (230, 190, 70), (cx - 6, cy - 1, 12, 9))
        pygame.draw.rect(screen, (90, 70, 20), (cx - 6, cy - 1, 12, 9), 1)


def draw_pickup(cell, kind):

    cx = cell[0] * TILE_SIZE + TILE_SIZE // 2
    cy = cell[1] * TILE_SIZE + BAR_HEIGHT + TILE_SIZE // 2

    # Light badge so the icon stands out on the floor
    pygame.draw.circle(screen, (250, 250, 235), (cx, cy), 16)
    pygame.draw.circle(screen, (200, 170, 60), (cx, cy), 16, 2)

    if kind == "COFFEE":
        pygame.draw.rect(screen, (110, 70, 40), (cx - 7, cy - 3, 12, 10))
        pygame.draw.circle(screen, (110, 70, 40), (cx + 6, cy + 2), 4, 2)
        pygame.draw.line(screen, (150, 150, 160), (cx - 4, cy - 5), (cx - 4, cy - 9), 2)  # steam
        pygame.draw.line(screen, (150, 150, 160), (cx, cy - 5), (cx, cy - 9), 2)

    elif kind == "BOOK":
        pygame.draw.rect(screen, (170, 50, 60), (cx - 8, cy - 8, 16, 16))
        pygame.draw.rect(screen, (250, 250, 240), (cx - 6, cy + 4, 14, 3))  # pages
        pygame.draw.line(screen, (100, 25, 35), (cx - 5, cy - 8), (cx - 5, cy + 8), 2)  # spine
        pygame.draw.line(screen, (240, 200, 60), (cx - 1, cy - 3), (cx + 5, cy - 3), 2)  # title

    elif kind == "KEY":
        gold = (225, 175, 40)
        pygame.draw.circle(screen, gold, (cx - 5, cy), 5, 3)
        pygame.draw.line(screen, gold, (cx, cy), (cx + 9, cy), 3)
        pygame.draw.line(screen, gold, (cx + 6, cy), (cx + 6, cy + 4), 2)
        pygame.draw.line(screen, gold, (cx + 9, cy), (cx + 9, cy + 4), 2)


def draw_stick_figure(cell, color, professor=False):

    # Stick figure centered in the cell; the professor gets glasses and a tie
    px = cell[0] * TILE_SIZE + TILE_SIZE // 2
    py = cell[1] * TILE_SIZE + BAR_HEIGHT

    head = (px, py + 10)
    neck = (px, py + 15)
    hip = (px, py + 27)

    pygame.draw.circle(screen, color, head, 6, 2)
    pygame.draw.line(screen, color, neck, hip, 3)
    pygame.draw.line(screen, color, (px, py + 19), (px - 8, py + 25), 3)  # arms
    pygame.draw.line(screen, color, (px, py + 19), (px + 8, py + 25), 3)
    pygame.draw.line(screen, color, hip, (px - 7, py + 37), 3)  # legs
    pygame.draw.line(screen, color, hip, (px + 7, py + 37), 3)

    if professor:
        pygame.draw.line(screen, color, (px - 5, py + 9), (px + 5, py + 9), 2)  # glasses
        pygame.draw.polygon(screen, color, [(px, py + 16), (px - 3, py + 21), (px, py + 26), (px + 3, py + 21)])
    else:
        pygame.draw.rect(screen, color, (px - 4, py + 16, 8, 8), 2)  # backpack


danger_tile = pygame.Surface((TILE_SIZE - 1, TILE_SIZE - 1), pygame.SRCALPHA)
danger_tile.fill(DANGER_ZONE_COLOR)


def draw_danger_zone():

    # Same area that astar() penalizes: Manhattan distance <= 4
    for y in range(ROWS):
        for x in range(COLS):

            if (x, y) in WALLS:
                continue

            if any(abs(x - p[0]) + abs(y - p[1]) <= 4 for p in professors):
                screen.blit(danger_tile, (x * TILE_SIZE, y * TILE_SIZE + BAR_HEIGHT))


def get_status():

    if state == PAUSED:
        return "PAUSED"
    if state == GAME_OVER:
        return "CAUGHT"
    if state == WIN:
        return "ESCAPED"
    return "ESCAPING"


def draw_info_bar():

    pygame.draw.rect(screen, BAR_BG, (0, 0, SCREEN_WIDTH, BAR_HEIGHT))
    pygame.draw.line(screen, BAR_BORDER, (0, BAR_HEIGHT - 1), (SCREEN_WIDTH, BAR_HEIGHT - 1), 2)

    draw_text("ESCAPE THE PROFESSOR", font_heading, TEXT_COLOR, topleft=(16, 8))
    draw_text(difficulty + "   STATUS: " + get_status(), font_text, PATH_COLOR, topright=(SCREEN_WIDTH - 16, 14))

    stats = (
        "A* Path Length: " + str(max(len(path) - 1, 0))
        + "     Nodes Explored: " + str(search_stats["explored"])
        + "     Recalculations: " + str(recalculations)
    )
    draw_text(stats, font_small, TEXT_DIM, topleft=(16, 44))

    # Objective and active pickup effects
    if has_key:
        draw_text("KEY: FOUND - reach the exit", font_small, EXIT_COLOR, topleft=(16, 68))
    else:
        draw_text("KEY: find it to unlock the exit", font_small, PATH_COLOR, topleft=(16, 68))

    draw_text("TIME %.1fs   STEPS %d" % (elapsed_ms / 1000, steps), font_small, TEXT_COLOR, topleft=(330, 68))

    effects = []
    if boost_timer > 0:
        effects.append("COFFEE %.1fs" % (boost_timer / 1000))
    if freeze_timer > 0:
        effects.append("FROZEN %.1fs" % (freeze_timer / 1000))
    if effects:
        draw_text("   ".join(effects), font_small, FROZEN_COLOR, topright=(SCREEN_WIDTH - 16, 68))


def draw_game():

    screen.fill(BACKGROUND)

    # Map (floor tiles, brick border, lockers) was drawn once up front
    screen.blit(map_surface, (0, BAR_HEIGHT))

    # Professor danger zone (red tint)
    draw_danger_zone()

    # A* path
    for cell in path:
        if cell != student and cell != EXIT and cell not in pickups:
            draw_cell(cell, PATH_COLOR)

    draw_exit()

    for cell, kind in pickups.items():
        draw_pickup(cell, kind)

    draw_stick_figure(student, STUDENT_COLOR)

    professor_color = FROZEN_COLOR if freeze_timer > 0 else PROFESSOR_COLOR
    for professor in professors:
        draw_stick_figure(professor, professor_color, professor=True)

    draw_info_bar()


# --------------------------------
# Buttons
# --------------------------------

BUTTON_WIDTH = 280
BUTTON_HEIGHT = 48
BUTTON_GAP = 16


def make_buttons(labels, top):

    # Returns a list of (label, rect), stacked vertically and centered
    buttons = []

    for i, label in enumerate(labels):
        rect = pygame.Rect(
            (SCREEN_WIDTH - BUTTON_WIDTH) // 2,
            top + i * (BUTTON_HEIGHT + BUTTON_GAP),
            BUTTON_WIDTH,
            BUTTON_HEIGHT
        )
        buttons.append((label, rect))

    return buttons


def get_buttons():

    if state == MENU:
        return make_buttons(["START GAME", "DIFFICULTY: " + difficulty, "INSTRUCTIONS", "QUIT"], 265)

    if state == INSTRUCTIONS:
        return make_buttons(["BACK"], SCREEN_HEIGHT - 80)

    if state == PAUSED:
        return make_buttons(["RESUME", "RESTART", "MAIN MENU"], 265)

    if state == GAME_OVER:
        return make_buttons(["RESTART", "MAIN MENU", "QUIT"], 265)

    if state == WIN:
        return make_buttons(["PLAY AGAIN", "MAIN MENU", "QUIT"], 330)  # room for the score lines

    return []


def draw_buttons(buttons, mouse_pos):

    for label, rect in buttons:

        hovered = rect.collidepoint(mouse_pos)

        pygame.draw.rect(screen, BUTTON_HOVER if hovered else BUTTON_COLOR, rect, border_radius=8)
        pygame.draw.rect(screen, BUTTON_BORDER, rect, 2, border_radius=8)

        draw_text(label, font_text, TEXT_COLOR, center=rect.center)


def press_button(label):

    global running, difficulty

    if label in ("START GAME", "PLAY AGAIN", "RESTART"):
        reset_game()
        change_state(PLAYING)

    elif label.startswith("DIFFICULTY"):
        names = list(DIFFICULTIES)
        difficulty = names[(names.index(difficulty) + 1) % len(names)]

    elif label == "INSTRUCTIONS":
        change_state(INSTRUCTIONS)

    elif label in ("BACK", "MAIN MENU"):
        change_state(MENU)

    elif label == "RESUME":
        change_state(PLAYING)

    elif label == "QUIT":
        running = False


# --------------------------------
# Screens
# --------------------------------

def draw_menu(mouse_pos):

    screen.fill(BACKGROUND)

    draw_text("ESCAPE THE PROFESSOR", font_title, TEXT_COLOR, center=(SCREEN_WIDTH // 2, 130))
    draw_text("An A* Pathfinding Simulation", font_heading, PATH_COLOR, center=(SCREEN_WIDTH // 2, 195))
    pygame.draw.line(screen, BAR_BORDER, (200, 235), (SCREEN_WIDTH - 200, 235), 2)

    draw_buttons(get_buttons(), mouse_pos)

    draw_text("ENTER = start     WASD / arrows = move     ESC = pause", font_small, TEXT_DIM,
              center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30))


def draw_instructions(mouse_pos):

    screen.fill(BACKGROUND)

    draw_text("HOW TO PLAY", font_title, TEXT_COLOR, center=(SCREEN_WIDTH // 2, 55))

    rules = [
        "You are a student trying to reach the EXIT.",
        "Move with WASD or the arrow keys.",
        "Two professors patrol the college and chase you up close.",
        "Avoid the professors and the red danger zone.",
        "The yellow A* path is a hint; it re-routes around the professors.",
        "The exit is locked: find the KEY first.",
        "COFFEE gives a speed boost; a BOOK freezes the professors.",
        "Reach the EXIT before getting caught.",
    ]

    for i, rule in enumerate(rules):
        draw_text("-  " + rule, font_text, TEXT_COLOR, topleft=(120, 115 + i * 32))

    draw_text("COLORS AND SYMBOLS", font_heading, PATH_COLOR, topleft=(120, 375))

    legend = [
        (STUDENT_COLOR, "Student", "player"),
        (PROFESSOR_COLOR, "Professors", "enemies"),
        (PATH_COLOR, "Yellow path", "A* calculated path"),
        ((235, 150, 150), "Red area", "professor danger zone"),
        (EXIT_COLOR, "Green area", "exit"),
    ]

    for i, (color, name, meaning) in enumerate(legend):
        y = 425 + i * 32
        pygame.draw.rect(screen, color, (120, y, 22, 22))
        pygame.draw.rect(screen, BUTTON_BORDER, (120, y, 22, 22), 1)
        draw_text(name + "  -  " + meaning, font_text, TEXT_COLOR, topleft=(158, y + 2))

    draw_buttons(get_buttons(), mouse_pos)


def draw_overlay_menu(title, title_color, mouse_pos):

    # Game stays visible (frozen) behind a dark layer and a panel
    draw_game()

    dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 150))
    screen.blit(dim, (0, 0))

    panel = pygame.Rect(0, 0, 560, 380 if state == WIN else 310)
    panel.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20)
    pygame.draw.rect(screen, BAR_BG, panel, border_radius=12)
    pygame.draw.rect(screen, BAR_BORDER, panel, 2, border_radius=12)

    draw_text(title, font_heading, title_color, center=(SCREEN_WIDTH // 2, panel.top + 45))

    if state == WIN:
        middle = SCREEN_WIDTH // 2
        draw_text("Time %.1fs     Steps %d" % (elapsed_ms / 1000, steps), font_text, TEXT_COLOR,
                  center=(middle, panel.top + 90))
        draw_text("SCORE  " + str(final_score), font_heading, PATH_COLOR, center=(middle, panel.top + 128))

        if new_best:
            best_line, best_color = "NEW BEST for " + difficulty + "!", EXIT_COLOR
        else:
            best_line, best_color = "Best (" + difficulty + "): " + str(best_scores.get(difficulty, 0)), TEXT_DIM
        draw_text(best_line, font_small, best_color, center=(middle, panel.top + 160))

    elif state == GAME_OVER:
        draw_text("Survived %.1fs" % (elapsed_ms / 1000), font_small, TEXT_DIM,
                  center=(SCREEN_WIDTH // 2, panel.top + 80))

    draw_buttons(get_buttons(), mouse_pos)


def draw_transition():

    global fade_alpha

    if fade_alpha > 0:

        fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        fade.set_alpha(fade_alpha)
        screen.blit(fade, (0, 0))

        fade_alpha = max(fade_alpha - 25, 0)


# --------------------------------
# Input
# --------------------------------

def handle_events():

    global running

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        # Mouse click on a button
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

            for label, rect in get_buttons():
                if rect.collidepoint(event.pos):
                    press_button(label)
                    break

        # Keyboard shortcuts
        elif event.type == pygame.KEYDOWN:

            enter = event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            escape = event.key == pygame.K_ESCAPE

            if state == MENU:
                if enter:
                    press_button("START GAME")

            elif state == INSTRUCTIONS:
                if escape or enter:
                    press_button("BACK")

            elif state == PLAYING:
                if escape:
                    change_state(PAUSED)

            elif state == PAUSED:
                if escape or enter:
                    press_button("RESUME")
                elif event.key == pygame.K_r:
                    press_button("RESTART")

            elif state in (GAME_OVER, WIN):
                if enter or event.key == pygame.K_r:
                    press_button("RESTART")
                elif escape:
                    press_button("MAIN MENU")


# --------------------------------
# Main loop
# --------------------------------

running = True

while running:

    mouse_pos = pygame.mouse.get_pos()

    handle_events()

    if state == PLAYING:
        update_game()

    if state == MENU:
        draw_menu(mouse_pos)

    elif state == INSTRUCTIONS:
        draw_instructions(mouse_pos)

    elif state == PLAYING:
        draw_game()

    elif state == PAUSED:
        draw_overlay_menu("GAME PAUSED", TEXT_COLOR, mouse_pos)

    elif state == GAME_OVER:
        draw_overlay_menu("CAUGHT BY THE PROFESSOR!", PROFESSOR_COLOR, mouse_pos)

    elif state == WIN:
        draw_overlay_menu("YOU ESCAPED!", EXIT_COLOR, mouse_pos)

    draw_transition()

    pygame.display.flip()

    clock.tick(FPS)


pygame.quit()
