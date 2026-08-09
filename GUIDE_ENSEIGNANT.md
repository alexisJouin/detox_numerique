# Guide enseignant — Détox Numérique

## Positionnement de la V3

La solution fournie est volontairement complète et jouable, mais son moteur
reste accessible : grille en listes de listes, objets simples, parcours en
largeur et heuristique à un coup. Les fichiers séparent nettement logique,
contrôles, duel, IA et rendu. Il est ainsi possible de distribuer uniquement le
dossier `starter`, certaines classes ou l'ensemble du projet selon le niveau.

La V2 ajoute une machine à états non bloquante pour les explosions, les chutes
et l'envoi de déchets. Le document `ANIMATIONS_V2.md` peut servir de support sur
le temps réel, l'interpolation et la séparation modèle–vue.

La V3 ajoute l'encodage des voisins sur quatre bits et 64 sprites connectés. Le
document `SPRITES_CONNECTES.md` permet d'aborder masque binaire, opérateur `|`,
correspondance entre données et ressources graphiques, ainsi que génération
automatisée d'un atlas.

La mécanique n'est pas reproduite au détail près d'un titre commercial. Le
barème, l'IA, les personnages, l'interface et les graphismes sont propres au
projet. Pour une diffusion publique, conserver cette identité originale et ne
pas ajouter de ressources extraites d'un jeu existant.

## Trois scénarios pédagogiques

### Scénario court — 4 heures

1. Donner `starter/algorithmes.py`.
2. Faire programmer gravité et voisinage.
3. Construire le parcours en largeur en classe.
4. Faire tester les quatre fonctions.
5. Montrer ensuite la V1 complète et demander une modification ciblée.

Productions possibles : nouvelle règle de score, cinquième type, mode daltonien
ou compteur de complexité.

### Scénario projet — 10 à 12 heures

| Séance | Objectif | Fichiers de référence |
|---|---|---|
| 1 | Spécification, grille, tests | `starter/`, `tests/` |
| 2 | Gravité et paire | `core.py` |
| 3 | BFS et groupes | `core.py` |
| 4 | Chaînes et score | `core.py` |
| 5 | Boucle Pygame | `player.py`, `game.py` |
| 6 | Deux plateaux et déchets | `match.py` |
| 7 | IA exhaustive à un coup | `ai.py` |
| 8 | Campagne, écoconception, soutenance | `config.py`, `ui.py` |

En binôme, attribuer un rôle « moteur/tests » et un rôle « interface/données »,
puis imposer une revue croisée à mi-parcours.

### Scénario Terminale — algorithmique

Fournir le jeu et demander de comparer trois stratégies :

1. colonne aléatoire ;
2. heuristique gloutonne fournie ;
3. recherche à profondeur 2 utilisant la prochaine paire.

Mesurer sur plusieurs graines : score moyen, hauteur maximale, temps de calcul
par coup et taux de défaite. Ce prolongement permet d'aborder compromis
qualité/temps, arbre de recherche et reproductibilité.

## Éléments de correction

### Création correcte d'une grille

```python
grille = [[0 for _ in range(largeur)] for _ in range(hauteur)]
```

La forme `[[0] * largeur] * hauteur` répète la référence vers une même ligne.
Modifier une case peut alors modifier plusieurs lignes.

### Gravité

La solution compacte chaque colonne en O(L × H). Un index `write_y` indique la
prochaine position libre en partant du bas. Le déplacement séparé de toutes les
cellules donne automatiquement l'effet de séparation d'une paire posée sur
deux hauteurs différentes.

### Composantes

`Board._component` effectue un BFS. Chaque cellule est ajoutée au plus une fois
à la file et chaque arête de voisinage est examinée un nombre constant de fois.
La complexité est donc O(L × H) dans le pire cas ; l'ensemble `visited` occupe
également O(L × H).

### Suppression simultanée

`removable_cells` construit l'union des composantes valides avant toute
modification. Supprimer pendant le parcours rendrait le résultat dépendant de
l'ordre de visite et pourrait casser un second groupe de la même étape.

### Réactions en chaîne

`Board.resolve` alterne gravité et suppression jusqu'à ce que `remove_once`
renvoie zéro cellule. Le nombre d'itérations est fini car une suppression
diminue strictement le nombre de cellules normales du plateau.

### Déchets

Les déchets ne sont pas inclus dans `NORMAL_KINDS`. Ils ne peuvent donc pas
former de groupe. `remove_once` ajoute seulement les déchets orthogonalement
adjacents aux cellules colorées supprimées.

### IA

`enumerate_moves` essaie 4 orientations × 6 colonnes, soit au plus 24 coups.
Chaque simulation copie et résout une grille de taille fixe. Pour une grille de
taille L × H, le coût est approximativement O(4L × L × H) hors nombre de
chaînes. L'heuristique n'est pas optimale à long terme : elle ignore la paire
suivante et les réponses adverses.

Paramètres de difficulté :

- `think_delay` donne au joueur un rythme plus ou moins confortable ;
- `mistake_rate` sélectionne parfois un coup parmi les six meilleurs ;
- l'IA ne lit pas les futures paires du joueur et n'altère pas sa grille.

## Architecture et responsabilités

| Module | Responsabilité | Notions NSI |
|---|---|---|
| `config.py` | constantes et données immuables | types, tuples, dataclass |
| `core.py` | règles pures du plateau | listes, BFS, ensembles, complexité |
| `player.py` | état temporel et phases animées | objets, temps, machine à états |
| `ai.py` | simulation et fonction de coût | recherche exhaustive, heuristique |
| `match.py` | communication et projectiles | décomposition, règles concurrentes |
| `ui.py` | sprites, interpolation et particules | coordonnées, temps, fonctions |
| `game.py` | machine à états et événements | événementiel, boucle principale |

L'absence d'import de Pygame dans `core.py` permet d'exécuter rapidement les
tests sur une machine sans affichage.

`Board.connection_mask` constitue un exercice court intéressant : les quatre
directions valent 1, 2, 4 et 8. Toutes leurs sommes sont uniques, ce qui fournit
exactement les 16 indices de colonnes de l'atlas.

## Invariants intéressants à faire formuler

- chaque valeur de la grille appartient à `{0, 1, 2, 3, 4, 5}` ;
- une paire active contient exactement deux cellules ;
- après `resolve`, aucun groupe de taille au moins quatre ne subsiste ;
- après `apply_gravity`, il n'existe aucun trou sous une cellule ;
- une cellule de la grille n'est jamais hors des bornes ;
- les déchets en attente sont des entiers positifs ou nuls.

## Erreurs fréquentes

- inversion de `grille[y][x]` et `grille[x][y]` ;
- index négatif accepté silencieusement par Python ;
- diagonales ajoutées au voisinage ;
- oubli de l'ensemble des cellules déjà visitées ;
- modification de la grille pendant la recherche d'un groupe ;
- boucle de jeu dépendante des FPS ;
- paire tournée sans vérifier la collision du satellite ;
- IA qui modifie le vrai plateau au lieu d'une copie ;
- gestion des touches continues uniquement avec `KEYDOWN` ;
- utilisation de couleurs seules, difficile pour certains élèves.

## Différenciation

### Aides possibles

- fournir `voisins` et faire écrire uniquement `composante` ;
- donner les signatures et les tests avant l'implémentation ;
- limiter la V1 élève à un plateau solo ;
- fournir le rendu et évaluer uniquement `core.py` ;
- visualiser la file du BFS étape par étape.

### Défis pour les plus avancés

- animer chaque étape d'une chaîne au lieu de la résoudre immédiatement ;
- rendre l'ajout des déchets déterministe avec une graine affichée ;
- faire choisir à l'IA un coup à profondeur 2 ;
- sérialiser l'état de campagne en JSON ;
- créer un protocole réseau séparant commandes et état ;
- mesurer les allocations dues aux copies de grille.

## Exploitation du thème

Les textes de campagne sont des amorces pédagogiques, pas un dossier
scientifique complet. Demander aux élèves de choisir un adversaire, vérifier le
mécanisme environnemental associé à partir de sources institutionnelles, puis
réécrire une info-bulle de moins de 160 caractères.

On peut distinguer :

- fabrication et durée de vie des terminaux ;
- réseaux et volume de données ;
- centres de données et calcul ;
- conception des services et usages ;
- collecte, réemploi et recyclage.

Cette étape évite le message simpliste « supprimer un fichier sauve la planète »
et invite à hiérarchiser les impacts.

## Évaluation suggérée

Conserver le barème sur 20 du sujet et ajouter une soutenance très courte :

- 1 minute de démonstration ;
- 1 minute sur un algorithme choisi ;
- 1 minute sur un bug rencontré et le test ajouté ;
- une question individuelle sur le code.

Pour limiter la simple reprise de la correction, exiger une modification tirée
au sort : forme de groupe différente, nouvelle attaque, nouvelle heuristique,
plateau variable ou animation d'une étape.

## Vérifications avant distribution

```bash
python -m unittest discover -s tests -v
python -m compileall main.py detox_game tests
```

Lancer ensuite une campagne et un duel local. Vérifier les deux dispositions de
clavier utilisées dans la salle ; les touches sont regroupées dans
`GameApp.handle_play_key` et se changent facilement.
