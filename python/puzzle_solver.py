"""Headless Python reference for Ahmed Khater's 8-puzzle / Sudoku coursework.

This fixes the original string/int heuristic mismatch and forward-checking
mutation. No GUI or third-party dependencies are required.
"""
from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
import json
from time import perf_counter

GOAL = tuple(range(9))
ORIGINAL = (1, 2, 5, 3, 4, 0, 6, 7, 8)
CLASSIC = "530070000600195000098000060800060003400803001700020006060000280000419005000080079"


def get_neighbors(state):
    z = state.index(0)
    r, c = divmod(z, 3)
    for ok, j in ((r > 0, z - 3), (r < 2, z + 3), (c > 0, z - 1), (c < 2, z + 1)):
        if ok:
            nxt = list(state)
            nxt[z], nxt[j] = nxt[j], nxt[z]
            yield tuple(nxt)


def manhattan(state):
    return sum(abs(i // 3 - v // 3) + abs(i % 3 - v % 3) for i, v in enumerate(state) if v)


def is_solvable(state):
    numbers = [v for v in state if v]
    return sum(v > w for i, v in enumerate(numbers) for w in numbers[i + 1:]) % 2 == 0


@dataclass(frozen=True)
class Node:
    state: tuple
    depth: int
    parent: Node | None = None


def reconstruct_path(node):
    path = []
    while node:
        path.append(node.state)
        node = node.parent
    return path[::-1]


def solve_puzzle(state, method="astar", depth_limit=18, max_expanded=181440):
    state = tuple(state)
    if len(state) != 9 or any(type(v) is not int for v in state) or set(state) != set(GOAL):
        raise ValueError("Use the digits 0–8 exactly once.")
    if (method not in {"bfs", "dfs", "astar"} or type(depth_limit) is not int
            or type(max_expanded) is not int or depth_limit < 0 or max_expanded < 1):
        raise ValueError("Invalid search method or limit.")
    begin = perf_counter()
    expanded = 0
    peak = 1

    def result(status, path=None):
        return {"status": status, "method": method, "path": path or [],
                "moves": len(path) - 1 if path else None, "expanded": expanded,
                "frontier_peak": peak, "elapsed_ms": (perf_counter() - begin) * 1000}

    if not is_solvable(state):
        peak = 0
        return result("unsolvable")
    root = Node(state, 0)
    serial = count()
    frontier = deque([root]) if method != "astar" else [(manhattan(state), next(serial), root)]
    seen = {state: 0}
    cutoff = False
    while frontier:
        node = heappop(frontier)[2] if method == "astar" else frontier.popleft() if method == "bfs" else frontier.pop()
        if seen[node.state] != node.depth:
            continue
        if expanded >= max_expanded:
            return result("limit")
        expanded += 1
        if node.state == GOAL:
            return result("solved", reconstruct_path(node))
        if method == "dfs" and node.depth >= depth_limit:
            cutoff = True
            continue
        adjacent = list(get_neighbors(node.state))
        if method == "dfs":
            adjacent.reverse()
        for nxt in adjacent:
            g = node.depth + 1
            if g >= seen.get(nxt, float("inf")):
                continue
            seen[nxt] = g
            child = Node(nxt, g, node)
            if method == "astar":
                heappush(frontier, (g + manhattan(nxt), next(serial), child))
            else:
                frontier.append(child)
        peak = max(peak, len(frontier))
    return result("limit" if cutoff else "unsolvable")


# Sudoku CSP: binary inequality arcs between row, column and box peers.
PEERS = [tuple(j for j in range(81) if i != j and
               (i // 9 == j // 9 or i % 9 == j % 9 or
                (i // 27, i % 9 // 3) == (j // 27, j % 9 // 3)))
         for i in range(81)]


def solve_sudoku(board, max_branches=100000, check_uniqueness=False):
    board = tuple(board)
    if len(board) != 81 or any(type(v) is not int or not 0 <= v <= 9 for v in board):
        raise ValueError("Sudoku uses exactly 81 digits from 0 through 9.")
    if any(v and any(board[j] == v for j in PEERS[i]) for i, v in enumerate(board)):
        raise ValueError("Conflicting Sudoku givens.")
    if type(max_branches) is not int or max_branches < 1 or type(check_uniqueness) is not bool:
        raise ValueError("Branch limit must be a positive integer and uniqueness must be boolean.")
    begin = perf_counter()
    checks = pruned = branches = backtracks = 0
    limit = False
    solutions = 0
    solution = None
    domains = [{v} if v else set(range(1, 10)) for v in board]

    def ac3(dom, queue):
        nonlocal checks, pruned
        while queue:
            i, j = queue.popleft()
            checks += 1
            if len(dom[j]) == 1:
                v = next(iter(dom[j]))
                if v in dom[i]:
                    dom[i].remove(v)
                    pruned += 1
                    if not dom[i]:
                        return False
                    queue.extend((k, i) for k in PEERS[i] if k != j)
        return True

    def search(dom):
        nonlocal branches, backtracks, limit, solutions, solution
        if not all(dom):
            return
        undecided = [i for i, values in enumerate(dom) if len(values) > 1]
        if not undecided:
            solutions += 1
            if solution is None:
                solution = [next(iter(values)) for values in dom]
            return
        i = min(undecided, key=lambda k: len(dom[k]))
        for v in sorted(dom[i]):
            if branches >= max_branches:
                limit = True
                return
            branches += 1
            copy = [d.copy() for d in dom]
            copy[i] = {v}
            before = solutions
            if ac3(copy, deque((k, i) for k in PEERS[i])):
                search(copy)
            if solutions == before:
                backtracks += 1
            if limit or solutions >= (2 if check_uniqueness else 1):
                return

    valid = ac3(domains, deque((i, j) for i, peers in enumerate(PEERS) for j in peers))
    if valid:
        search(domains)
    uniqueness = ("not-checked" if not check_uniqueness else "multiple" if solutions >= 2
                  else "unknown" if limit else "unique" if solutions == 1 else "none")
    return {"status": "solved" if solution else "limit" if limit else "unsolvable",
            "solution": solution, "arc_checks": checks, "pruned": pruned,
            "branches": branches, "backtracks": backtracks, "solutions_found": solutions,
            "uniqueness": uniqueness, "elapsed_ms": (perf_counter() - begin) * 1000}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    puzzle = sub.add_parser("puzzle")
    puzzle.add_argument("--board", default="125340678")
    puzzle.add_argument("--method", choices=["astar", "bfs", "dfs"], default="astar")
    sudoku = sub.add_parser("sudoku")
    sudoku.add_argument("--board", default=CLASSIC)
    sudoku.add_argument("--check-uniqueness", action="store_true")
    args = parser.parse_args()
    try:
        digits = tuple(map(int, args.board.replace(".", "0")))
        output = solve_puzzle(digits, args.method) if args.mode == "puzzle" else solve_sudoku(digits, check_uniqueness=args.check_uniqueness)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
