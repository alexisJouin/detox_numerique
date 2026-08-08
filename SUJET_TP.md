# Projet NSI — Détox Numérique

## Situation

Une panne écologique menace le réseau : données dupliquées, flux vidéo
surdimensionnés, appareils jetables et énergie gaspillée s'accumulent. Votre
mission est de programmer un jeu de réflexion compétitif dans lequel deux
capsules liées tombent dans une grille. Le joueur doit les regrouper par type,
créer des réactions en chaîne et envoyer des blocs de pollution à son
adversaire.

Le projet utilise une mécanique générale de puzzle à paires tombantes. Tous les
noms, textes et graphismes produits doivent être originaux.

## Cadre proposé

- Niveau : Première ou Terminale NSI.
- Durée indicative : 8 à 12 heures, par groupes de deux.
- Langage : Python 3.
- Bibliothèque graphique : Pygame.
- Fichiers de départ : dossier `starter/` et tests fournis.
- Livrable : programme, tests, notice et courte présentation.

## Compétences travaillées

- représenter une grille avec une liste de listes ;
- concevoir des classes simples et utiliser des `dataclass` ;
- parcourir une composante connexe avec une file ;
- manipuler coordonnées, vecteurs et rotations ;
- séparer modèle logique et interface graphique ;
- écrire des tests unitaires et traiter les cas limites ;
- utiliser une heuristique pour guider une intelligence artificielle ;
- documenter un projet et travailler avec Git.

## Cahier des charges minimal

Le jeu doit comporter :

1. une grille de 6 colonnes et 12 lignes ;
2. quatre types de capsules, représentés par des formes ou couleurs originales ;
3. une paire aléatoire qui tombe verticalement ;
4. les déplacements gauche/droite et les rotations ;
5. la fixation de la paire lorsqu'elle ne peut plus descendre ;
6. la chute séparée des cellules sur une surface irrégulière ;
7. la suppression des groupes orthogonaux d'au moins quatre cellules identiques ;
8. la répétition gravité–suppression jusqu'à stabilisation ;
9. un score valorisant les réactions en chaîne ;
10. une défaite lorsque la zone d'apparition est occupée.

Les diagonales ne relient jamais deux cellules. Une case de valeur `0` est vide.

## Partie A — Modéliser et faire tomber la grille

### A1. Représentation

Choisir une représentation pour la grille et répondre dans le compte rendu :

- Quelle instruction crée une grille sans partager accidentellement les lignes ?
- Pourquoi `[[0] * largeur] * hauteur` peut-il provoquer un bug ?
- Quel repère utilisez-vous pour `x` et `y` ?

### A2. Gravité

Compléter `appliquer_gravite(grille)` dans `starter/algorithmes.py`.

Contraintes :

- l'ordre vertical des cellules d'une colonne est conservé ;
- toutes les cases vides se retrouvent au-dessus des cellules ;
- la grille passée en argument n'est pas obligatoirement modifiée ;
- la fonction doit traiter une grille rectangulaire.

Écrire au moins deux tests supplémentaires : colonne vide et colonne pleine.

## Partie B — Détecter les groupes

### B1. Voisinage

Compléter `voisins(x, y, largeur, hauteur)`. La fonction renvoie uniquement les
voisins gauche, droite, haut et bas situés dans la grille.

Questions :

- Combien une case peut-elle avoir de voisins au minimum et au maximum ?
- Pourquoi faut-il tester les bornes avant de lire la grille ?

### B2. Parcours en largeur

Compléter `composante(grille, depart)` avec :

- une file `collections.deque` ;
- un ensemble des positions déjà visitées ;
- la fonction `voisins` ;
- une comparaison avec la couleur de départ.

Donner la complexité temporelle dans le pire cas pour une grille de `L × H`.

### B3. Groupes supprimables

Compléter `groupes_a_supprimer(grille)`. La fonction renvoie l'union de toutes
les composantes non vides de taille supérieure ou égale à quatre.

Cas à tester : groupe horizontal, groupe en L, diagonale et deux groupes
distincts de même couleur.

## Partie C — Programmer la paire

Créer une classe immuable `Pair` contenant :

- la position `(x, y)` du pivot ;
- le type du pivot et du satellite ;
- une orientation comprise entre 0 et 3.

On peut coder les quatre positions relatives du satellite par :

```python
ORIENTATIONS = ((0, -1), (1, 0), (0, 1), (-1, 0))
```

À réaliser :

- `cells()` renvoie les deux cellules ;
- `moved(dx, dy)` renvoie une paire translatée ;
- `rotated(direction)` renvoie une paire tournée ;
- `can_place(pair)` vérifie les bords et les collisions ;
- un test vérifie que quatre rotations ramènent à la position initiale.

Extension : essayer de décaler la paire d'une case lorsqu'une rotation est
bloquée par une paroi.

## Partie D — Résoudre une réaction en chaîne

Programmer la boucle suivante :

```text
répéter
    appliquer la gravité
    rechercher tous les groupes d'au moins 4
    si aucun groupe n'existe : arrêter
    supprimer simultanément les groupes
    augmenter le numéro de chaîne
```

Barème conseillé pour l'étape numéro `n` :

```text
score = nombre_de_cellules × 10 × 2^(n - 1)
```

Le multiplicateur peut être plafonné. Expliquer pourquoi les groupes d'une
même étape doivent être supprimés simultanément.

## Partie E — Construire la boucle Pygame

La boucle principale suit le schéma événements–mise à jour–affichage :

```python
while running:
    dt = clock.tick(60) / 1000
    for event in pygame.event.get():
        # commandes ponctuelles
    # évolution en fonction de dt
    # dessin de la scène
    pygame.display.flip()
```

Le temps `dt` permet d'obtenir une vitesse semblable sur des ordinateurs
différents. Éviter d'utiliser `time.sleep()` dans la boucle.

L'interface doit afficher le plateau, le score, la prochaine paire et un écran
de fin. Les éléments graphiques doivent rester compréhensibles sans dépendre
uniquement des couleurs : ajouter une lettre, une forme ou un motif.

## Partie F — Duel compétitif

Créer deux états de joueur indépendants. Lorsqu'un joueur réalise une
suppression, il prépare des blocs de pollution pour son adversaire.

Règle simple proposée :

```text
attaque = max(1, cellules_supprimées // 4) × numéro_de_chaîne
```

Les blocs reçus sont ajoutés avant l'apparition de la paire suivante. Un bloc
de pollution ne forme pas de groupe ; il disparaît seulement s'il touche un
groupe supprimé.

Pour les attaques simultanées, neutraliser d'abord la quantité commune avant
d'envoyer le reste.

## Partie G — Intelligence artificielle

Pour chaque orientation et chaque colonne :

1. simuler la chute de la paire sur une copie du plateau ;
2. verrouiller la paire ;
3. résoudre les groupes ;
4. calculer une valeur ;
5. retenir le meilleur coup.

Une fonction d'évaluation peut valoriser :

- le score et les chaînes ;
- les contacts entre cellules de même type ;

et pénaliser :

- la hauteur maximale ;
- les trous sous les blocs ;
- les écarts importants entre colonnes.

Question : cette stratégie garantit-elle le meilleur résultat plusieurs coups
plus tard ? Proposer une amélioration tenant compte de la paire suivante.

## Partie H — Campagne et pollution numérique

Créer 13 adversaires originaux. Chaque adversaire possède :

- un nom et une apparence propres ;
- un paramètre de difficulté ;
- une source de pollution numérique personnifiée ;
- une phrase documentaire exacte et reformulée par le groupe.

Exemples de thèmes : stockage inutile, lecture automatique, durée de vie des
terminaux, définition vidéo, déchets électroniques, calcul intensif. Les
affirmations documentaires doivent être accompagnées des sources consultées.

## Tests attendus

Le dépôt doit au minimum tester :

- quatre rotations successives ;
- une collision avec un bord ;
- la gravité d'une colonne trouée ;
- un groupe de quatre ;
- quatre cellules uniquement diagonales ;
- la disparition d'un déchet adjacent ;
- le débordement d'un plateau ;
- la légalité des coups proposés par l'IA.

## Livrables

- code source organisé et exécutable ;
- fichier `requirements.txt` ;
- tests automatisés ;
- `README.md` avec installation et commandes ;
- compte rendu court : choix techniques, difficultés, complexité du parcours ;
- démonstration de trois minutes.

## Barème indicatif sur 20

| Critère | Points |
|---|---:|
| Grille, collisions, chute et rotations | 4 |
| Groupes, gravité et réactions en chaîne | 5 |
| Interface et jouabilité | 3 |
| Duel et pollution envoyée | 2 |
| IA et campagne | 2 |
| Tests et traitement des cas limites | 2 |
| Documentation, qualité du code et Git | 2 |

### Bonus possibles

- animation et effets sonores originaux ;
- sauvegarde JSON ;
- mode réseau ;
- accessibilité renforcée ;
- comparaison expérimentale de plusieurs IA.

