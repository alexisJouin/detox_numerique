"""Tests unitaires conçus pour être lisibles par des élèves de NSI."""

import random
import unittest

from detox_game.ai import enumerate_moves
from detox_game.config import DATA, ENERGY, GARBAGE
from detox_game.core import Board, Pair, ResolveResult
from detox_game.match import Match
from detox_game.player import LockOutcome, PlayerState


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

    def test_gravity_reports_moves_for_animation(self) -> None:
        board = Board(width=2, height=5)
        board.grid[1][0] = DATA
        moves = board.gravity_moves()
        self.assertEqual(len(moves), 1)
        self.assertEqual((moves[0].from_y, moves[0].to_y), (1, 4))
        self.assertEqual(board.grid[4][0], DATA)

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

    def test_connection_masks_cover_directions(self) -> None:
        board = Board(width=5, height=5)
        center = (2, 2)
        for x, y in (center, (2, 1), (3, 2), (2, 3), (1, 2)):
            board.grid[y][x] = DATA

        self.assertEqual(board.connection_mask(2, 2), 15)
        self.assertEqual(board.connection_mask(2, 1), 4)
        self.assertEqual(board.connection_mask(3, 2), 8)
        self.assertEqual(board.connection_mask(2, 3), 1)
        self.assertEqual(board.connection_mask(1, 2), 2)

    def test_different_colors_do_not_connect(self) -> None:
        board = Board(width=2, height=1)
        board.grid[0] = [DATA, ENERGY]
        self.assertEqual(board.connection_mask(0, 0), 0)
        self.assertEqual(board.connection_mask(1, 0), 0)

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


class AnimationStateTests(unittest.TestCase):
    def test_player_resolves_explosion_then_fall_over_time(self) -> None:
        player = PlayerState("Test", random.Random(0))
        for x in range(3):
            player.board.grid[11][x] = DATA
        player.active = Pair(3, 11, DATA, ENERGY, orientation=0)

        self.assertIsNone(player.hard_drop())
        self.assertEqual(player.resolution_phase, "exploding")

        self.assertIsNone(player.update(0.7))
        self.assertEqual(player.resolution_phase, "falling")
        outcome = player.update(0.7)

        self.assertIsNotNone(outcome)
        assert outcome is not None
        self.assertEqual(outcome.result.cleared, 4)
        self.assertEqual(outcome.result.chains, 1)
        self.assertEqual(player.board.grid[11][3], ENERGY)

    def test_garbage_is_delivered_after_flight(self) -> None:
        match = Match(seed=3)
        attack = LockOutcome(ResolveResult(attack=3))
        match.process_outcomes(attack, None)
        self.assertEqual(match.right.pending_garbage, 0)
        self.assertEqual(match.incoming_garbage("right"), 3)

        match.update(1.0, False, False)

        self.assertEqual(match.incoming_garbage("right"), 0)
        self.assertEqual(match.right.pending_garbage, 3)

    def test_pending_garbage_falls_before_next_pair(self) -> None:
        player = PlayerState("Test", random.Random(1))
        player.pending_garbage = 4

        self.assertTrue(player.spawn())
        self.assertIsNone(player.active)
        self.assertEqual(player.resolution_phase, "falling")
        self.assertEqual(len(player.fall_moves), 4)

        outcome = player.update(1.0)
        self.assertIsNotNone(outcome)


if __name__ == "__main__":
    unittest.main()
