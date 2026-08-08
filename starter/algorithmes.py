"""Mini-starter pour le TP — fonctions à compléter par les élèves.

La grille est une liste de lignes. La valeur 0 désigne une case vide et les
entiers 1 à 4 les quatre types d'éco-bits.
"""

from collections import deque


Grid = list[list[int]]
Position = tuple[int, int]


def appliquer_gravite(grille: Grid) -> Grid:
    """Renvoie une nouvelle grille dont chaque colonne est compactée vers le bas."""

    # TODO 1 — Indice : extraire les valeurs non nulles de chaque colonne,
    # puis les replacer à partir de la dernière ligne.
    raise NotImplementedError


def voisins(x: int, y: int, largeur: int, hauteur: int) -> list[Position]:
    """Renvoie les voisins orthogonaux valides de (x, y)."""

    # TODO 2 — Il y a au plus quatre voisins, jamais de diagonale.
    raise NotImplementedError


def composante(grille: Grid, depart: Position) -> set[Position]:
    """Parcours en largeur de toutes les cases de même couleur que ``depart``."""

    # TODO 3 — Utiliser une file ``deque``, un ensemble ``vus`` et ``voisins``.
    raise NotImplementedError


def groupes_a_supprimer(grille: Grid) -> set[Position]:
    """Réunit toutes les composantes non nulles contenant au moins quatre cases."""

    # TODO 4 — Attention à ne pas reparcourir plusieurs fois la même composante.
    raise NotImplementedError


def _tests_fournis() -> None:
    grille = [
        [1, 0, 0, 0],
        [0, 0, 2, 0],
        [1, 0, 2, 0],
        [1, 1, 2, 2],
    ]
    attendue_apres_gravite = [
        [0, 0, 0, 0],
        [1, 0, 2, 0],
        [1, 0, 2, 0],
        [1, 1, 2, 2],
    ]
    assert appliquer_gravite(grille) == attendue_apres_gravite
    assert set(voisins(0, 0, 4, 4)) == {(1, 0), (0, 1)}
    assert composante(attendue_apres_gravite, (2, 1)) == {
        (2, 1),
        (2, 2),
        (2, 3),
        (3, 3),
    }
    assert groupes_a_supprimer(attendue_apres_gravite) == {
        (2, 1),
        (2, 2),
        (2, 3),
        (3, 3),
    }
    print("Tous les tests du starter sont validés.")


if __name__ == "__main__":
    _tests_fournis()

