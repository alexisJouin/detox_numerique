"""Orchestration d'un duel entre deux plateaux."""

from __future__ import annotations

from dataclasses import dataclass
import random

from .ai import AIController
from .config import GARBAGE_FLIGHT_DURATION, Opponent
from .player import LockOutcome, PlayerState


@dataclass
class GarbageFlight:
    """Vol visuel d'un paquet de déchets entre les deux plateaux."""

    from_side: str
    amount: int
    elapsed: float = 0.0
    duration: float = GARBAGE_FLIGHT_DURATION

    @property
    def progress(self) -> float:
        return min(1.0, self.elapsed / self.duration)

    @property
    def target_side(self) -> str:
        return "right" if self.from_side == "left" else "left"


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
        self.garbage_flights: list[GarbageFlight] = []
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
        if left_attack:
            self.garbage_flights.append(GarbageFlight("left", left_attack))
        if right_attack:
            self.garbage_flights.append(GarbageFlight("right", right_attack))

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
        self._update_garbage_flights(dt)

        left_outcome = self.left.update(dt, soft_left)
        right_outcome = self.right.update(dt, soft_right and not self.right.is_ai)
        if self.ai is not None and right_outcome is None:
            right_outcome = self.ai.update(dt)

        if left_outcome is not None or right_outcome is not None:
            self.process_outcomes(left_outcome, right_outcome)
        else:
            self._check_winner()

    def _update_garbage_flights(self, dt: float) -> None:
        """Livre un paquet seulement lorsque son animation atteint la cible."""

        remaining: list[GarbageFlight] = []
        for flight in self.garbage_flights:
            flight.elapsed += dt
            if flight.progress < 1.0:
                remaining.append(flight)
                continue
            target = self.right if flight.target_side == "right" else self.left
            target.pending_garbage += flight.amount
        self.garbage_flights = remaining

    def incoming_garbage(self, side: str) -> int:
        """Quantité actuellement visible en vol vers un joueur."""

        return sum(
            flight.amount
            for flight in self.garbage_flights
            if flight.target_side == side
        )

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
