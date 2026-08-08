"""État d'un joueur : paire active, score, chute et commandes."""

from __future__ import annotations

from dataclasses import dataclass
import random

from .config import BOARD_WIDTH, NORMAL_KINDS
from .core import Board, Pair, ResolveResult


@dataclass(frozen=True)
class LockOutcome:
    """Événement produit lorsqu'une paire se fixe."""

    result: ResolveResult

    @property
    def attack(self) -> int:
        return self.result.attack


class PlayerState:
    """Modèle dynamique d'un joueur, humain ou contrôlé par l'IA."""

    def __init__(
        self,
        name: str,
        rng: random.Random,
        *,
        is_ai: bool = False,
        gravity_interval: float = 0.72,
    ) -> None:
        self.name = name
        self.rng = rng
        self.is_ai = is_ai
        self.gravity_interval = gravity_interval
        self.lock_delay = 0.32

        self.board = Board()
        self.active: Pair | None = None
        self.next_kinds = self._random_kinds()
        self.pending_garbage = 0
        self.score = 0
        self.last_chain = 0
        self.piece_number = 0
        self.fall_timer = 0.0
        self.lock_timer = 0.0

    def _random_kinds(self) -> tuple[int, int]:
        return self.rng.choice(NORMAL_KINDS), self.rng.choice(NORMAL_KINDS)

    @property
    def game_over(self) -> bool:
        return self.board.game_over

    def spawn(self) -> bool:
        """Applique les déchets en attente puis crée la prochaine paire."""

        if self.active is not None or self.game_over:
            return not self.game_over

        if self.pending_garbage:
            self.board.add_garbage(self.pending_garbage, self.rng)
            self.pending_garbage = 0
            if self.game_over:
                return False

        current = self.next_kinds
        self.next_kinds = self._random_kinds()
        candidate = Pair(BOARD_WIDTH // 2 - 1, 1, current[0], current[1], 0)
        if not self.board.can_place(candidate):
            self.board.game_over = True
            return False

        self.active = candidate
        self.piece_number += 1
        self.fall_timer = 0.0
        self.lock_timer = 0.0
        return True

    def try_move(self, dx: int, dy: int) -> bool:
        """Déplace la paire si la destination est libre."""

        if self.active is None:
            return False
        candidate = self.active.moved(dx, dy)
        if not self.board.can_place(candidate):
            return False
        self.active = candidate
        self.lock_timer = 0.0
        return True

    def try_rotate(self, direction: int) -> bool:
        """Tourne la paire avec quelques corrections près des parois (wall kicks)."""

        if self.active is None:
            return False
        rotated = self.active.rotated(direction)
        for kick_x, kick_y in ((0, 0), (-1, 0), (1, 0), (0, -1)):
            candidate = rotated.moved(kick_x, kick_y)
            if self.board.can_place(candidate):
                self.active = candidate
                self.lock_timer = 0.0
                return True
        return False

    def ghost_pair(self) -> Pair | None:
        """Position d'atterrissage affichée en transparence."""

        if self.active is None:
            return None
        return self.board.landing_pair(self.active)

    def hard_drop(self) -> LockOutcome | None:
        """Lâche immédiatement la paire et la verrouille."""

        if self.active is None:
            return None
        landed = self.board.landing_pair(self.active)
        if landed is None:
            self.board.game_over = True
            return LockOutcome(ResolveResult())
        self.active = landed
        return self._lock_active()

    def _lock_active(self) -> LockOutcome:
        """Fixe la paire puis résout les éventuelles réactions en chaîne."""

        assert self.active is not None
        if not self.board.lock_pair(self.active):
            self.active = None
            return LockOutcome(ResolveResult())

        result = self.board.resolve()
        self.score += result.score
        self.last_chain = result.chains
        self.active = None
        self.fall_timer = 0.0
        self.lock_timer = 0.0
        return LockOutcome(result)

    def update(self, dt: float, soft_drop: bool = False) -> LockOutcome | None:
        """Fait progresser la chute selon le temps écoulé.

        ``dt`` rend la vitesse indépendante du nombre d'images par seconde.
        """

        if self.active is None or self.game_over:
            return None

        interval = 0.045 if soft_drop else self.gravity_interval
        self.fall_timer += dt
        while self.fall_timer >= interval:
            self.fall_timer -= interval
            if not self.try_move(0, 1):
                break

        if self.board.can_place(self.active.moved(0, 1)):
            self.lock_timer = 0.0
        else:
            self.lock_timer += dt
            if self.lock_timer >= self.lock_delay:
                return self._lock_active()
        return None
