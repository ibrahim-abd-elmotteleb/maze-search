"""Tests for the AI search logic (maze_finder/search.py)."""

import unittest

from maze_finder.maze import Maze, generate_maze
from maze_finder.search import ALGORITHMS, manhattan, search

# The short route crosses mud; the long route stays on the road.
MUDDY = [
    "S~~~G",
    ".###.",
    ".....",
]

NO_PATH = [
    "S.#..",
    "..#..",
    "..#.G",
]


class SearchTests(unittest.TestCase):
    def test_five_algorithms_are_available(self):
        self.assertEqual(
            ["BFS", "DFS", "UCS", "Greedy", "A*"], list(ALGORITHMS)
        )

    def test_every_algorithm_returns_a_legal_path(self):
        maze = generate_maze(15, 15, seed=7)
        for name in ALGORITHMS:
            with self.subTest(name=name):
                result = search(maze, name)
                self.assertTrue(result.found)
                self.assertEqual(maze.start, result.path[0])
                self.assertEqual(maze.goal, result.path[-1])
                for here, there in zip(result.path, result.path[1:]):
                    self.assertIn(there, [p for _, p in maze.neighbors(here)])
                self.assertEqual(
                    sum(maze.step_cost(p) for p in result.path[1:]),
                    result.cost,
                )
                self.assertEqual(len(result.path) - 1, len(result.actions))

    def test_bfs_finds_fewest_steps_even_through_mud(self):
        result = search(Maze.from_text(MUDDY), "BFS")
        self.assertEqual(["Right"] * 4, result.actions)
        self.assertEqual(16, result.cost)

    def test_ucs_and_a_star_find_the_cheapest_path(self):
        maze = Maze.from_text(MUDDY)
        for name in ("UCS", "A*"):
            with self.subTest(name=name):
                result = search(maze, name)
                self.assertEqual(8, result.cost)
                self.assertEqual(8, len(result.actions))

    def test_a_star_is_optimal_and_no_wider_than_ucs(self):
        for seed in range(30):
            maze = generate_maze(21, 21, seed=seed)
            ucs, a_star = search(maze, "UCS"), search(maze, "A*")
            with self.subTest(seed=seed):
                self.assertEqual(ucs.cost, a_star.cost)
                self.assertLessEqual(
                    a_star.nodes_expanded, ucs.nodes_expanded
                )

    def test_unreachable_goal_is_reported(self):
        maze = Maze.from_text(NO_PATH)
        for name in ALGORITHMS:
            with self.subTest(name=name):
                result = search(maze, name)
                self.assertFalse(result.found)
                self.assertEqual([], result.path)
                self.assertEqual(0, result.cost)
                self.assertEqual(6, result.nodes_expanded)

    def test_no_state_is_expanded_twice(self):
        maze = generate_maze(15, 15, loop_chance=0.4, seed=5)
        for name in ALGORITHMS:
            with self.subTest(name=name):
                explored = search(maze, name).explored
                self.assertEqual(len(explored), len(set(explored)))

    def test_dfs_goes_deep_in_neighbor_order(self):
        open_room = Maze.from_text(["S..", "...", "..G"])
        self.assertEqual(
            ["Right", "Right", "Down", "Down"],
            search(open_room, "DFS").actions,
        )

    def test_manhattan_distance(self):
        self.assertEqual(7, manhattan((1, 2), (4, 6)))

    def test_unknown_algorithm_is_rejected(self):
        with self.assertRaises(ValueError):
            search(Maze.from_text(MUDDY), "Magic")


if __name__ == "__main__":
    unittest.main()
