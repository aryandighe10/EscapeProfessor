# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

"Escape the Professor": a small Pygame grid game (Python 3.11, pygame 2.6.1). The player (student) moves through a tile map to the exit while a professor patrols; an A* path to the exit is drawn as a hint and steers away from the professor. There is no git repo, no requirements file, no build step, and no linter config.

## Commands

The virtualenv lives in `.venv` (Windows layout). Run from the project root so the flat-module imports resolve:

```powershell
.venv\Scripts\python.exe main.py          # run the game (WASD/arrows move the student; Enter starts, Esc pauses, R restarts after game over/win)
.venv\Scripts\python.exe test_astar.py    # print the A* path from START to EXIT
.venv\Scripts\python.exe test_pygame.py   # smoke-test that a pygame window opens
.venv\Scripts\pip.exe install pygame      # recreate deps if the venv is rebuilt
```

The `test_*.py` files are plain scripts that print output, not pytest tests; there's no test runner.

## Architecture

All modules sit at the top level and are imported by bare name.

- `settings.py`: tile size, window size, FPS and every color constant. `main.py` pulls it in with `from settings import *`.
- `map_data.py`: the level, defined as module-level data. It holds the `COLS`/`ROWS` grid size, `START` and `EXIT` cells, a `WALLS` set of `(x, y)` tuples built by loops (the outer boundary plus classroom walls, with one cell `discard`ed per wall as a doorway), and the professor's `PATROL` list of cells (now only the professor's spawn, `PATROL[0]`).
- `pathfinding.py`: `astar(start, goal, cols, rows, walls, professor, stats=None)` searches with 4-way movement and a Manhattan heuristic. Each step costs `1 + danger_cost + border_cost`: `danger_cost` is a large penalty within Manhattan distance 4 of the professor, and `border_cost` penalizes cells near the map edge. Because of these penalties the "shortest" path is really the safest one, and the heuristic is no longer tight. The function returns a list of cells from start to goal, or `[]` if the goal can't be reached. If a `stats` dict is passed, it sets `stats["explored"]` to the number of nodes expanded.
- `main.py`: a single script-style file with global state and no classes. A `state` variable (`MENU`, `INSTRUCTIONS`, `PLAYING`, `PAUSED`, `GAME_OVER`, `WIN`) picks which screen is handled and drawn each frame; `change_state()` also starts a short fade-in. `reset_game()` resets every game variable (positions, timers, A* stats, path) and is called on start and every restart; it must be extended if you add new game state. `update_game()` (PLAYING only) steps the student along the A* path every `student_delay` ms, moves the professor every `professor_delay` ms (BFS `step_towards` the student within `chase_range`, otherwise a random walk that avoids turning back), then checks capture (takes priority) and exit. Buttons are `(label, rect)` lists from `get_buttons()`, drawn by `draw_buttons()` and dispatched by `press_button(label)`. The gameplay screen has a top info bar (`BAR_HEIGHT` px) with A* stats and status, and the map is drawn below it, so `draw_cell` offsets y by `BAR_HEIGHT`. The professor danger zone (Manhattan distance <= 4, matching `danger_cost`) is drawn as a translucent red tint.

`main.py` has no `if __name__ == "__main__"` guard, so importing it opens a window and starts the game loop. Don't import it from tests. Game logic that needs testing belongs in `pathfinding.py` or `map_data.py`. `test_astar.py` shows the pattern: call `astar` directly with `PATROL[0]` as the professor position.

Coordinates are always `(x, y)` = `(col, row)` tuples. Pixel position is `cell * TILE_SIZE`.

## Conventions

- `map_data.py` is the single source of truth for `COLS`/`ROWS`; `settings.py` imports them to size the window.
- `PATROL` is no longer walked; only `PATROL[0]` is used as the spawn. Its loop asserts in `map_data.py` still run on import.
- The student is player-controlled (WASD/arrows via `get_input_direction()`), stepping at most once per `student_delay` (180 ms) while a key is held; the A* path is only a hint, re-run after each step. The professor steps on its own timer (`professor_delay`, 450 ms), not per frame. Window size is `SCREEN_WIDTH` x `SCREEN_HEIGHT` (map plus info bar).
- `settings.py` defines `GRID_COLOR`, but nothing uses it yet.
- `main.py` gets the hint path only through `find_path()`, which passes the current `professor` position to `astar`. It's called whenever the student or the professor moves, so the path re-routes as the professor gets close.
