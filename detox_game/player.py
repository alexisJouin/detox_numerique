"""État d'un joueur : paire active, score, chute et commandes."""

from __future__ import annotations

from dataclasses import dataclass
import random

from .config import (
    BOARD_WIDTH,
    EXPLOSION_DURATION,
    FALL_BASE_DURATION,
    FALL_PER_ROW_DURATION,
    NORMAL_KINDS,
)
from .core import Board, GravityMove, Pair, ResolveResult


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

        # Machine à états de la résolution animée (V2).
        self.resolution_phase = "idle"  # idle, falling ou exploding
        self.animation_timer = 0.0
        self.animation_duration = 0.0
        self.fall_moves: list[GravityMove] = []
        self.exploding_colored: set[tuple[int, int]] = set()
        self.exploding_garbage: set[tuple[int, int]] = set()
        self.resolution_chain = 0
        self._total_cleared = 0
        self._total_garbage = 0
        self._total_score = 0
        self._total_attack = 0

    def _random_kinds(self) -> tuple[int, int]:
        return self.rng.choice(NORMAL_KINDS), self.rng.choice(NORMAL_KINDS)

    @property
    def game_over(self) -> bool:
        return self.board.game_over

    @property
    def is_resolving(self) -> bool:
        return self.resolution_phase != "idle"

    @property
    def animation_progress(self) -> float:
        if self.animation_duration <= 0:
            return 1.0
        return min(1.0, self.animation_timer / self.animation_duration)

    @property
    def visible_chain(self) -> int:
        return self.resolution_chain if self.is_resolving else self.last_chain

    def spawn(self) -> bool:
        """Applique les déchets en attente puis crée la prochaine paire."""

        if self.active is not None or self.is_resolving or self.game_over:
            return not self.game_over

        if self.pending_garbage:
            before = [row[:] for row in self.board.grid]
            amount = self.pending_garbage
            self.board.add_garbage(self.pending_garbage, self.rng)
            self.pending_garbage = 0
            if self.game_over:
                return False
            added = [
                (x, y)
                for y in range(self.board.height)
                for x in range(self.board.width)
                if before[y][x] == 0 and self.board.grid[y][x] != 0
            ]
            if added:
                # Les projectiles vus entre les plateaux retombent maintenant
                # en pluie dans leur grille de destination.
                self._reset_resolution_totals()
                self.resolution_phase = "falling"
                self.fall_moves = [
                    GravityMove(
                        x=x,
                        from_y=-1 - index // self.board.width,
                        to_y=y,
                        kind=self.board.grid[y][x],
                    )
                    for index, (x, y) in enumerate(added)
                ]
                self.animation_timer = 0.0
                self.animation_duration = min(0.72, 0.34 + amount * 0.025)
                return True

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

    def _lock_active(self) -> LockOutcome | None:
        """Fixe la paire puis démarre la résolution animée."""

        assert self.active is not None
        if not self.board.lock_pair(self.active):
            self.active = None
            return LockOutcome(ResolveResult())

        self.active = None
        self.fall_timer = 0.0
        self.lock_timer = 0.0
        self._reset_resolution_totals()
        return self._advance_resolution()

    def _reset_resolution_totals(self) -> None:
        self.resolution_chain = 0
        self._total_cleared = 0
        self._total_garbage = 0
        self._total_score = 0
        self._total_attack = 0

    def _advance_resolution(self) -> LockOutcome | None:
        """Choisit la prochaine phase : chute, explosion ou fin."""

        moves = self.board.gravity_moves()
        if moves:
            self.resolution_phase = "falling"
            self.fall_moves = moves
            self.exploding_colored.clear()
            self.exploding_garbage.clear()
            self.animation_timer = 0.0
            max_distance = max(move.distance for move in moves)
            self.animation_duration = min(
                0.62,
                FALL_BASE_DURATION + max_distance * FALL_PER_ROW_DURATION,
            )
            return None

        colored, garbage = self.board.removable_with_garbage()
        if colored:
            self.resolution_phase = "exploding"
            self.fall_moves.clear()
            self.exploding_colored = colored
            self.exploding_garbage = garbage
            self.resolution_chain += 1
            self.animation_timer = 0.0
            self.animation_duration = EXPLOSION_DURATION
            return None

        return self._finish_resolution()

    def _finish_resolution(self) -> LockOutcome:
        result = ResolveResult(
            cleared=self._total_cleared,
            garbage_cleared=self._total_garbage,
            chains=self.resolution_chain,
            score=self._total_score,
            attack=self._total_attack,
        )
        self.score += result.score
        self.last_chain = result.chains
        self.resolution_phase = "idle"
        self.animation_timer = 0.0
        self.animation_duration = 0.0
        self.fall_moves.clear()
        self.exploding_colored.clear()
        self.exploding_garbage.clear()
        return LockOutcome(result)

    def _update_resolution(self, dt: float) -> LockOutcome | None:
        """Fait avancer une animation et enchaîne la phase suivante."""

        self.animation_timer += dt
        if self.animation_timer < self.animation_duration:
            return None

        if self.resolution_phase == "falling":
            self.fall_moves.clear()
            return self._advance_resolution()

        if self.resolution_phase == "exploding":
            for x, y in self.exploding_colored | self.exploding_garbage:
                self.board.grid[y][x] = 0

            cleared = len(self.exploding_colored)
            garbage_cleared = len(self.exploding_garbage)
            multiplier = 2 ** min(self.resolution_chain - 1, 4)
            self._total_cleared += cleared
            self._total_garbage += garbage_cleared
            self._total_score += cleared * 10 * multiplier
            self._total_attack += max(1, cleared // 4) * self.resolution_chain
            self.exploding_colored.clear()
            self.exploding_garbage.clear()
            return self._advance_resolution()
        return None

    def update(self, dt: float, soft_drop: bool = False) -> LockOutcome | None:
        """Fait progresser la chute selon le temps écoulé.

        ``dt`` rend la vitesse indépendante du nombre d'images par seconde.
        """

        if self.game_over:
            return None
        if self.is_resolving:
            return self._update_resolution(dt)
        if self.active is None:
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
