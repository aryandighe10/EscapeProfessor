from map_data import COLS, ROWS

TILE_SIZE = 40

WIDTH = COLS * TILE_SIZE
HEIGHT = ROWS * TILE_SIZE

FPS = 60

# Colors
BACKGROUND = (30, 30, 35)
FLOOR = (220, 220, 210)
WALL = (70, 70, 80)

STUDENT_COLOR = (40, 100, 240)
PROFESSOR_COLOR = (220, 50, 50)
EXIT_COLOR = (40, 180, 80)

GRID_COLOR = (180, 180, 180)
PATH_COLOR = (240, 200, 60)
# Top information bar (drawn above the map)
BAR_HEIGHT = 94
SCREEN_WIDTH = WIDTH
SCREEN_HEIGHT = HEIGHT + BAR_HEIGHT

# UI colors
BAR_BG = (24, 24, 30)
BAR_BORDER = (90, 90, 105)
TEXT_COLOR = (235, 235, 235)
TEXT_DIM = (150, 150, 165)
BUTTON_COLOR = (50, 52, 68)
BUTTON_HOVER = (80, 110, 200)
BUTTON_BORDER = (140, 140, 165)
DANGER_ZONE_COLOR = (220, 40, 40, 70)  # translucent red (RGBA)

# Map art
FLOOR_ALT = (210, 210, 198)  # second checkerboard tile color
BRICK = (125, 72, 62)
BRICK_MORTAR = (85, 52, 46)
LOCKER = (70, 100, 140)
LOCKER_DARK = (40, 62, 92)
FROZEN_COLOR = (140, 200, 255)  # professors while frozen by a book

# Pickups
BOOST_TIME = 5000   # ms of speed boost from coffee
BOOST_DELAY = 90    # student step delay while boosted
FREEZE_TIME = 4000  # ms professors stay frozen after a book

# Difficulty: milliseconds between professor steps (lower = faster).
# The student steps at most every 180 ms (student_delay in main.py), so:
#   EASY   400 ms -> student is ~2.2x faster
#   MEDIUM 300 ms -> student is ~1.7x faster
#   HARD   230 ms -> student is ~1.3x faster
DIFFICULTIES = {
    "EASY": 400,
    "MEDIUM": 300,
    "HARD": 230,
}
DEFAULT_DIFFICULTY = "MEDIUM"
