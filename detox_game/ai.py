"""Intelligence artificielle heuristique.

L'IA n'utilise ni apprentissage automatique ni triche : elle énumère les coups
possibles, simule leur résultat sur une copie du plateau et attribue une note.
Cette approche est particulièrement adaptée à un cours sur les heuristiques.
"""

from __future__ import annotations

from dataclasses import dataclass
import random

from .core import Board, Pair
from .player import LockOutcome, PlayerState


@dataclass(frozen=True)
class PlannedMove:
    orientation: int
    x: int
    value: float


def _evaluate(board: Board, cleared: int, chains: int, score: int) -> float:
    """Fonction d'évaluation : plus la valeur est grande, meilleur est le coup."""

    heights = board.column_heights()
    bumpiness = sum(abs(a - b) for a, b in zip(heights, heights[1:]))
    danger = sum(max(0, height - 8) ** 2 for height in heights)
    return (
        score * 2.0
        + cleared * 34.0
        + chains * chains * 180.0
        + board.neighbor_pairs() * 8.0
        - sum(heights) * 4.0
        - max(heights, default=0) * 13.0
        - bumpiness * 5.0
        - board.hole_count() * 42.0
        - danger * 15.0
    )


def enumerate_moves(board: Board, pair: Pair) -> list[PlannedMove]:
    """Simule toutes les orientations et colonnes légalement accessibles."""

    moves: list[PlannedMove] = []
    for orientation in range(4):
        for x in range(board.width):
            candidate = Pair(
                x=x,
                y=1,
                pivot_kind=pair.pivot_kind,
                satellite_kind=pair.satellite_kind,
                orientation=orientation,
            )
            landed = board.landing_pair(candidate)
            if landed is None:
                continue
            simulation = board.clone()
            if not simulation.lock_pair(landed):
                continue
            result = simulation.resolve()
            moves.append(
                PlannedMove(
                    orientation,
                    x,
                    _evaluate(
                        simulation,
                        result.cleared,
                        result.chains,
                        result.score,
                    ),
                )
            )
    return sorted(moves, key=lambda move: move.value, reverse=True)


def choose_move(
    board: Board,
    pair: Pair,
    mistake_rate: float,
    rng: random.Random,
) -> PlannedMove | None:
    """Choisit un coup ; les niveaux faciles piochent parfois parmi les suivants."""

    moves = enumerate_moves(board, pair)
    if not moves:
        return None
    if rng.random() < mistake_rate:
        # On reste dans les coups plausibles : l'adversaire paraît imparfait,
        # mais ne pose pas volontairement n'importe où.
        index = rng.randrange(min(6, len(moves)))
        return moves[index]
    return moves[0]


class AIController:
    """Transforme un coup planifié en rotations et déplacements visibles."""

    def __init__(
        self,
        player: PlayerState,
        think_delay: float,
        mistake_rate: float,
        rng: random.Random,
    ) -> None:
        self.player = player
        self.think_delay = think_delay
        self.mistake_rate = mistake_rate
        self.rng = rng
        self.elapsed = 0.0
        self.action_timer = 0.0
        self.planned_piece_number = -1
        self.plan: PlannedMove | None = None

    def update(self, dt: float) -> LockOutcome | None:
        active = self.player.active
        if active is None or self.player.game_over:
            self.planned_piece_number = -1
            self.plan = None
            self.elapsed = 0.0
            return None

        if self.player.piece_number != self.planned_piece_number:
            self.planned_piece_number = self.player.piece_number
            self.plan = choose_move(
                self.player.board,
                active,
                self.mistake_rate,
                self.rng,
            )
            self.elapsed = 0.0
            self.action_timer = 0.0

        self.elapsed += dt
        if self.elapsed < self.think_delay or self.plan is None:
            return None

        self.action_timer += dt
        if self.action_timer < 0.055:
            return None
        self.action_timer = 0.0

        assert self.player.active is not None
        current = self.player.active
        if current.orientation != self.plan.orientation:
            self.player.try_rotate(1)
            return None
        if current.x < self.plan.x:
            self.player.try_move(1, 0)
            return None
        if current.x > self.plan.x:
            self.player.try_move(-1, 0)
            return None
        return self.player.hard_drop()
