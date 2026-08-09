# Détox Numérique V3 — Bataille des éco-bits

Jeu de réflexion compétitif en Python/Pygame, pensé comme projet de NSI. Deux
capsules liées tombent dans une grille de 6 × 12. Former un groupe orthogonal
d'au moins quatre éléments de même type le supprime. Les réactions en chaîne
envoient des blocs de pollution au plateau adverse.

Le projet reprend une **famille de mécaniques** de puzzle à paires tombantes,
mais possède un univers, des personnages, des textes, une interface et des
graphismes originaux. Aucun nom, sprite, son, niveau ou fichier du
jeu Mega Drive n'est inclus.

## Fonctionnalités de la V3

- duel humain contre humain sur le même clavier ;
- campagne solo de 13 niveaux contre une IA progressive ;
- 13 antagonistes sur le thème de la pollution numérique ;
- paires liées, rotations dans les deux sens et corrections près des murs ;
- aperçu de la prochaine paire et position d'atterrissage fantôme ;
- groupes de quatre, gravité, réactions en chaîne, score et déchets ;
- explosion animée des groupes avec pulsation, réduction et particules ;
- chute interpolée de chaque cellule entre deux réactions en chaîne ;
- projectiles gris visibles entre les plateaux, puis pluie de déchets ;
- quatre sprites originaux aux silhouettes distinctes, avec rendu de secours ;
- 16 états de connexion par type, soit 64 sprites assemblables ;
- sélection automatique selon les voisins nord, est, sud et ouest ;
- atlas, fichiers PNG individuels et script de régénération documenté ;
- neutralisation des attaques simultanées ;
- écran de menu, règles, pause, victoire, revanche et fin de campagne ;
- graphismes originaux inclus avec rendu procédural de secours ;
- moteur logique indépendant de Pygame et tests unitaires.

## Installation

Prérequis : Python 3.10 ou plus récent.

### Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py main.py
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 main.py
```

Si `python` lance déjà Python 3 sous Windows, il peut remplacer `py`.

## Commandes

| Action | Joueur 1 | Joueur 2 |
|---|---|---|
| Aller à gauche / droite | `Q` / `D` | `←` / `→` |
| Accélérer la chute | `S` | `↓` |
| Tourner antihoraire / horaire | `A` / `E` | `N` / `M` |
| Chute directe | `Espace` | `Entrée` |
| Pause | `P` | `P` |
| Retour au menu | `Échap` | `Échap` |

Le joueur 2 est automatiquement piloté par l'IA en campagne.

## Vérification du moteur

Depuis la racine du projet :

```bash
python -m unittest discover -s tests -v
python -m compileall main.py detox_game tests
```

Les tests ne créent pas de fenêtre. Ils vérifient notamment les rotations, la
gravité, les groupes, les phases animées, la livraison différée des déchets et
la légalité des coups proposés par l'IA.

## Organisation

```text
detox_numerique/
├── main.py                       point d'entrée
├── requirements.txt
├── README.md
├── SUJET_TP.md                   version distribuable aux élèves
├── GUIDE_ENSEIGNANT.md           progression et éléments de correction
├── ANIMATIONS_V2.md              machine à états et personnalisation
├── SPRITES_CONNECTES.md          convention des 16 masques
├── LICENSE.txt
├── assets/
│   ├── eco_bits_atlas.png         quatre noyaux des créatures
│   ├── connector_materials.png    quatre matières de liaison
│   └── connected/                 64 PNG, atlas, aperçu et manifeste
├── detox_game/
│   ├── config.py                 constantes et 13 adversaires
│   ├── core.py                   grille, paire, groupes, chaînes
│   ├── player.py                 chute et résolution animée
│   ├── ai.py                     simulation et heuristique
│   ├── match.py                  échanges entre deux joueurs
│   ├── ui.py                     rendu procédural Pygame
│   └── game.py                   boucle et écrans
├── starter/
│   ├── README.md
│   └── algorithmes.py            quatre fonctions à compléter
├── tools/
│   └── generate_connected_sprites.py
└── tests/
    └── test_core.py
```

## Lecture conseillée du code

1. `config.py` : types de cellules et profils de campagne.
2. `core.py` : `Pair`, `Board.apply_gravity`, parcours en largeur et `resolve`.
3. `tests/test_core.py` : exemples courts d'utilisation du moteur.
4. `player.py` : passage du temps et verrouillage d'une paire.
5. `ai.py` : génération des coups et fonction d'évaluation.
6. `match.py`, puis `ui.py` et `game.py`.

## Personnalisation rapide

- taille du plateau : `BOARD_WIDTH` et `BOARD_HEIGHT` dans `config.py` ;
- couleurs et lettres des capsules : `CELL_COLORS` et `CELL_LABELS` ;
- vitesse : `gravity_interval` et `lock_delay` dans `player.py` ;
- difficulté : `think_delay` et `mistake_rate` des adversaires ;
- barème : méthode `Board.resolve()` ;
- stratégie de l'IA : fonction `_evaluate()` dans `ai.py`.

Après une modification du plateau, relancer les tests : certaines hypothèses du
placement initial ou de l'interface peuvent devoir être adaptées.

## Prolongements possibles

- sons originaux synchronisés avec les explosions et les chaînes ;
- effets sonores originaux et réglage du volume ;
- choix de la difficulté ou du nombre de couleurs ;
- sauvegarde JSON de la campagne ;
- mode réseau avec sockets ;
- profondeur 2 pour l'IA, avec prise en compte de la prochaine paire ;
- mesures de complexité et comparaison de plusieurs heuristiques ;
- fiche documentaire sourcée sur l'impact environnemental du numérique.
