"""Tkinter user interface. It only displays state and forwards user input."""

import tkinter as tk
from tkinter import ttk

from .maze import (
    ACTIONS, MUD, ROAD, WALL, MazeError, Walker, generate_maze, parse_size,
)
from .search import ALGORITHMS, search

CANVAS_SIZE = 620

COLORS = {
    ROAD: "#ffffff",
    WALL: "#2d3142",
    MUD: "#b08968",
    "start": "#2a9d8f",
    "goal": "#e63946",
    "explored": "#a8dadc",
    "path": "#ffca3a",
    "trail": "#cdb4db",
    "player": "#6a4c93",
}

TOOLS = [
    ("Move player", "move"),
    ("Draw wall", "wall"),
    ("Draw mud", "mud"),
    ("Erase", "road"),
    ("Set start", "start"),
    ("Set goal", "goal"),
]

CELL_TOOLS = {"wall": WALL, "mud": MUD, "road": ROAD}

KEYS = {
    "Up": "Up", "Right": "Right", "Down": "Down", "Left": "Left",
    "w": "Up", "d": "Right", "s": "Down", "a": "Left",
}

COLUMNS = [
    ("algorithm", "Algorithm", 70),
    ("steps", "Steps", 50),
    ("cost", "Cost", 50),
    ("expanded", "Expanded", 70),
    ("time", "Time (ms)", 70),
]


class MazeApp:
    def __init__(self, root):
        self.root = root
        root.title("Maze Finder - AI Search")
        root.resizable(False, False)

        self.algorithm = tk.StringVar(master=root, value="A*")
        self.tool = tk.StringVar(master=root, value="move")
        self.rows_text = tk.StringVar(master=root, value="21")
        self.cols_text = tk.StringVar(master=root, value="21")
        self.speed = tk.IntVar(master=root, value=60)
        self.message = tk.StringVar(master=root)

        self.result = None
        self.shown = 0  # how many explored cells are on screen
        self.running = False
        self._timer = None

        self._build_widgets()
        self.load_maze(generate_maze(21, 21))

    # ----- layout ---------------------------------------------------------

    def _build_widgets(self):
        self.canvas = tk.Canvas(
            self.root, width=CANVAS_SIZE, height=CANVAS_SIZE,
            background="#e9ecef", highlightthickness=0,
        )
        self.canvas.grid(row=0, column=0, padx=10, pady=10)
        self.canvas.bind("<Button-1>", self._on_mouse)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.root.bind("<Key>", self._on_key)

        panel = ttk.Frame(self.root)
        panel.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=10)

        self._build_maze_section(panel)
        self._build_tool_section(panel)
        self._build_solver_section(panel)
        self._build_result_section(panel)
        self._build_legend(panel)

        ttk.Label(
            self.root, textvariable=self.message, wraplength=950,
            padding=(10, 0, 10, 10), font=("Segoe UI", 11, "bold"),
        ).grid(row=1, column=0, columnspan=2, sticky="w")

    def _build_maze_section(self, panel):
        box = self._section(panel, "Maze")
        ttk.Label(box, text="Rows").grid(row=0, column=0)
        ttk.Entry(box, textvariable=self.rows_text, width=5).grid(
            row=0, column=1, padx=4)
        ttk.Label(box, text="Columns").grid(row=0, column=2)
        ttk.Entry(box, textvariable=self.cols_text, width=5).grid(
            row=0, column=3, padx=4)
        self._button(box, "New maze", self.new_maze).grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self._button(box, "Restart", self.reset).grid(
            row=1, column=2, columnspan=2, sticky="ew", pady=(4, 0))

    def _build_tool_section(self, panel):
        box = self._section(panel, "Mouse tool")
        for index, (label, value) in enumerate(TOOLS):
            ttk.Radiobutton(
                box, text=label, value=value, variable=self.tool,
                takefocus=False,
            ).grid(row=index // 3, column=index % 3, sticky="w", padx=4)

    def _build_solver_section(self, panel):
        box = self._section(panel, "AI solver")
        self.algorithm_box = ttk.Combobox(
            box, textvariable=self.algorithm, values=list(ALGORITHMS),
            state="readonly", width=10, takefocus=False,
        )
        self.algorithm_box.grid(row=0, column=0, padx=(0, 4))
        # Give the keyboard back to the maze, so the arrow keys move again.
        self.algorithm_box.bind(
            "<<ComboboxSelected>>", lambda _: self.canvas.focus_set())
        self._button(box, "Solve", self.solve).grid(row=0, column=1)
        self._button(box, "Step", self.single_step).grid(row=0, column=2)
        self._button(box, "Compare all", self.compare_all).grid(row=0, column=3)
        ttk.Label(box, text="Speed").grid(row=1, column=0, sticky="e")
        ttk.Scale(box, from_=1, to=100, variable=self.speed).grid(
            row=1, column=1, columnspan=3, sticky="ew", pady=(4, 0))

    def _build_result_section(self, panel):
        box = self._section(panel, "Results")
        self.table = ttk.Treeview(
            box, columns=[key for key, _, _ in COLUMNS], show="headings",
            height=len(ALGORITHMS), takefocus=False,
        )
        for key, title, width in COLUMNS:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, anchor="center")
        self.table.grid(row=0, column=0)

    def _build_legend(self, panel):
        box = self._section(panel, "Legend")
        entries = [
            ("Start", COLORS["start"]), ("Goal", COLORS["goal"]),
            ("Wall", COLORS[WALL]), ("Mud (cost 5)", COLORS[MUD]),
            ("Explored", COLORS["explored"]), ("Solution", COLORS["path"]),
            ("Your trail", COLORS["trail"]), ("You", COLORS["player"]),
        ]
        for index, (label, color) in enumerate(entries):
            row, column = divmod(index, 4)
            tk.Label(box, background=color, width=2, relief="solid",
                     borderwidth=1).grid(row=row, column=column * 2, pady=2)
            ttk.Label(box, text=label).grid(
                row=row, column=column * 2 + 1, sticky="w", padx=(2, 8))

    @staticmethod
    def _section(panel, title):
        box = ttk.LabelFrame(panel, text=title, padding=8)
        box.pack(fill="x", pady=(0, 6))
        return box

    @staticmethod
    def _button(parent, text, command):
        return ttk.Button(parent, text=text, command=command, takefocus=False)

    # ----- actions --------------------------------------------------------

    def load_maze(self, maze):
        self.maze = maze
        self.cell_size = CANVAS_SIZE // max(maze.rows, maze.cols)
        self.canvas.config(width=self.cell_size * maze.cols,
                           height=self.cell_size * maze.rows)
        self.reset()

    def new_maze(self):
        try:
            rows, cols = parse_size(self.rows_text.get(), self.cols_text.get())
        except MazeError as error:
            self.message.set(str(error))
            return
        self.load_maze(generate_maze(rows, cols))

    def reset(self):
        """Put the player back on the start and forget all results."""
        self._clear_search()
        self.table.delete(*self.table.get_children())
        self.walker = Walker(self.maze)
        self.draw()
        self.message.set(
            "Walk with the arrow keys / WASD, or press Solve to let the AI."
        )

    def move_player(self, action):
        self._clear_search()
        try:
            self.walker.move(action)
        except MazeError as error:
            self.message.set(str(error))
        else:
            self.message.set(self._player_status())
        self.draw()

    def apply_tool(self, position):
        """Use the selected mouse tool on one cell."""
        tool = self.tool.get()
        if tool == "move":
            self._move_towards(position)
            return
        try:
            if tool == "start":
                self.maze.set_start(position)
            elif tool == "goal":
                self.maze.set_goal(position)
            else:
                self.maze.set_cell(position, CELL_TOOLS[tool])
        except MazeError as error:
            self.message.set(str(error))
            return
        self.reset()
        self.message.set("Maze updated.")

    def solve(self):
        """Animate the selected algorithm."""
        self._start_search()
        self.running = True
        self._animate()

    def single_step(self):
        """Pause and reveal one more expanded state."""
        if self.result is None or self.shown >= len(self.result.explored):
            self._start_search()
        self.stop_animation()
        self.running = True
        self.step()

    def step(self):
        """Show the next expanded cell, then the answer after the last one."""
        explored = self.result.explored
        if self.shown < len(explored):
            self._paint(explored[self.shown], COLORS["explored"])
            self.shown += 1
        if self.shown < len(explored):
            self.message.set(
                f"{self.result.algorithm}: expanded {self.shown} cell(s)..."
            )
        else:
            self._finish_search()

    def compare_all(self):
        """Run every algorithm on the current maze and tabulate them."""
        self._clear_search()
        self.table.delete(*self.table.get_children())
        results = [search(self.maze, name) for name in ALGORITHMS]
        for result in results:
            self._add_row(result)
        self.draw()
        if results[0].found:
            cheapest = min(r.cost for r in results)
            winners = ", ".join(
                r.algorithm for r in results if r.cost == cheapest)
            self.message.set(f"Cheapest path costs {cheapest}: {winners}.")
        else:
            self.message.set("There is no path from the start to the goal.")

    def stop_animation(self):
        if self._timer is not None:
            self.root.after_cancel(self._timer)
            self._timer = None

    # ----- helpers --------------------------------------------------------

    def _start_search(self):
        self._clear_search()
        self.walker = Walker(self.maze)
        self.result = search(self.maze, self.algorithm.get())
        self.draw()

    def _animate(self):
        self.step()
        if self.running:
            delay = max(1, 101 - int(self.speed.get()))
            self._timer = self.root.after(delay, self._animate)

    def _finish_search(self):
        self.running = False
        self.stop_animation()
        result = self.result
        self._add_row(result)
        if not result.found:
            self.message.set(
                f"{result.algorithm}: there is no path to the goal "
                f"({result.nodes_expanded} cells expanded)."
            )
            return
        for position in result.path:
            self._paint(position, COLORS["path"])
        self.message.set(
            f"{result.algorithm} found a path: {len(result.actions)} steps, "
            f"cost {result.cost}, {result.nodes_expanded} cells expanded."
        )

    def _clear_search(self):
        self.stop_animation()
        self.running = False
        self.result = None
        self.shown = 0

    def _add_row(self, result):
        """Keep one table row per algorithm."""
        steps = len(result.actions) if result.found else "-"
        cost = result.cost if result.found else "-"
        values = (result.algorithm, steps, cost, result.nodes_expanded,
                  f"{result.time_ms:.2f}")
        if self.table.exists(result.algorithm):
            self.table.item(result.algorithm, values=values)
        else:
            self.table.insert("", "end", iid=result.algorithm, values=values)

    def _player_status(self):
        walker = self.walker
        if not walker.finished:
            return f"Moves: {walker.moves}   Cost: {walker.cost}"
        best = search(self.maze, "UCS").cost
        verdict = ("That is optimal!" if walker.cost == best
                   else f"The cheapest path costs {best}.")
        return (f"You reached the goal in {walker.moves} moves, "
                f"cost {walker.cost}. {verdict}")

    def _move_towards(self, position):
        """A click moves the player only onto a neighbouring cell."""
        row, col = self.walker.position
        offset = (position[0] - row, position[1] - col)
        for action, delta in ACTIONS.items():
            if delta == offset:
                self.move_player(action)
                return
        self.message.set("Click a cell next to the player.")

    # ----- input ----------------------------------------------------------

    def _on_key(self, event):
        if isinstance(event.widget, ttk.Entry):
            return  # the user is typing a size
        key = event.keysym if len(event.keysym) > 1 else event.keysym.lower()
        if key in KEYS:
            self.move_player(KEYS[key])

    def _cell_at(self, event):
        return event.y // self.cell_size, event.x // self.cell_size

    def _on_mouse(self, event):
        self.canvas.focus_set()  # leave the size boxes so keys move again
        self.apply_tool(self._cell_at(event))

    def _on_drag(self, event):
        """Dragging paints walls, mud or road."""
        position = self._cell_at(event)
        kind = CELL_TOOLS.get(self.tool.get())
        if (kind and self.maze.in_bounds(position)
                and self.maze.cell(position) != kind):
            self.apply_tool(position)

    # ----- drawing --------------------------------------------------------

    def draw(self):
        self.canvas.delete("all")
        self._cells = {}
        size = self.cell_size
        trail = set(self.walker.trail[:-1])
        for r in range(self.maze.rows):
            for c in range(self.maze.cols):
                color = COLORS[self.maze.grid[r][c]]
                if (r, c) in trail:
                    color = COLORS["trail"]
                self._cells[r, c] = self.canvas.create_rectangle(
                    c * size, r * size, (c + 1) * size, (r + 1) * size,
                    fill=color, outline="#ced4da",
                )
                if self.maze.grid[r][c] == MUD:
                    # Stays visible when the cell is recolored by a search.
                    self._write((r, c), "~", "#5c3d2e")
        self._mark(self.maze.start, COLORS["start"], "S")
        self._mark(self.maze.goal, COLORS["goal"], "G")
        row, col = self.walker.position
        gap = size // 5
        self.canvas.create_oval(
            col * size + gap, row * size + gap,
            (col + 1) * size - gap, (row + 1) * size - gap,
            fill=COLORS["player"], outline="white",
        )

    def _mark(self, position, color, letter):
        self.canvas.itemconfig(self._cells[position], fill=color)
        self._write(position, letter, "white")

    def _write(self, position, text, color):
        row, col = position
        size = self.cell_size
        self.canvas.create_text(
            col * size + size // 2, row * size + size // 2, text=text,
            fill=color, font=("Segoe UI", -max(8, size * 2 // 3), "bold"),
        )

    def _paint(self, position, color):
        """Recolor a cell, leaving the start and goal markers as they are."""
        if position not in (self.maze.start, self.maze.goal):
            self.canvas.itemconfig(self._cells[position], fill=color)


def run():
    root = tk.Tk()
    MazeApp(root)
    root.mainloop()
