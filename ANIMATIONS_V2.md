# Architecture des animations — V2

## Pourquoi ne pas utiliser `sleep` ?

Une animation ne doit jamais bloquer la boucle Pygame. Pendant une explosion,
le programme doit continuer à lire le clavier, rafraîchir les deux plateaux et
déplacer les projectiles adverses. Chaque phase mémorise donc un temps écoulé
et calcule une progression comprise entre 0 et 1.

```python
progression = min(1.0, temps_ecoule / duree)
```

`PlayerState.update(dt)` reçoit le temps écoulé depuis l'image précédente et
fait avancer soit la paire active, soit la résolution animée.

## Machine à états d'un joueur

```text
idle (paire active)
  └─ verrouillage
      ├─ falling   : cellules en mouvement
      ├─ exploding : groupe qui pulse puis éclate
      │    └─ falling → exploding → ... pour les chaînes
      └─ idle      : résolution terminée, paire suivante
```

La variable `resolution_phase` prend trois valeurs :

- `idle` : aucune résolution n'est en cours ;
- `falling` : `fall_moves` contient les trajets à afficher ;
- `exploding` : `exploding_colored` et `exploding_garbage` contiennent les
  coordonnées qui vont disparaître.

Le moteur ne crée aucun objet graphique. La classe `GravityMove` de `core.py`
décrit uniquement : colonne, ligne de départ, ligne d'arrivée et type de
cellule. `ui.py` transforme ensuite cette donnée en déplacement à l'écran.

## Chute progressive

`Board.gravity_moves()` compacte immédiatement la grille et renvoie tous les
trajets. Pendant l'animation, l'interface masque les cases d'arrivée et dessine
chaque sprite à une position intermédiaire :

```python
eased = 1 - (1 - progression) ** 3
y = depart + (arrivee - depart) * eased
```

Cette fonction d'assouplissement commence rapidement et ralentit à l'arrivée.
Les colonnes reçoivent un très léger décalage temporel pour éviter une chute
trop mécanique. L'écran est découpé par `set_clip` afin que les déchets qui
arrivent du haut ne passent pas devant le nom du joueur.

## Explosion

Une explosion dure `EXPLOSION_DURATION` seconde :

1. le sprite gonfle légèrement ;
2. il rétrécit et devient transparent ;
3. six particules colorées s'éloignent de son centre ;
4. les cellules sont réellement supprimées ;
5. la gravité suivante est planifiée.

Les particules sont calculées à partir de la position de la cellule et de six
angles fixes. Elles sont donc reproductibles et ne nécessitent pas de créer une
liste d'objets à chaque image.

Lors d'une chaîne de niveau 2 ou plus, un message temporaire apparaît au centre
du plateau. Le score et l'attaque sont calculés avec le même barème que la
résolution instantanée utilisée par l'IA.

## Envoi des déchets

`Match.process_outcomes` ne dépose plus immédiatement l'attaque chez
l'adversaire. Il crée un `GarbageFlight` avec :

- le côté de départ ;
- la quantité ;
- le temps écoulé ;
- la durée du trajet.

`Renderer.draw_garbage_flights` interpole horizontalement la position et ajoute
une hauteur en forme de cloche :

```python
y = y_depart - hauteur * sin(pi * progression)
```

Au terme du trajet, la quantité rejoint `pending_garbage`. Avant la paire
suivante, les déchets sont placés dans la grille et réutilisent l'état
`falling` pour produire une pluie verticale.

## Atlas des sprites

`assets/eco_bits_atlas.png` contient quatre créatures originales :

| Quadrant | Type | Silhouette |
|---|---|---|
| haut gauche | données inutiles | cube de pixels rouge |
| haut droite | énergie gaspillée | éclair jaune |
| bas gauche | appareil abandonné | téléphone robot bleu |
| bas droite | ressources | cristal végétal vert |

Au démarrage, `_load_sprites()` :

1. découpe les quatre quadrants ;
2. calcule le rectangle opaque avec un masque Pygame ;
3. recadre les marges ;
4. adapte le sprite à une cellule de 36 pixels.

Si l'atlas est absent ou illisible, le jeu revient automatiquement aux boules
procédurales de la V1. Cette solution évite qu'un exercice sur les algorithmes
échoue simplement parce que le dossier `assets` n'a pas été copié.

## Réglages rapides

Les durées se trouvent dans `detox_game/config.py` :

```python
EXPLOSION_DURATION = 0.62
FALL_BASE_DURATION = 0.10
FALL_PER_ROW_DURATION = 0.065
GARBAGE_FLIGHT_DURATION = 0.82
```

- diminuer `EXPLOSION_DURATION` accélère la résolution ;
- augmenter `FALL_PER_ROW_DURATION` rend les longues chutes plus visibles ;
- augmenter `GARBAGE_FLIGHT_DURATION` ralentit les projectiles entre plateaux.

La durée maximale d'une chute est plafonnée pour qu'une grande réaction en
chaîne ne rende pas la partie trop lente.

## Pistes pédagogiques

- remplacer l'assouplissement cubique par une interpolation linéaire et
  comparer visuellement ;
- tracer la courbe `1 - (1 - t)³` ;
- ajouter une structure `Particle` possédant vitesse et accélération ;
- associer un son différent aux niveaux de chaîne ;
- ajouter un réglage « animations rapides » ;
- tester que le résultat final animé est identique à `Board.resolve()`.

