"""Moteur logique, indépendant de Pygame.

Ce module est le cœur algorithmique du projet. Il ne contient aucun affichage :
on peut donc le tester avec ``unittest`` et l'étudier séparément en classe.

Repère utilisé : ``x`` augmente vers la droite et ``y`` vers le bas.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
import random
from typing import Iterable

from .config import (
    BOARD_HEIGHT,
    BOARD_WIDTH,
    EMPTY,
    GARBAGE,
    NORMAL_KINDS,
)


# Décalage du satellite par rapport au pivot, pour les quatre orientations :
# haut, droite, bas et gauche.
ORIENTATION_OFFSETS = ((0, -1), (1, 0), (0, 1), (-1, 0))


@dataclass(frozen=True)
class Pair:
    """Paire active formée d'un pivot et d'un satellite."""

    x: int
    y: int
    pivot_kind: int
    satellite_kind: int
    orientation: int = 0

    def cells(self) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
        """Renvoie les deux cellules sous la forme ``(x, y, type)``."""

        dx, dy = ORIENTATION_OFFSETS[self.orientation % 4]
        return (
            (self.x, self.y, self.pivot_kind),
            (self.x + dx, self.y + dy, self.satellite_kind),
        )

    def moved(self, dx: int, dy: int) -> "Pair":
        """Crée une nouvelle paire translatée (la paire est immuable)."""

        return replace(self, x=self.x + dx, y=self.y + dy)

    def rotated(self, direction: int = 1) -> "Pair":
        """Crée une paire tournée ; +1 = horaire, -1 = antihoraire."""

        return replace(self, orientation=(self.orientation + direction) % 4)


@dataclass(frozen=True)
class ResolveResult:
    """Bilan d'une résolution de groupes et de chaînes."""

    cleared: int = 0
    garbage_cleared: int = 0
    chains: int = 0
    score: int = 0
    attack: int = 0


@dataclass(frozen=True)
class GravityMove:
    """Trajet d'une cellule pendant une animation de gravité."""

    x: int
    from_y: int
    to_y: int
    kind: int

    @property
    def distance(self) -> int:
        return self.to_y - self.from_y


class Board:
    """Grille de jeu et algorithmes associés."""

    def __init__(
        self,
        width: int = BOARD_WIDTH,
        height: int = BOARD_HEIGHT,
        grid: list[list[int]] | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.grid = (
            [row[:] for row in grid]
            if grid is not None
            else [[EMPTY for _ in range(width)] for _ in range(height)]
        )
        self.game_over = False

    def clone(self) -> "Board":
        """Copie profonde utile à l'IA pour simuler un coup."""

        copied = Board(self.width, self.height, self.grid)
        copied.game_over = self.game_over
        return copied

    def inside(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def can_place(self, pair: Pair) -> bool:
        """Teste si une paire peut occuper sa position.

        Une cellule d'ordonnée négative est autorisée : elle se trouve encore
        au-dessus de la zone visible. Les bords gauche/droit et le bas restent
        bloquants.
        """

        for x, y, _kind in pair.cells():
            if x < 0 or x >= self.width or y >= self.height:
                return False
            if y >= 0 and self.grid[y][x] != EMPTY:
                return False
        return True

    def lock_pair(self, pair: Pair) -> bool:
        """Insère la paire dans la grille. Renvoie ``False`` en cas de débordement."""

        if not self.can_place(pair):
            self.game_over = True
            return False

        for x, y, kind in pair.cells():
            if y < 0:
                self.game_over = True
                return False
            self.grid[y][x] = kind
        return True

    def gravity_moves(self) -> list[GravityMove]:
        """Compacte les colonnes et décrit chaque déplacement effectué.

        La grille reçoit immédiatement son état final. L'interface peut alors
        masquer les destinations et dessiner les cellules entre ``from_y`` et
        ``to_y``. Le moteur pur reste ainsi indépendant de Pygame.

        Complexité : O(largeur × hauteur).
        """

        moves: list[GravityMove] = []
        compacted = [[EMPTY for _ in range(self.width)] for _ in range(self.height)]
        for x in range(self.width):
            write_y = self.height - 1
            for read_y in range(self.height - 1, -1, -1):
                value = self.grid[read_y][x]
                if value == EMPTY:
                    continue
                compacted[write_y][x] = value
                if write_y != read_y:
                    moves.append(GravityMove(x, read_y, write_y, value))
                write_y -= 1
        self.grid = compacted
        return moves

    def apply_gravity(self) -> bool:
        """Fait tomber séparément toutes les cellules, colonne par colonne.

        La séparation naturelle d'une paire posée sur une surface irrégulière
        découle de cette étape. Complexité : O(largeur × hauteur).
        """

        return bool(self.gravity_moves())

    def _component(
        self,
        start_x: int,
        start_y: int,
        visited: set[tuple[int, int]],
    ) -> set[tuple[int, int]]:
        """Parcours en largeur d'une composante monochrome."""

        kind = self.grid[start_y][start_x]
        component: set[tuple[int, int]] = set()
        queue = deque([(start_x, start_y)])
        visited.add((start_x, start_y))

        while queue:
            x, y = queue.popleft()
            component.add((x, y))
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if not self.inside(nx, ny) or (nx, ny) in visited:
                    continue
                if self.grid[ny][nx] == kind:
                    visited.add((nx, ny))
                    queue.append((nx, ny))
        return component

    def removable_cells(self) -> set[tuple[int, int]]:
        """Trouve tous les groupes orthogonaux d'au moins quatre cellules."""

        visited: set[tuple[int, int]] = set()
        removable: set[tuple[int, int]] = set()
        for y in range(self.height):
            for x in range(self.width):
                if (x, y) in visited or self.grid[y][x] not in NORMAL_KINDS:
                    continue
                component = self._component(x, y, visited)
                if len(component) >= 4:
                    removable.update(component)
        return removable

    def removable_with_garbage(
        self,
    ) -> tuple[set[tuple[int, int]], set[tuple[int, int]]]:
        """Renvoie séparément les couleurs supprimées et les déchets adjacents."""

        colored = self.removable_cells()
        adjacent_garbage: set[tuple[int, int]] = set()
        for x, y in colored:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if self.inside(nx, ny) and self.grid[ny][nx] == GARBAGE:
                    adjacent_garbage.add((nx, ny))
        return colored, adjacent_garbage

    def remove_once(self) -> tuple[int, int]:
        """Supprime un étage de groupes et les déchets qui les touchent."""

        colored, adjacent_garbage = self.removable_with_garbage()
        if not colored:
            return 0, 0

        for x, y in colored | adjacent_garbage:
            self.grid[y][x] = EMPTY
        return len(colored), len(adjacent_garbage)

    def resolve(self) -> ResolveResult:
        """Résout toutes les réactions en chaîne jusqu'à stabilisation.

        Le barème est volontairement simple pour un TP :

        * score d'une étape = cellules × 10 × 2^(chaîne-1), plafonné à ×16 ;
        * attaque = au moins un déchet par groupe, multiplié par le numéro de chaîne.
        """

        total_cleared = 0
        total_garbage = 0
        total_score = 0
        total_attack = 0
        chains = 0

        while True:
            self.apply_gravity()
            cleared, garbage_cleared = self.remove_once()
            if cleared == 0:
                break
            chains += 1
            multiplier = 2 ** min(chains - 1, 4)
            total_cleared += cleared
            total_garbage += garbage_cleared
            total_score += cleared * 10 * multiplier
            total_attack += max(1, cleared // 4) * chains

        return ResolveResult(
            cleared=total_cleared,
            garbage_cleared=total_garbage,
            chains=chains,
            score=total_score,
            attack=total_attack,
        )

    def add_garbage(self, amount: int, rng: random.Random) -> int:
        """Ajoute des déchets sur les piles et renvoie la quantité non placée.

        Les colonnes d'une même vague sont mélangées, ce qui évite de toujours
        remplir de gauche à droite. Une quantité non placée provoque la défaite.
        """

        remaining = amount
        while remaining > 0:
            columns = list(range(self.width))
            rng.shuffle(columns)
            batch = min(remaining, self.width)
            placed_in_batch = 0
            for x in columns[:batch]:
                target_y = None
                for y in range(self.height - 1, -1, -1):
                    if self.grid[y][x] == EMPTY:
                        target_y = y
                        break
                if target_y is not None:
                    self.grid[target_y][x] = GARBAGE
                    placed_in_batch += 1
            if placed_in_batch == 0:
                break
            remaining -= placed_in_batch

        if remaining > 0:
            self.game_over = True
        return remaining

    def landing_pair(self, pair: Pair) -> Pair | None:
        """Renvoie la position finale d'une paire lâchée verticalement."""

        if not self.can_place(pair):
            return None
        landed = pair
        while self.can_place(landed.moved(0, 1)):
            landed = landed.moved(0, 1)
        return landed

    def column_heights(self) -> list[int]:
        """Calcule la hauteur occupée de chaque colonne."""

        heights: list[int] = []
        for x in range(self.width):
            first = next(
                (y for y in range(self.height) if self.grid[y][x] != EMPTY),
                self.height,
            )
            heights.append(self.height - first)
        return heights

    def hole_count(self) -> int:
        """Compte les cases vides situées sous une cellule occupée."""

        holes = 0
        for x in range(self.width):
            seen_block = False
            for y in range(self.height):
                if self.grid[y][x] != EMPTY:
                    seen_block = True
                elif seen_block:
                    holes += 1
        return holes

    def neighbor_pairs(self) -> int:
        """Compte les contacts de même type ; l'IA valorise les futurs groupes."""

        total = 0
        for y in range(self.height):
            for x in range(self.width):
                value = self.grid[y][x]
                if value not in NORMAL_KINDS:
                    continue
                if x + 1 < self.width and self.grid[y][x + 1] == value:
                    total += 1
                if y + 1 < self.height and self.grid[y + 1][x] == value:
                    total += 1
        return total

    def connection_mask(self, x: int, y: int) -> int:
        """Encode les voisins identiques sur quatre bits.

        Convention partagée avec l'atlas des sprites : nord=1, est=2,
        sud=4 et ouest=8. Les 16 valeurs possibles couvrent toutes les formes
        d'assemblage, de la cellule isolée à la croix complète.
        """

        if not self.inside(x, y):
            return 0
        kind = self.grid[y][x]
        if kind not in NORMAL_KINDS:
            return 0
        mask = 0
        for dx, dy, bit in ((0, -1, 1), (1, 0, 2), (0, 1, 4), (-1, 0, 8)):
            nx, ny = x + dx, y + dy
            if self.inside(nx, ny) and self.grid[ny][nx] == kind:
                mask |= bit
        return mask

    def values(self) -> Iterable[int]:
        """Itérateur pratique pour les statistiques et les tests."""

        return (value for row in self.grid for value in row)
