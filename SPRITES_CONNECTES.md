# Sprites connectés — 64 variantes

## Principe

Chaque cellule colorée change d'apparence selon les cellules identiques qui la
touchent orthogonalement. Quatre directions correspondent à quatre bits :

| Direction | Bit | Valeur |
|---|---:|---:|
| Nord | `0001` | 1 |
| Est | `0010` | 2 |
| Sud | `0100` | 4 |
| Ouest | `1000` | 8 |

L'addition des valeurs donne un masque compris entre 0 et 15. Exemple : une
cellule reliée au nord et à l'ouest utilise `1 + 8 = 9`.

## Les 16 masques

| Masque | Binaire | Connexions | Suffixe |
|---:|---:|---|---|
| 0 | `0000` | isolée | `isolated` |
| 1 | `0001` | nord | `n` |
| 2 | `0010` | est | `e` |
| 3 | `0011` | nord, est | `ne` |
| 4 | `0100` | sud | `s` |
| 5 | `0101` | nord, sud | `ns` |
| 6 | `0110` | est, sud | `es` |
| 7 | `0111` | nord, est, sud | `nes` |
| 8 | `1000` | ouest | `w` |
| 9 | `1001` | nord, ouest | `nw` |
| 10 | `1010` | est, ouest | `ew` |
| 11 | `1011` | nord, est, ouest | `new` |
| 12 | `1100` | sud, ouest | `sw` |
| 13 | `1101` | nord, sud, ouest | `nsw` |
| 14 | `1110` | est, sud, ouest | `esw` |
| 15 | `1111` | quatre directions | `nesw` |

Les diagonales ne modifient jamais le sprite.

## Organisation des fichiers

```text
assets/connected/
├── data/                 16 sprites rouges
├── energy/               16 sprites jaunes
├── device/               16 sprites bleus
├── resource/             16 sprites verts
├── connected_atlas.png   atlas transparent : 16 colonnes × 4 lignes
├── connected_preview.png planche lisible avec numéros de masques
└── connected_atlas.json  dimensions, lignes et noms des fichiers
```

Chaque PNG individuel mesure 48 × 48 pixels. L'atlas mesure 768 × 192 pixels.
Pygame réduit les tuiles à 36 × 36 au chargement pour correspondre au plateau.

## Calcul dans le moteur

`Board.connection_mask(x, y)` examine les quatre voisins :

```python
for dx, dy, bit in ((0, -1, 1), (1, 0, 2), (0, 1, 4), (-1, 0, 8)):
    if le_voisin_est_identique:
        mask |= bit
```

L'opérateur `|` active le bit sans modifier ceux qui étaient déjà présents.
`Renderer.draw_board` utilise ensuite la paire `(type, masque)` comme clé dans
le dictionnaire `connected_sprites`.

Les deux éléments d'une paire active se connectent aussi lorsqu'ils ont le même
type. Pendant une chute après explosion, la forme finale apparaît à l'approche
de la position d'arrivée.

## Régénération

Après modification d'un noyau ou d'une matière de liaison :

```bash
python tools/generate_connected_sprites.py
```

Le script recrée les 64 fichiers, l'atlas, l'aperçu et le manifeste. Il ne
dépend d'aucun asset du jeu de référence : celui-ci sert uniquement à expliquer
le principe général des connexions.

