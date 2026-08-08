"""Tests unitaires conçus pour être lisibles par des élèves de NSI."""

import random
import unittest

from detox_game.ai import enumerate_moves
from detox_game.config import DATA, ENERGY, GARBAGE
from detox_game.core import Board, Pair


class PairTests(unittest.TestCase):
    def test_four_rotations_return_to_start(self) -> None:
        pair = Pair(2, 3, DATA, ENERGY)
        original_cells = pair.cells()
        for _ in range(4):
            pair = pair.rotated(1)
        self.assertEqual(pair.cells(), original_cells)

    def test_wall_blocks_horizontal_pair(self) -> None:
        board = Board()
        pair = Pair(0, 2, DATA, ENERGY, orientation=3)
        self.assertFalse(board.can_place(pair))


class BoardTests(unittest.TestCase):
    def test_gravity_compacts_each_column(self) -> None:
        board = Board(width=3, height=5)
        board.grid[0][0] = DATA
        board.grid[2][0] = ENERGY
        board.grid[1][2] = DATA

        board.apply_gravity()

        self.assertEqual(board.grid[4][0], ENERGY)
        self.assertEqual(board.grid[3][0], DATA)
        self.assertEqual(board.grid[4][2], DATA)
        self.assertEqual(board.hole_count(), 0)

    def test_group_of_four_is_removed(self) -> None:
        board = Board(width=4, height=5)
        for x in range(4):
            board.grid[4][x] = DATA

        result = board.resolve()

        self.assertEqual(result.cleared, 4)
        self.assertEqual(result.chains, 1)
        self.assertEqual(result.attack, 1)
        self.assertTrue(all(value == 0 for value in board.values()))

    def test_diagonal_cells_do_not_form_a_group(self) -> None:
        board = Board(width=4, height=4)
        for index in range(4):
            board.grid[index][index] = DATA
        self.assertEqual(board.removable_cells(), set())

    def test_adjacent_garbage_is_removed(self) -> None:
        board = Board(width=5, height=4)
        for x in range(4):
            board.grid[3][x] = ENERGY
        board.grid[2][2] = GARBAGE

        result = board.resolve()

        self.assertEqual(result.cleared, 4)
        self.assertEqual(result.garbage_cleared, 1)
        self.assertEqual(board.grid[3][2], 0)

    def test_garbage_overflow_sets_game_over(self) -> None:
        board = Board(width=2, height=2)
        remaining = board.add_garbage(5, random.Random(0))
        self.assertEqual(remaining, 1)
        self.assertTrue(board.game_over)


class AITests(unittest.TestCase):
    def test_ai_proposes_only_legal_landings(self) -> None:
        board = Board()
        pair = Pair(2, 1, DATA, ENERGY)
        moves = enumerate_moves(board, pair)
        self.assertGreater(len(moves), 0)
        for move in moves:
            candidate = Pair(move.x, 1, DATA, ENERGY, move.orientation)
            self.assertIsNotNone(board.landing_pair(candidate))


if __name__ == "__main__":
    unittest.main()

