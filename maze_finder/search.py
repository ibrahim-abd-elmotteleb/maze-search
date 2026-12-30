"""The AI agent: BFS, DFS, UCS, Greedy Best-First and A* search.

All five share one graph-search loop. The only difference between them is
which node the *frontier* hands out next:

* BFS    - the oldest node (queue)
* DFS    - the newest node (stack)
* UCS    - the smallest path cost g(n)
* Greedy - the smallest heuristic h(n)
* A*     - the smallest g(n) + h(n)
"""

import heapq
import itertools
import time
from collections import deque
from dataclasses import dataclass


def manhattan(a, b):
    """Heuristic h(n): grid distance when moving in four directions."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


@dataclass(frozen=True)
class Node:
    state: tuple
    parent: "Node | None" = None
    action: str = ""
    g: int = 0


@dataclass
class SearchResult:
    algorithm: str
    found: bool
    path: list
    actions: list
    cost: int
    explored: list  # states in the order they were expanded
    time_ms: float

    @property
    def nodes_expanded(self):
        return len(self.explored)


class QueueFrontier:
    """First in, first out."""

    def __init__(self):
        self.items = deque()

    def push(self, node):
        self.items.append(node)

    def pop(self):
        return self.items.popleft()

    def __len__(self):
        return len(self.items)


class StackFrontier(QueueFrontier):
    """Last in, first out."""

    def pop(self):
        return self.items.pop()


class PriorityFrontier:
    """Lowest priority first. Ties go to the smaller h, then the older node."""

    def __init__(self, priority, heuristic):
        self.priority = priority
        self.heuristic = heuristic
        self.heap = []
        self.order = itertools.count()

    def push(self, node):
        entry = (self.priority(node), self.heuristic(node), next(self.order))
        heapq.heappush(self.heap, (*entry, node))

    def pop(self):
        return heapq.heappop(self.heap)[-1]

    def __len__(self):
        return len(self.heap)


# name -> function(h) that builds an empty frontier
ALGORITHMS = {
    "BFS": lambda h: QueueFrontier(),
    "DFS": lambda h: StackFrontier(),
    "UCS": lambda h: PriorityFrontier(lambda n: n.g, lambda n: 0),
    "Greedy": lambda h: PriorityFrontier(h, h),
    "A*": lambda h: PriorityFrontier(lambda n: n.g + h(n), h),
}


def search(maze, algorithm):
    """Run one algorithm from the maze start to its goal."""
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    started = time.perf_counter()
    frontier = ALGORITHMS[algorithm](
        lambda node: manhattan(node.state, maze.goal)
    )
    frontier.push(Node(maze.start))
    explored = []
    closed = set()
    goal_node = None

    while frontier:
        node = frontier.pop()
        if node.state in closed:
            continue  # a stale copy of an already expanded state
        closed.add(node.state)
        explored.append(node.state)
        if node.state == maze.goal:
            goal_node = node
            break
        successors = maze.neighbors(node.state)
        if algorithm == "DFS":
            successors.reverse()  # so the first action is popped first
        for action, state in successors:
            if state not in closed:
                cost = node.g + maze.step_cost(state)
                frontier.push(Node(state, node, action, cost))

    path, actions = _rebuild(goal_node)
    return SearchResult(
        algorithm=algorithm,
        found=goal_node is not None,
        path=path,
        actions=actions,
        cost=goal_node.g if goal_node else 0,
        explored=explored,
        time_ms=(time.perf_counter() - started) * 1000,
    )


def _rebuild(node):
    """Follow parent links back to the start."""
    path, actions = [], []
    while node:
        path.append(node.state)
        if node.parent:
            actions.append(node.action)
        node = node.parent
    return path[::-1], actions[::-1]
