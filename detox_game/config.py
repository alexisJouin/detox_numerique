"""Constantes et données de campagne.

Ce fichier centralise les valeurs que les élèves peuvent modifier sans toucher
au moteur : dimensions, couleurs, vitesse et profils des adversaires.
"""

from __future__ import annotations

from dataclasses import dataclass


# Fenêtre et plateau ---------------------------------------------------------
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

# Durées des animations de résolution. Elles sont séparées des règles afin de
# pouvoir accélérer facilement la V2 sur les machines moins puissantes.
EXPLOSION_DURATION = 0.62
FALL_BASE_DURATION = 0.10
FALL_PER_ROW_DURATION = 0.065
GARBAGE_FLIGHT_DURATION = 0.82

BOARD_WIDTH = 6
BOARD_HEIGHT = 12
CELL_SIZE = 36

EMPTY = 0
DATA = 1
ENERGY = 2
DEVICE = 3
RESOURCE = 4
GARBAGE = 5
NORMAL_KINDS = (DATA, ENERGY, DEVICE, RESOURCE)

# Palette originale du projet. Aucune ressource graphique externe n'est
# nécessaire : les capsules et les décors sont dessinés par Pygame.
BACKGROUND_TOP = (7, 15, 31)
BACKGROUND_BOTTOM = (13, 39, 55)
PANEL = (15, 31, 48)
PANEL_LIGHT = (24, 53, 70)
GRID_LINE = (39, 74, 89)
TEXT = (235, 250, 245)
TEXT_MUTED = (151, 184, 183)
ACCENT = (56, 230, 177)
WARNING = (255, 181, 71)

CELL_COLORS = {
    DATA: (255, 92, 112),       # données inutiles
    ENERGY: (255, 205, 74),     # énergie gaspillée
    DEVICE: (69, 190, 255),     # appareils abandonnés
    RESOURCE: (83, 218, 126),   # ressources à recycler
    GARBAGE: (111, 125, 135),   # bloc de pollution
}

CELL_LABELS = {
    DATA: "D",
    ENERGY: "E",
    DEVICE: "A",
    RESOURCE: "R",
    GARBAGE: "!",
}


@dataclass(frozen=True)
class Opponent:
    """Profil d'un adversaire de la campagne.

    ``think_delay`` est le temps de réflexion de l'IA avant de jouer.
    ``mistake_rate`` est la probabilité qu'elle choisisse un coup imparfait.
    Ces deux paramètres suffisent à construire une difficulté progressive.
    """

    name: str
    title: str
    lesson: str
    think_delay: float
    mistake_rate: float
    color: tuple[int, int, int]


# Treize personnages inédits personnifient les grandes sources de pollution
# numérique. Les textes peuvent servir de point de départ à une recherche SNT.
CAMPAIGN = (
    Opponent(
        "Spamy",
        "Le robot des courriels inutiles",
        "Supprimer et signaler les spams évite stockage et circulation inutiles.",
        1.45,
        0.58,
        (126, 196, 255),
    ),
    Opponent(
        "Cookie-Croc",
        "Le collectionneur de traces",
        "Limiter les traceurs réduit la collecte et le traitement de données.",
        1.30,
        0.50,
        (225, 162, 89),
    ),
    Opponent(
        "Lady Autoplay",
        "La reine des vidéos lancées seules",
        "Désactiver la lecture automatique évite des flux vidéo non souhaités.",
        1.18,
        0.43,
        (250, 118, 178),
    ),
    Opponent(
        "Capitaine Nuage",
        "L'accumulateur de fichiers oubliés",
        "Trier ses sauvegardes limite le stockage redondant dans les centres de données.",
        1.05,
        0.37,
        (119, 211, 239),
    ),
    Opponent(
        "Major 8K",
        "Le diffuseur surdimensionné",
        "Adapter la définition de la vidéo à l'écran diminue le volume transféré.",
        0.94,
        0.31,
        (158, 129, 255),
    ),
    Opponent(
        "Mineur Fantôme",
        "Le calculateur nocturne",
        "Un calcul intensif consomme de l'électricité et produit de la chaleur.",
        0.84,
        0.26,
        (145, 158, 71),
    ),
    Opponent(
        "Scrollator",
        "Le maître du défilement infini",
        "Le design d'une interface peut encourager une consommation sans fin.",
        0.74,
        0.21,
        (255, 144, 83),
    ),
    Opponent(
        "Docteure Jetable",
        "La savante de l'obsolescence",
        "Réparer et conserver les appareils réduit l'extraction de matières premières.",
        0.65,
        0.17,
        (252, 102, 102),
    ),
    Opponent(
        "Amiral Livraison",
        "Le transporteur de gadgets",
        "La fabrication et le transport pèsent souvent plus que l'usage d'un appareil.",
        0.57,
        0.13,
        (74, 192, 174),
    ),
    Opponent(
        "Général Data",
        "Le gardien des doublons",
        "Une donnée copiée, synchronisée et sauvegardée mobilise plusieurs équipements.",
        0.50,
        0.10,
        (85, 146, 255),
    ),
    Opponent(
        "Oracle IA-Max",
        "La machine aux calculs géants",
        "Le coût d'un modèle dépend notamment du matériel, de l'entraînement et de l'usage.",
        0.44,
        0.07,
        (191, 112, 255),
    ),
    Opponent(
        "Baron E-Déchet",
        "Le seigneur des appareils cassés",
        "Les déchets électroniques doivent rejoindre une filière de collecte adaptée.",
        0.39,
        0.04,
        (207, 142, 68),
    ),
    Opponent(
        "Black-Out",
        "L'architecte de la surconsommation",
        "La sobriété numérique combine conception, usages raisonnés, réparation et recyclage.",
        0.34,
        0.015,
        (255, 73, 103),
    ),
)
