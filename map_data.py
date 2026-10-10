COLS = 20
ROWS = 14

START = (1, 1)
EXIT = (18, 12)

WALLS = set()

# Outer boundary
for x in range(COLS):
    WALLS.add((x, 0))
    WALLS.add((x, ROWS - 1))

for y in range(ROWS):
    WALLS.add((0, y))
    WALLS.add((COLS - 1, y))

# Classroom 1
for x in range(3, 8):
    WALLS.add((x, 3))

# Opening
WALLS.discard((5, 3))


# Classroom 2
for x in range(9, 15):
    WALLS.add((x, 5))

# Opening
WALLS.discard((11, 5))


# Classroom 3
for x in range(4, 8):
    WALLS.add((x, 8))

# Opening
WALLS.discard((6, 8))


# Classroom 4
for x in range(12, 17):
    WALLS.add((x, 9))

# Opening
WALLS.discard((14, 9))


# Pickups: the KEY unlocks the exit, COFFEE speeds up the student,
# BOOK freezes the professors for a few seconds.
PICKUPS = {
    (2, 12): "KEY",
    (9, 3): "COFFEE",
    (16, 7): "BOOK",
}
assert not set(PICKUPS) & WALLS
assert START not in PICKUPS and EXIT not in PICKUPS

# Second professor spawn (top right), far from the first so more of the map is covered
PROFESSOR2_SPAWN = (15, 2)
assert PROFESSOR2_SPAWN not in WALLS


# Professor patrol: a loop through the central corridor
# (east along row 6, back west along row 7).
# Consecutive cells must be adjacent so the professor walks, not teleports.
PATROL = (
    [(x, 6) for x in range(2, COLS - 2)]
    + [(x, 7) for x in range(COLS - 3, 1, -1)]
)

for i, cell in enumerate(PATROL):
    next_cell = PATROL[(i + 1) % len(PATROL)]
    assert cell not in WALLS, f"Patrol cell {cell} is a wall"
    assert abs(cell[0] - next_cell[0]) + abs(cell[1] - next_cell[1]) == 1, \
        f"Patrol cells {cell} and {next_cell} are not adjacent"
