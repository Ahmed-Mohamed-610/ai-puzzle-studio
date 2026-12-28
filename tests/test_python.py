import unittest
from python.puzzle_solver import GOAL, ORIGINAL, CLASSIC, PEERS, get_neighbors, solve_puzzle, solve_sudoku


class TestPythonReference(unittest.TestCase):
    def test_original_optimal_path(self):
        for method in ("bfs", "astar"):
            result = solve_puzzle(ORIGINAL, method)
            self.assertEqual(result["status"], "solved")
            self.assertEqual(result["moves"], 3)
            self.assertEqual(result["path"][-1], GOAL)
            for a, b in zip(result["path"], result["path"][1:]):
                self.assertIn(b, get_neighbors(a))

    def test_invalid_and_unsolvable(self):
        with self.assertRaises(ValueError):
            solve_puzzle([0, 1])
        self.assertEqual(solve_puzzle((0, 2, 1, 3, 4, 5, 6, 7, 8))["expanded"], 0)
        self.assertEqual(solve_puzzle(ORIGINAL, "dfs", depth_limit=1)["status"], "limit")

    def test_sudoku_preserves_givens_and_constraints(self):
        board = list(map(int, CLASSIC))
        result = solve_sudoku(board)
        self.assertEqual(result["status"], "solved")
        solution = result["solution"]
        for i, value in enumerate(solution):
            self.assertIn(value, range(1, 10))
            self.assertTrue(all(solution[j] != value for j in PEERS[i]))
            if board[i]:
                self.assertEqual(board[i], value)
        self.assertEqual("".join(map(str, board)), CLASSIC)

    def test_sudoku_rejects_conflicts_and_has_limits(self):
        with self.assertRaises(ValueError):
            solve_sudoku([1] * 81)
        self.assertEqual(solve_sudoku([0] * 81, max_branches=1)["status"], "limit")

    def test_sudoku_uniqueness_and_cap(self):
        classic = solve_sudoku(list(map(int, CLASSIC)), check_uniqueness=True)
        self.assertEqual(classic["uniqueness"], "unique")
        empty = [0] * 81
        first = solve_sudoku(empty)
        multiple = solve_sudoku(empty, check_uniqueness=True)
        self.assertEqual(multiple["uniqueness"], "multiple")
        self.assertEqual(multiple["solutions_found"], 2)
        capped = solve_sudoku(empty, max_branches=first["branches"], check_uniqueness=True)
        self.assertEqual(capped["status"], "solved")
        self.assertEqual(capped["uniqueness"], "unknown")
        self.assertEqual(capped["solutions_found"], 1)

    def test_strict_search_limits(self):
        with self.assertRaises(ValueError):
            solve_puzzle(ORIGINAL, depth_limit=2.5)
        with self.assertRaises(ValueError):
            solve_sudoku([0] * 81, check_uniqueness="yes")


if __name__ == "__main__":
    unittest.main()
