"""Orchestration d'un duel entre deux plateaux."""

from __future__ import annotations

import random

from .ai import AIController
from .config import Opponent
from .player import LockOutcome, PlayerState


class Match:
    """Un duel local ou un combat de campagne."""

    def __init__(
        self,
        *,
        opponent: Opponent | None = None,
        seed: int | None = None,
    ) -> None:
        master_rng = random.Random(seed)
        self.opponent = opponent
        self.mode = "campaign" if opponent is not None else "local"
        self.left = PlayerState("Éco-héros", random.Random(master_rng.randrange(10**9)))
        self.right = PlayerState(
            opponent.name if opponent else "Joueur 2",
            random.Random(master_rng.randrange(10**9)),
            is_ai=opponent is not None,
        )
        self.ai = (
            AIController(
                self.right,
                opponent.think_delay,
                opponent.mistake_rate,
                random.Random(master_rng.randrange(10**9)),
            )
            if opponent
            else None
        )
        self.finished = False
        self.winner: str | None = None
        self.elapsed = 0.0
        self.left.spawn()
        self.right.spawn()

    def _cancel_previous(self, player: PlayerState, attack: int) -> int:
        """Une attaque commence par neutraliser les déchets déjà en attente."""

        cancelled = min(player.pending_garbage, attack)
        player.pending_garbage -= cancelled
        return attack - cancelled

    def process_outcomes(
        self,
        left_outcome: LockOutcome | None,
        right_outcome: LockOutcome | None,
    ) -> None:
        """Compense les attaques simultanées, livre les déchets puis relance."""

        left_attack = self._cancel_previous(
            self.left,
            left_outcome.attack if left_outcome else 0,
        )
        right_attack = self._cancel_previous(
            self.right,
            right_outcome.attack if right_outcome else 0,
        )

        mutual = min(left_attack, right_attack)
        left_attack -= mutual
        right_attack -= mutual
        self.right.pending_garbage += left_attack
        self.left.pending_garbage += right_attack

        if left_outcome is not None and self.left.active is None:
            self.left.spawn()
        if right_outcome is not None and self.right.active is None:
            self.right.spawn()
        self._check_winner()

    def command(self, side: str, action: str) -> None:
        """Exécute une commande discrète provenant du clavier."""

        if self.finished:
            return
        player = self.left if side == "left" else self.right
        if player.is_ai:
            return

        outcome: LockOutcome | None = None
        if action == "left":
            player.try_move(-1, 0)
        elif action == "right":
            player.try_move(1, 0)
        elif action == "rotate_ccw":
            player.try_rotate(-1)
        elif action == "rotate_cw":
            player.try_rotate(1)
        elif action == "drop":
            outcome = player.hard_drop()

        if side == "left":
            self.process_outcomes(outcome, None)
        else:
            self.process_outcomes(None, outcome)

    def update(self, dt: float, soft_left: bool, soft_right: bool) -> None:
        if self.finished:
            return
        self.elapsed += dt

        left_outcome = self.left.update(dt, soft_left)
        right_outcome = self.right.update(dt, soft_right and not self.right.is_ai)
        if self.ai is not None and right_outcome is None:
            right_outcome = self.ai.update(dt)

        if left_outcome is not None or right_outcome is not None:
            self.process_outcomes(left_outcome, right_outcome)
        else:
            self._check_winner()

    def _check_winner(self) -> None:
        left_lost = self.left.game_over
        right_lost = self.right.game_over
        if not left_lost and not right_lost:
            return
        self.finished = True
        if left_lost and right_lost:
            self.winner = "draw"
        elif right_lost:
            self.winner = "left"
        else:
            self.winner = "right"

