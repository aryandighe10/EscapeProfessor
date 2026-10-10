from pathfinding import astar
from map_data import COLS, ROWS, START, EXIT, WALLS, PATROL


path = astar(
    START,
    EXIT,
    COLS,
    ROWS,
    WALLS,
    PATROL[0]
)


print("A* Path:")

for cell in path:
    print(cell)


print()
print("Number of steps:", len(path) - 1)