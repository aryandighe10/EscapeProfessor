import heapq


def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def get_neighbors(node, cols, rows, walls):
    x, y = node

    candidates = [
        (x + 1, y),
        (x - 1, y),
        (x, y + 1),
        (x, y - 1)
    ]

    neighbors = []

    for cell in candidates:
        if 0 <= cell[0] < cols and 0 <= cell[1] < rows:
            if cell not in walls:
                neighbors.append(cell)

    return neighbors


def danger_cost(cell, professor):
    # professor is one (x, y) cell or a list of cells; the nearest one counts
    if isinstance(professor, list):
        distance = min(heuristic(cell, p) for p in professor)
    else:
        distance = heuristic(cell, professor)

    if distance == 0:
        return 10000
    elif distance <= 1:
        return 1000
    elif distance <= 2:
        return 500
    elif distance <= 3:
        return 200
    elif distance <= 4:
        return 80

    return 0


def border_cost(cell, cols, rows):
    x, y = cell

    distance = min(
        x,
        y,
        cols - 1 - x,
        rows - 1 - y
    )

    if distance <= 1:
        return 30
    elif distance == 2:
        return 20
    elif distance == 3:
        return 10

    return 0


def astar(start, goal, cols, rows, walls, professor, stats=None):
    # If a dict is passed, stats["explored"] is set to the number of
    # nodes expanded (popped from the frontier) by this search.
    explored = 0

    frontier = []

    heapq.heappush(
        frontier,
        (0, start)
    )

    came_from = {
        start: None
    }

    cost_so_far = {
        start: 0
    }

    while frontier:

        _, current = heapq.heappop(frontier)
        explored += 1

        if current == goal:
            break

        for neighbor in get_neighbors(
            current,
            cols,
            rows,
            walls
        ):

            new_cost = (
                cost_so_far[current]
                + 1
                + danger_cost(
                    neighbor,
                    professor
                )
                + border_cost(
                    neighbor,
                    cols,
                    rows
                )
            )

            if (
                neighbor not in cost_so_far
                or new_cost < cost_so_far[neighbor]
            ):

                cost_so_far[neighbor] = new_cost

                priority = (
                    new_cost
                    + heuristic(
                        neighbor,
                        goal
                    )
                )

                heapq.heappush(
                    frontier,
                    (priority, neighbor)
                )

                came_from[neighbor] = current

    if stats is not None:
        stats["explored"] = explored

    if goal not in came_from:
        return []

    path = []

    current = goal

    while current is not None:

        path.append(current)

        current = came_from[current]

    path.reverse()

    return path

def step_towards(start, goal, cols, rows, walls):
    """First step of a plain BFS shortest route; start if unreachable."""
    from collections import deque

    came_from = {start: None}
    queue = deque([start])

    while queue:
        current = queue.popleft()

        if current == goal:
            break

        for neighbor in get_neighbors(current, cols, rows, walls):
            if neighbor not in came_from:
                came_from[neighbor] = current
                queue.append(neighbor)

    if goal not in came_from or goal == start:
        return start

    current = goal
    while came_from[current] != start:
        current = came_from[current]

    return current


def chase_step(start, goal, cols, rows, walls):
    """Next cell on the A* route from start to goal; start if unreachable.

    Reuses astar() with the danger penalty pushed off the map, so the
    professor takes the plain shortest route instead of avoiding itself.
    """
    route = astar(start, goal, cols, rows, walls, (-1000, -1000))

    if len(route) < 2:
        return start

    return route[1]
