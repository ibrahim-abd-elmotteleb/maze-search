"""The environment: the maze, its rules and the human player's state.

A position is a tuple ``(row, column)``. This module knows nothing about
search algorithms or the GUI.
"""

import random

ROAD = "."
WALL = "#"
MUD = "~"

STEP_COSTS = {ROAD: 1, MUD: 5}

# The legal actions, in the order the search algorithms try them.
ACTIONS = {
    "Up": (-1, 0),
    "Right": (0, 1),
    "Down": (1, 0),
    "Left": (0, -1),
}

MIN_SIZE = 5
MAX_SIZE = 41


class MazeError(ValueError):
    """An invalid input or action. The message is shown to the user."""


class Maze:
    """A grid of cells with one start and one goal."""

    def __init__(self, grid, start, goal):
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0])
        self.start = start
        self.goal = goal

    @classmethod
    def from_text(cls, lines):
        """Build a maze from strings using ``S G . # ~``."""
        grid = [list(line) for line in lines]
        marks = {}
        for r, row in enumerate(grid):
            for c, symbol in enumerate(row):
                if symbol in ("S", "G"):
                    marks[symbol] = (r, c)
                    row[c] = ROAD
        return cls(grid, marks["S"], marks["G"])

    def in_bounds(self, position):
        row, col = position
        return 0 <= row < self.rows and 0 <= col < self.cols

    def cell(self, position):
        row, col = position
        return self.grid[row][col]

    def passable(self, position):
        return self.in_bounds(position) and self.cell(position) != WALL

    def step_cost(self, position):
        """Cost of moving *into* ``position``."""
        return STEP_COSTS[self.cell(position)]

    def neighbors(self, position):
        """Return ``(action, next_position)`` for every legal action."""
        row, col = position
        result = []
        for action, (d_row, d_col) in ACTIONS.items():
            target = (row + d_row, col + d_col)
            if self.passable(target):
                result.append((action, target))
        return result

    def move(self, position, action):
        """Transition model: the position reached by taking ``action``."""
        if action not in ACTIONS:
            raise MazeError(f"Unknown action: {action}.")
        d_row, d_col = ACTIONS[action]
        target = (position[0] + d_row, position[1] + d_col)
        if not self.in_bounds(target):
            raise MazeError(f"Cannot move {action}: that is outside the maze.")
        if self.cell(target) == WALL:
            raise MazeError(f"Cannot move {action}: there is a wall.")
        return target

    def set_cell(self, position, kind):
        self._require_inside(position)
        if kind not in (ROAD, WALL, MUD):
            raise MazeError(f"Unknown cell type: {kind}.")
        if kind != ROAD and position in (self.start, self.goal):
            raise MazeError("You cannot cover the start or the goal.")
        row, col = position
        self.grid[row][col] = kind

    def set_start(self, position):
        self._require_free_endpoint(position, other=self.goal)
        self.start = position

    def set_goal(self, position):
        self._require_free_endpoint(position, other=self.start)
        self.goal = position

    def _require_inside(self, position):
        if not self.in_bounds(position):
            raise MazeError("That cell is outside the maze.")

    def _require_free_endpoint(self, position, other):
        self._require_inside(position)
        if self.cell(position) == WALL:
            raise MazeError("The start and the goal cannot be on a wall.")
        if position == other:
            raise MazeError("The start and the goal must be different cells.")
        # An endpoint is always plain road.
        self.set_cell(position, ROAD)


class Walker:
    """The state of a human player walking through a maze."""

    def __init__(self, maze):
        self.maze = maze
        self.position = maze.start
        self.trail = [maze.start]
        self.cost = 0

    @property
    def moves(self):
        return len(self.trail) - 1

    @property
    def finished(self):
        return self.position == self.maze.goal

    def move(self, action):
        if self.finished:
            raise MazeError("You already reached the goal. Press Restart.")
        self.position = self.maze.move(self.position, action)
        self.trail.append(self.position)
        self.cost += self.maze.step_cost(self.position)


def parse_size(rows_text, cols_text):
    """Validate the size typed by the user and return ``(rows, cols)``."""
    try:
        sizes = int(rows_text), int(cols_text)
    except ValueError:
        raise MazeError("Rows and columns must be whole numbers.") from None
    for size in sizes:
        if not MIN_SIZE <= size <= MAX_SIZE or size % 2 == 0:
            raise MazeError(
                f"Rows and columns must be odd numbers from "
                f"{MIN_SIZE} to {MAX_SIZE}."
            )
    return sizes


def generate_maze(rows, cols, loop_chance=0.12, mud_chance=0.12, seed=None):
    """Create a random maze that always has a path.

    1. Depth-first "recursive backtracker" carves a spanning tree of rooms.
    2. Some extra walls are removed so that several routes exist.
    3. Some road cells become mud so that route costs differ.

    ``rows`` and ``cols`` must be odd.
    """
    rng = random.Random(seed)
    grid = [[WALL] * cols for _ in range(rows)]
    grid[0][0] = ROAD
    stack = [(0, 0)]
    while stack:
        row, col = stack[-1]
        unvisited = [
            (row + 2 * d_row, col + 2 * d_col)
            for d_row, d_col in ACTIONS.values()
            if 0 <= row + 2 * d_row < rows
            and 0 <= col + 2 * d_col < cols
            and grid[row + 2 * d_row][col + 2 * d_col] == WALL
        ]
        if not unvisited:
            stack.pop()
            continue
        next_row, next_col = rng.choice(unvisited)
        grid[(row + next_row) // 2][(col + next_col) // 2] = ROAD
        grid[next_row][next_col] = ROAD
        stack.append((next_row, next_col))

    for r in range(rows):
        for c in range(cols):
            # Exactly one odd coordinate: a wall between two rooms.
            if (r + c) % 2 == 1 and rng.random() < loop_chance:
                grid[r][c] = ROAD

    maze = Maze(grid, (0, 0), (rows - 1, cols - 1))
    for r in range(rows):
        for c in range(cols):
            if (grid[r][c] == ROAD and (r, c) not in (maze.start, maze.goal)
                    and rng.random() < mud_chance):
                grid[r][c] = MUD
    return maze
