# Maze search

Compare five search algorithms on the same maze: BFS, DFS, uniform-cost search (UCS), greedy
best-first and A*. Watch each one explore, then compare its steps, path cost, expanded cells and
time.

![The maze window with a solved maze and a results table for the five algorithms](docs/screenshot.png)

## Run it

You need Python 3.10 or newer with Tkinter, which the standard Windows and macOS installers include.
There is nothing else to install.

```bash
git clone https://github.com/ibrahim-abd-elmotteleb/maze-search.git
cd maze-search
python main.py
```

Press **Solve** to watch one algorithm, or **Compare all** to fill the table. You can also draw walls
and mud, move the start and goal, or walk the maze yourself with the arrow keys.

## How it works

A road cell costs 1 and a mud cell costs 5, so the shortest path is not always the cheapest. All five
algorithms share one search loop and differ only in which cell they expand next:

| Algorithm | Expands next | Cheapest path guaranteed? |
| --- | --- | --- |
| BFS | The oldest cell | No, only the fewest steps |
| DFS | The newest cell | No |
| UCS | The lowest cost so far | Yes |
| Greedy | The closest to the goal by grid distance | No |
| A* | The lowest cost so far plus grid distance | Yes |

The maze rules are in `maze_finder/maze.py`, the algorithms in `maze_finder/search.py` and the window
in `maze_finder/gui.py`.

## Test it

```bash
python -m unittest discover -s tests
```
