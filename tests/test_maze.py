"""Tests for the environment rules (maze_finder/maze.py)."""

import unittest

from maze_finder.maze import (
    MUD, ROAD, WALL, Maze, MazeError, Walker, generate_maze, parse_size,
)

LAYOUT = [
    "S.#",
    ".~#",
    "..G",
]


class MazeTests(unittest.TestCase):
    def setUp(self):
        self.maze = Maze.from_text(LAYOUT)

    def test_from_text_reads_start_goal_and_cells(self):
        self.assertEqual((0, 0), self.maze.start)
        self.assertEqual((2, 2), self.maze.goal)
        self.assertEqual(WALL, self.maze.cell((0, 2)))
        self.assertEqual(MUD, self.maze.cell((1, 1)))

    def test_neighbors_skip_walls_and_outside(self):
        self.assertEqual(
            [("Right", (0, 1)), ("Down", (1, 0))], self.maze.neighbors((0, 0))
        )

    def test_step_cost_is_higher_on_mud(self):
        self.assertEqual(1, self.maze.step_cost((0, 1)))
        self.assertEqual(5, self.maze.step_cost((1, 1)))

    def test_wall_cannot_cover_start_or_goal(self):
        for position in (self.maze.start, self.maze.goal):
            with self.assertRaises(MazeError):
                self.maze.set_cell(position, WALL)

    def test_start_and_goal_must_differ_and_avoid_walls(self):
        with self.assertRaises(MazeError):
            self.maze.set_start(self.maze.goal)
        with self.assertRaises(MazeError):
            self.maze.set_goal(self.maze.start)
        with self.assertRaises(MazeError):
            self.maze.set_start((0, 2))

    def test_editing_outside_the_maze_is_rejected(self):
        with self.assertRaises(MazeError):
            self.maze.set_cell((5, 5), ROAD)

    def test_unknown_cell_type_is_rejected(self):
        with self.assertRaises(MazeError):
            self.maze.set_cell((0, 1), "?")


class WalkerTests(unittest.TestCase):
    def setUp(self):
        self.walker = Walker(Maze.from_text(LAYOUT))

    def test_legal_moves_change_state_and_add_cost(self):
        self.walker.move("Right")
        self.walker.move("Down")
        self.assertEqual((1, 1), self.walker.position)
        self.assertEqual(2, self.walker.moves)
        self.assertEqual(6, self.walker.cost)

    def test_illegal_moves_are_rejected_with_a_message(self):
        with self.assertRaisesRegex(MazeError, "outside"):
            self.walker.move("Up")
        self.walker.move("Right")
        with self.assertRaisesRegex(MazeError, "wall"):
            self.walker.move("Right")
        with self.assertRaisesRegex(MazeError, "Unknown"):
            self.walker.move("Jump")
        self.assertEqual((0, 1), self.walker.position)
        self.assertEqual(1, self.walker.moves)

    def test_no_moves_after_reaching_the_goal(self):
        for action in ("Down", "Down", "Right", "Right"):
            self.walker.move(action)
        self.assertTrue(self.walker.finished)
        with self.assertRaisesRegex(MazeError, "already"):
            self.walker.move("Left")


class GeneratorTests(unittest.TestCase):
    def test_perfect_maze_connects_every_open_cell(self):
        maze = generate_maze(11, 15, loop_chance=0, mud_chance=0, seed=3)
        seen, todo = {maze.start}, [maze.start]
        while todo:
            for _, position in maze.neighbors(todo.pop()):
                if position not in seen:
                    seen.add(position)
                    todo.append(position)
        open_cells = sum(row.count(ROAD) for row in maze.grid)
        self.assertEqual(open_cells, len(seen))
        self.assertIn(maze.goal, seen)

    def test_same_seed_gives_same_maze(self):
        self.assertEqual(
            generate_maze(9, 9, seed=1).grid, generate_maze(9, 9, seed=1).grid
        )

    def test_start_and_goal_are_not_mud(self):
        maze = generate_maze(9, 9, mud_chance=1, seed=1)
        self.assertEqual(ROAD, maze.cell(maze.start))
        self.assertEqual(ROAD, maze.cell(maze.goal))


class ParseSizeTests(unittest.TestCase):
    def test_accepts_odd_numbers_in_range(self):
        self.assertEqual((5, 41), parse_size(" 5 ", "41"))

    def test_rejects_bad_input(self):
        for rows, cols in [("abc", "11"), ("", "11"), ("4", "11"),
                           ("11", "43"), ("3", "11"), ("11", "10"),
                           ("7.5", "11")]:
            with self.subTest(rows=rows, cols=cols):
                with self.assertRaises(MazeError):
                    parse_size(rows, cols)


if __name__ == "__main__":
    unittest.main()
