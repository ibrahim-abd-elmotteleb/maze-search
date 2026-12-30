"""Tests that drive the real Tkinter window (maze_finder/gui.py)."""

import tkinter as tk
import unittest

from maze_finder.gui import MazeApp
from maze_finder.maze import MUD, WALL, Maze

LAYOUT = [
    "S.#..",
    ".....",
    "#...G",
]


class GuiTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = MazeApp(self.root)
        self.app.load_maze(Maze.from_text(LAYOUT))

    def tearDown(self):
        self.app.stop_animation()
        self.root.destroy()

    def message(self):
        return self.app.message.get()

    def finish_animation(self):
        while self.app.running:
            self.app.step()

    def test_illegal_move_shows_a_clear_message(self):
        self.app.move_player("Up")
        self.assertIn("outside", self.message())
        self.assertEqual((0, 0), self.app.walker.position)

    def test_player_reaching_the_goal_sees_the_result(self):
        for action in ("Down", "Right", "Right", "Right", "Right", "Down"):
            self.app.move_player(action)
        self.assertIn("reached the goal", self.message())
        self.assertIn("cost 6", self.message())

    def test_solve_animates_then_shows_the_solution(self):
        self.app.algorithm.set("A*")
        self.app.solve()
        self.assertTrue(self.app.running)
        self.finish_animation()
        self.assertIn("A* found a path", self.message())
        self.assertEqual(1, len(self.app.table.get_children()))

    def test_no_path_is_reported(self):
        self.app.load_maze(Maze.from_text(["S.#..", "..#..", "..#.G"]))
        self.app.solve()
        self.finish_animation()
        self.assertIn("no path", self.message())

    def test_compare_fills_one_row_per_algorithm(self):
        self.app.compare_all()
        self.assertEqual(5, len(self.app.table.get_children()))
        self.app.compare_all()
        self.assertEqual(5, len(self.app.table.get_children()))

    def test_editing_places_walls_and_mud(self):
        self.app.tool.set("wall")
        self.app.apply_tool((1, 1))
        self.assertEqual(WALL, self.app.maze.cell((1, 1)))
        self.app.tool.set("mud")
        self.app.apply_tool((1, 2))
        self.assertEqual(MUD, self.app.maze.cell((1, 2)))

    def test_illegal_edit_shows_a_message(self):
        self.app.tool.set("wall")
        self.app.apply_tool(self.app.maze.goal)
        self.assertIn("goal", self.message())

    def test_editing_clears_old_results(self):
        self.app.compare_all()
        self.app.tool.set("wall")
        self.app.apply_tool((1, 1))
        self.assertEqual(0, len(self.app.table.get_children()))
        self.assertIsNone(self.app.result)

    def test_move_tool_only_accepts_adjacent_cells(self):
        self.app.tool.set("move")
        self.app.apply_tool((2, 3))
        self.assertIn("next to", self.message())
        self.app.apply_tool((0, 1))
        self.assertEqual((0, 1), self.app.walker.position)

    def test_keys_move_the_player_after_choosing_an_algorithm(self):
        self.root.deiconify()
        self.root.update()
        self.app.algorithm_box.focus_force()
        self.app.algorithm_box.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.root.focus_get().event_generate("<Key>", keysym="Right")
        self.root.update()
        self.assertEqual((0, 1), self.app.walker.position)

    def test_mud_stays_marked_after_solving(self):
        self.app.load_maze(Maze.from_text(["S~~~G"]))
        self.app.solve()
        self.finish_animation()
        canvas = self.app.canvas
        marks = [
            item for item in canvas.find_all()
            if canvas.type(item) == "text"
            and canvas.itemcget(item, "text") == "~"
        ]
        self.assertEqual(3, len(marks))

    def test_bad_size_is_rejected_and_maze_is_kept(self):
        self.app.rows_text.set("ten")
        self.app.new_maze()
        self.assertIn("whole numbers", self.message())
        self.assertEqual(3, self.app.maze.rows)

    def test_new_maze_uses_the_typed_size(self):
        self.app.rows_text.set("9")
        self.app.cols_text.set("13")
        self.app.new_maze()
        self.assertEqual((9, 13), (self.app.maze.rows, self.app.maze.cols))


if __name__ == "__main__":
    unittest.main()
