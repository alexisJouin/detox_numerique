"""Génère les 64 sprites connectés de Détox Numérique.

Chaque cellule possède quatre bits de voisinage :

    1 = nord, 2 = est, 4 = sud, 8 = ouest

Les 16 valeurs de 0 à 15 couvrent donc toutes les combinaisons possibles. Le
script combine les quatre créatures de ``eco_bits_atlas.png`` avec les matières
de ``connector_materials.png``. Il produit les fichiers individuels, un atlas
transparent et une planche de prévisualisation.

Commande depuis la racine du projet :

    python tools/generate_connected_sprites.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame


ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUTPUT = ASSETS / "connected"
TILE_SIZE = 48

NORTH = 1
EAST = 2
SOUTH = 4
WEST = 8

KINDS = {
    1: ("data", (255, 92, 112)),
    2: ("energy", (255, 205, 74)),
    3: ("device", (69, 190, 255)),
    4: ("resource", (83, 218, 126)),
}


def alpha_bounds(surface: pygame.Surface) -> pygame.Rect:
    """Rectangle englobant toutes les composantes opaques d'une surface."""

    rectangles = pygame.mask.from_surface(surface, 20).get_bounding_rects()
    if not rectangles:
        return surface.get_rect()
    bounds = rectangles[0].copy()
    for rectangle in rectangles[1:]:
        bounds.union_ip(rectangle)
    bounds.inflate_ip(12, 12)
    return bounds.clip(surface.get_rect())


def quadrants(atlas: pygame.Surface) -> dict[int, pygame.Surface]:
    """Découpe un atlas 2×2 dans l'ordre des quatre types du jeu."""

    half_w = atlas.get_width() // 2
    half_h = atlas.get_height() // 2
    areas = {
        1: pygame.Rect(0, 0, half_w, half_h),
        2: pygame.Rect(half_w, 0, atlas.get_width() - half_w, half_h),
        3: pygame.Rect(0, half_h, half_w, atlas.get_height() - half_h),
        4: pygame.Rect(half_w, half_h, atlas.get_width() - half_w, atlas.get_height() - half_h),
    }
    result: dict[int, pygame.Surface] = {}
    for kind, area in areas.items():
        quadrant = atlas.subsurface(area).copy()
        result[kind] = quadrant.subsurface(alpha_bounds(quadrant)).copy()
    return result


def scaled_inside(surface: pygame.Surface, maximum: int) -> pygame.Surface:
    """Redimensionne en conservant les proportions."""

    factor = min(maximum / surface.get_width(), maximum / surface.get_height())
    size = (
        max(1, round(surface.get_width() * factor)),
        max(1, round(surface.get_height() * factor)),
    )
    return pygame.transform.smoothscale(surface, size)


def draw_connector_base(
    tile: pygame.Surface,
    mask: int,
    color: tuple[int, int, int],
) -> None:
    """Dessine une sous-couche continue garantissant des bords jointifs."""

    dark = (10, 27, 43, 255)
    inner = (*color, 255)
    center = TILE_SIZE // 2
    if mask & NORTH:
        pygame.draw.rect(tile, dark, (center - 8, 0, 16, center + 1))
        pygame.draw.rect(tile, inner, (center - 5, 0, 10, center + 1))
    if mask & EAST:
        pygame.draw.rect(tile, dark, (center, center - 8, center, 16))
        pygame.draw.rect(tile, inner, (center, center - 5, center, 10))
    if mask & SOUTH:
        pygame.draw.rect(tile, dark, (center - 8, center, 16, center))
        pygame.draw.rect(tile, inner, (center - 5, center, 10, center))
    if mask & WEST:
        pygame.draw.rect(tile, dark, (0, center - 8, center + 1, 16))
        pygame.draw.rect(tile, inner, (0, center - 5, center + 1, 10))


def add_material_arms(
    tile: pygame.Surface,
    mask: int,
    horizontal: pygame.Surface,
) -> None:
    """Pose la matière générée sur les directions présentes dans le masque."""

    horizontal = pygame.transform.smoothscale(horizontal, (TILE_SIZE, 16))
    vertical = pygame.transform.rotate(horizontal, 90)
    half = TILE_SIZE // 2
    y = half - horizontal.get_height() // 2
    x = half - vertical.get_width() // 2
    if mask & WEST:
        tile.blit(horizontal, (0, y), pygame.Rect(0, 0, half + 1, 16))
    if mask & EAST:
        tile.blit(
            horizontal,
            (half, y),
            pygame.Rect(half, 0, TILE_SIZE - half, 16),
        )
    if mask & NORTH:
        tile.blit(vertical, (x, 0), pygame.Rect(0, 0, 16, half + 1))
    if mask & SOUTH:
        tile.blit(
            vertical,
            (x, half),
            pygame.Rect(0, half, 16, TILE_SIZE - half),
        )


def build_sprite(
    kind: int,
    mask: int,
    core: pygame.Surface,
    material: pygame.Surface,
) -> pygame.Surface:
    """Assemble un sprite complet pour un type et un masque."""

    tile = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
    color = KINDS[kind][1]
    draw_connector_base(tile, mask, color)
    add_material_arms(tile, mask, material)

    # Une cellule connectée réduit légèrement son noyau : les bras deviennent
    # alors nettement visibles et l'ensemble paraît réellement fusionné.
    outer_radius = 18 if mask == 0 else 15
    inner_radius = 16 if mask == 0 else 13
    core_size = 35 if mask == 0 else 29
    pygame.draw.circle(tile, (8, 24, 38, 245), (24, 24), outer_radius)
    pygame.draw.circle(tile, (*color, 105), (24, 24), inner_radius)
    core_scaled = scaled_inside(core, core_size)
    tile.blit(core_scaled, core_scaled.get_rect(center=(24, 24)))
    return tile


def mask_name(mask: int) -> str:
    if mask == 0:
        return "isolated"
    letters = ""
    for bit, letter in ((NORTH, "n"), (EAST, "e"), (SOUTH, "s"), (WEST, "w")):
        if mask & bit:
            letters += letter
    return letters


def main() -> None:
    pygame.init()
    pygame.display.set_mode((1, 1))
    OUTPUT.mkdir(parents=True, exist_ok=True)

    cores = quadrants(pygame.image.load(str(ASSETS / "eco_bits_atlas.png")).convert_alpha())
    materials = quadrants(
        pygame.image.load(str(ASSETS / "connector_materials.png")).convert_alpha()
    )

    atlas = pygame.Surface((16 * TILE_SIZE, 4 * TILE_SIZE), pygame.SRCALPHA)
    preview = pygame.Surface((16 * TILE_SIZE + 96, 4 * TILE_SIZE + 62))
    preview.fill((10, 34, 48))
    font = pygame.font.SysFont("consolas", 14, bold=True)
    small = pygame.font.SysFont("consolas", 11)
    manifest: dict[str, object] = {
        "tile_size": TILE_SIZE,
        "mask_bits": {"north": NORTH, "east": EAST, "south": SOUTH, "west": WEST},
        "atlas": "connected_atlas.png",
        "types": {},
    }

    for row, (kind, (slug, _color)) in enumerate(KINDS.items()):
        kind_dir = OUTPUT / slug
        kind_dir.mkdir(exist_ok=True)
        entries: list[dict[str, object]] = []
        for mask in range(16):
            sprite = build_sprite(kind, mask, cores[kind], materials[kind])
            name = f"{slug}_{mask:02d}_{mask_name(mask)}.png"
            pygame.image.save(sprite, str(kind_dir / name))
            atlas.blit(sprite, (mask * TILE_SIZE, row * TILE_SIZE))
            preview.blit(sprite, (92 + mask * TILE_SIZE, 42 + row * TILE_SIZE))
            entries.append({"mask": mask, "name": mask_name(mask), "file": f"{slug}/{name}"})
        label = font.render(slug.upper(), True, KINDS[kind][1])
        preview.blit(label, (8, 42 + row * TILE_SIZE + 16))
        manifest["types"][str(kind)] = {"slug": slug, "row": row, "sprites": entries}

    for mask in range(16):
        label = small.render(f"{mask:02d}", True, (190, 214, 218))
        preview.blit(label, label.get_rect(center=(92 + mask * TILE_SIZE + 24, 21)))

    pygame.image.save(atlas, str(OUTPUT / "connected_atlas.png"))
    pygame.image.save(preview, str(OUTPUT / "connected_preview.png"))
    with (OUTPUT / "connected_atlas.json").open("w", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)

    print("64 sprites individuels générés")
    print(f"Atlas : {OUTPUT / 'connected_atlas.png'}")
    print(f"Aperçu : {OUTPUT / 'connected_preview.png'}")
    pygame.quit()


if __name__ == "__main__":
    main()
