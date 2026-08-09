"""Rendu Pygame entièrement procédural."""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING

import pygame

from .config import (
    ACCENT,
    BACKGROUND_BOTTOM,
    BACKGROUND_TOP,
    BOARD_HEIGHT,
    BOARD_WIDTH,
    CELL_COLORS,
    CELL_LABELS,
    CELL_SIZE,
    GARBAGE,
    GRID_LINE,
    PANEL,
    PANEL_LIGHT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TEXT,
    TEXT_MUTED,
    WARNING,
)
from .core import Pair
from .player import PlayerState

if TYPE_CHECKING:
    from .match import GarbageFlight


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], ratio: float) -> tuple[int, int, int]:
    return tuple(int(x + (y - x) * ratio) for x, y in zip(a, b))


class Renderer:
    """Regroupe les fonctions d'affichage afin d'alléger la boucle principale."""

    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.font_small = pygame.font.SysFont("arial", 17)
        self.font = pygame.font.SysFont("arial", 23)
        self.font_bold = pygame.font.SysFont("arial", 24, bold=True)
        self.font_title = pygame.font.SysFont("arial", 54, bold=True)
        self.font_big = pygame.font.SysFont("arial", 34, bold=True)
        self.cell_font = pygame.font.SysFont("arial", 18, bold=True)
        self.background = self._build_background()
        self.sprites = self._load_sprites()
        self.connected_sprites = self._load_connected_sprites()

    def _load_sprites(self) -> dict[int, pygame.Surface]:
        """Découpe l'atlas 2×2 et recadre chaque créature sur son alpha.

        Le jeu reste fonctionnel sans l'atlas grâce au rendu procédural de
        ``draw_cell``. Cette tolérance est pratique lorsque les élèves copient
        uniquement les fichiers Python.
        """

        atlas_path = Path(__file__).resolve().parent.parent / "assets" / "eco_bits_atlas.png"
        if not atlas_path.exists():
            return {}
        try:
            atlas = pygame.image.load(str(atlas_path)).convert_alpha()
        except pygame.error:
            return {}

        half_w = atlas.get_width() // 2
        half_h = atlas.get_height() // 2
        quadrants = {
            1: pygame.Rect(0, 0, half_w, half_h),
            2: pygame.Rect(half_w, 0, atlas.get_width() - half_w, half_h),
            3: pygame.Rect(0, half_h, half_w, atlas.get_height() - half_h),
            4: pygame.Rect(half_w, half_h, atlas.get_width() - half_w, atlas.get_height() - half_h),
        }
        sprites: dict[int, pygame.Surface] = {}
        for kind, quadrant in quadrants.items():
            source = atlas.subsurface(quadrant).copy()
            rectangles = pygame.mask.from_surface(source, 20).get_bounding_rects()
            if not rectangles:
                continue
            bounds = rectangles[0].copy()
            for rectangle in rectangles[1:]:
                bounds.union_ip(rectangle)
            bounds.inflate_ip(18, 18)
            bounds.clamp_ip(source.get_rect())
            cropped = source.subsurface(bounds).copy()
            factor = min(32 / cropped.get_width(), 32 / cropped.get_height())
            size = (
                max(1, round(cropped.get_width() * factor)),
                max(1, round(cropped.get_height() * factor)),
            )
            sprites[kind] = pygame.transform.smoothscale(cropped, size)
        return sprites

    def _load_connected_sprites(self) -> dict[tuple[int, int], pygame.Surface]:
        """Charge l'atlas de 4 lignes × 16 masques produit par l'outil V3."""

        atlas_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "connected"
            / "connected_atlas.png"
        )
        if not atlas_path.exists():
            return {}
        try:
            atlas = pygame.image.load(str(atlas_path)).convert_alpha()
        except pygame.error:
            return {}
        source_size = 48
        if atlas.get_width() < 16 * source_size or atlas.get_height() < 4 * source_size:
            return {}
        result: dict[tuple[int, int], pygame.Surface] = {}
        for kind in range(1, 5):
            for link_mask in range(16):
                area = pygame.Rect(
                    link_mask * source_size,
                    (kind - 1) * source_size,
                    source_size,
                    source_size,
                )
                tile = atlas.subsurface(area).copy()
                result[(kind, link_mask)] = pygame.transform.smoothscale(
                    tile,
                    (CELL_SIZE, CELL_SIZE),
                )
        return result

    def _build_background(self) -> pygame.Surface:
        surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        for y in range(SCREEN_HEIGHT):
            ratio = y / max(1, SCREEN_HEIGHT - 1)
            pygame.draw.line(
                surface,
                _mix(BACKGROUND_TOP, BACKGROUND_BOTTOM, ratio),
                (0, y),
                (SCREEN_WIDTH, y),
            )
        # Quelques pistes de circuit imprimé stylisées.
        circuit = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for index in range(9):
            y = 70 + index * 76
            offset = 40 if index % 2 else 0
            pygame.draw.lines(
                circuit,
                (56, 230, 177, 24),
                False,
                [(0, y), (110 + offset, y), (150 + offset, y + 30), (270 + offset, y + 30)],
                2,
            )
            pygame.draw.circle(circuit, (56, 230, 177, 38), (275 + offset, y + 30), 4)
        surface.blit(circuit, (0, 0))
        return surface

    def text(
        self,
        message: str,
        position: tuple[int, int],
        *,
        font: pygame.font.Font | None = None,
        color: tuple[int, int, int] = TEXT,
        center: bool = False,
    ) -> pygame.Rect:
        rendered = (font or self.font).render(message, True, color)
        rect = rendered.get_rect()
        if center:
            rect.center = position
        else:
            rect.topleft = position
        self.screen.blit(rendered, rect)
        return rect


    def wrapped_text(
        self,
        message: str,
        rect: pygame.Rect,
        *,
        color: tuple[int, int, int] = TEXT_MUTED,
        line_height: int = 24,
        center: bool = False,
    ) -> None:
        words = message.split()
        lines: list[str] = []
        current = ""
        for word in words:
            trial = f"{current} {word}".strip()
            if self.font_small.size(trial)[0] <= rect.width:
                current = trial
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        for index, line in enumerate(lines):
            pos = (rect.centerx, rect.y + index * line_height) if center else (rect.x, rect.y + index * line_height)
            self.text(line, pos, font=self.font_small, color=color, center=center)

    def begin(self) -> None:
        self.screen.blit(self.background, (0, 0))

    def draw_cell(
        self,
        kind: int,
        x: float,
        y: float,
        *,
        ghost: bool = False,
        scale: float = 1.0,
        alpha: int = 255,
        link_mask: int = 0,
    ) -> None:
        x = int(round(x))
        y = int(round(y))
        color = CELL_COLORS[kind]
        margin = 4
        rect = pygame.Rect(x + margin, y + margin, CELL_SIZE - 2 * margin, CELL_SIZE - 2 * margin)

        connected = self.connected_sprites.get((kind, link_mask))
        if connected is not None:
            if not ghost and abs(scale - 1.0) < 0.001 and alpha == 255:
                self.screen.blit(connected, (x, y))
                return
            transformed = connected.copy()
            if abs(scale - 1.0) >= 0.001:
                side = max(1, int(CELL_SIZE * scale))
                transformed = pygame.transform.smoothscale(transformed, (side, side))
            transformed.set_alpha(62 if ghost else alpha)
            self.screen.blit(transformed, transformed.get_rect(center=rect.center))
            if ghost:
                pygame.draw.circle(self.screen, (*color, 88), rect.center, CELL_SIZE // 2 - 3, 2)
            return

        sprite = self.sprites.get(kind)
        if sprite is not None:
            if not ghost and abs(scale - 1.0) < 0.001 and alpha == 255:
                pygame.draw.circle(
                    self.screen,
                    _mix((7, 20, 29), color, 0.22),
                    rect.center,
                    CELL_SIZE // 2 - 2,
                )
                self.screen.blit(sprite, sprite.get_rect(center=rect.center))
                return
            layer = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
            halo_alpha = 38 if not ghost else 18
            pygame.draw.circle(
                layer,
                (*color, halo_alpha),
                (CELL_SIZE // 2, CELL_SIZE // 2),
                CELL_SIZE // 2 - 2,
            )
            width = max(1, int(sprite.get_width() * scale))
            height = max(1, int(sprite.get_height() * scale))
            transformed = (
                sprite.copy()
                if width == sprite.get_width() and height == sprite.get_height()
                else pygame.transform.smoothscale(sprite, (width, height))
            )
            transformed.set_alpha(68 if ghost else alpha)
            layer.blit(transformed, transformed.get_rect(center=(CELL_SIZE // 2, CELL_SIZE // 2)))
            if ghost:
                pygame.draw.circle(
                    layer,
                    (*color, 88),
                    (CELL_SIZE // 2, CELL_SIZE // 2),
                    CELL_SIZE // 2 - 3,
                    2,
                )
            self.screen.blit(layer, (x, y))
            return

        if ghost:
            layer = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
            pygame.draw.circle(layer, (*color, 72), (CELL_SIZE // 2, CELL_SIZE // 2), CELL_SIZE // 2 - 5, 2)
            self.screen.blit(layer, (x, y))
            return

        procedural = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
        local_rect = pygame.Rect(margin, margin, CELL_SIZE - 2 * margin, CELL_SIZE - 2 * margin)
        if kind == GARBAGE:
            pygame.draw.rect(procedural, color, local_rect, border_radius=7)
            pygame.draw.rect(procedural, (178, 190, 194), local_rect, 2, border_radius=7)
        else:
            pygame.draw.circle(procedural, color, local_rect.center, local_rect.width // 2)
            shine = _mix(color, (255, 255, 255), 0.55)
            pygame.draw.circle(procedural, shine, (local_rect.x + 9, local_rect.y + 8), 4)
            shadow = _mix(color, (0, 0, 0), 0.32)
            pygame.draw.arc(procedural, shadow, local_rect.inflate(-3, -3), 0.1, 2.3, 3)
        label = self.cell_font.render(CELL_LABELS[kind], True, (10, 28, 34))
        procedural.blit(label, label.get_rect(center=local_rect.center))
        if scale != 1.0:
            side = max(1, int(CELL_SIZE * scale))
            procedural = pygame.transform.smoothscale(procedural, (side, side))
        procedural.set_alpha(alpha)
        self.screen.blit(procedural, procedural.get_rect(center=rect.center))

    def _draw_pair(self, pair: Pair | None, board_x: int, board_y: int, *, ghost: bool = False) -> None:
        if pair is None:
            return
        cells = list(pair.cells())
        masks = [0, 0]
        if cells[0][2] == cells[1][2]:
            dx = cells[1][0] - cells[0][0]
            dy = cells[1][1] - cells[0][1]
            direction_bits = {(0, -1): (1, 4), (1, 0): (2, 8), (0, 1): (4, 1), (-1, 0): (8, 2)}
            if (dx, dy) in direction_bits:
                masks[0], masks[1] = direction_bits[(dx, dy)]
        for index, (x, y, kind) in enumerate(cells):
            if y < 0:
                continue
            self.draw_cell(
                kind,
                board_x + x * CELL_SIZE,
                board_y + y * CELL_SIZE,
                ghost=ghost,
                link_mask=masks[index],
            )

    def draw_board(
        self,
        player: PlayerState,
        board_x: int,
        board_y: int,
        accent: tuple[int, int, int],
        incoming: int = 0,
    ) -> None:
        board_w = BOARD_WIDTH * CELL_SIZE
        board_h = BOARD_HEIGHT * CELL_SIZE
        panel = pygame.Rect(board_x - 30, board_y - 84, board_w + 60, board_h + 142)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=18)
        pygame.draw.rect(self.screen, accent, panel, 2, border_radius=18)
        self.text(player.name, (panel.centerx, panel.y + 24), font=self.font_bold, center=True)
        self.text(f"Score : {player.score}", (board_x, board_y - 40), font=self.font_small, color=TEXT_MUTED)
        incoming_text = f" (+{incoming})" if incoming else ""
        self.text(
            f"Déchets : {player.pending_garbage}{incoming_text}",
            (board_x + 112, board_y - 40),
            font=self.font_small,
            color=WARNING,
        )

        grid_rect = pygame.Rect(board_x, board_y, board_w, board_h)
        pygame.draw.rect(self.screen, (7, 20, 29), grid_rect, border_radius=7)
        hidden: set[tuple[int, int]] = set()
        if player.resolution_phase == "falling":
            hidden = {(move.x, move.to_y) for move in player.fall_moves}
        elif player.resolution_phase == "exploding":
            hidden = player.exploding_colored | player.exploding_garbage
        for y in range(BOARD_HEIGHT):
            for x in range(BOARD_WIDTH):
                rect = pygame.Rect(board_x + x * CELL_SIZE, board_y + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(self.screen, GRID_LINE, rect, 1)
                kind = player.board.grid[y][x]
                if kind and (x, y) not in hidden:
                    self.draw_cell(
                        kind,
                        rect.x,
                        rect.y,
                        link_mask=player.board.connection_mask(x, y),
                    )

        if player.resolution_phase == "falling":
            self._draw_falling_cells(player, board_x, board_y)
        elif player.resolution_phase == "exploding":
            self._draw_explosions(player, board_x, board_y)

        # Ligne d'alerte : si elle est encombrée, le débordement approche.
        pygame.draw.line(self.screen, WARNING, (board_x, board_y + 2 * CELL_SIZE), (board_x + board_w, board_y + 2 * CELL_SIZE), 2)
        self._draw_pair(player.ghost_pair(), board_x, board_y, ghost=True)
        self._draw_pair(player.active, board_x, board_y)

        next_y = board_y + board_h + 18
        self.text("SUIVANT", (board_x, next_y + 5), font=self.font_small, color=TEXT_MUTED)
        first, second = player.next_kinds
        self.draw_cell(first, board_x + 78, next_y - 3)
        self.draw_cell(second, board_x + 112, next_y - 3)
        if player.visible_chain >= 2:
            self.text(f"CHAÎNE ×{player.visible_chain}", (board_x + board_w - 3, next_y + 12), font=self.font_small, color=ACCENT, center=True)

    def _draw_falling_cells(
        self,
        player: PlayerState,
        board_x: int,
        board_y: int,
    ) -> None:
        progress = player.animation_progress
        old_clip = self.screen.get_clip()
        self.screen.set_clip(
            pygame.Rect(
                board_x,
                board_y,
                BOARD_WIDTH * CELL_SIZE,
                BOARD_HEIGHT * CELL_SIZE,
            )
        )
        for move in player.fall_moves:
            delay = (move.x % 3) * 0.035
            local = max(0.0, min(1.0, (progress - delay) / (1.0 - delay)))
            eased = 1.0 - (1.0 - local) ** 3
            current_y = move.from_y + (move.to_y - move.from_y) * eased
            self.draw_cell(
                move.kind,
                board_x + move.x * CELL_SIZE,
                board_y + current_y * CELL_SIZE,
                scale=1.0 + 0.08 * math.sin(local * math.pi),
                link_mask=(
                    player.board.connection_mask(move.x, move.to_y)
                    if local >= 0.72
                    else 0
                ),
            )
        self.screen.set_clip(old_clip)

    def _draw_explosions(
        self,
        player: PlayerState,
        board_x: int,
        board_y: int,
    ) -> None:
        progress = player.animation_progress
        all_cells = player.exploding_colored | player.exploding_garbage
        for x, y in all_cells:
            kind = player.board.grid[y][x]
            if progress < 0.55:
                scale = 1.0 + 0.28 * math.sin(progress / 0.55 * math.pi)
                alpha = 255
            else:
                scale = max(0.05, (1.0 - progress) / 0.45)
                alpha = max(0, int(255 * (1.0 - progress) / 0.45))
            self.draw_cell(
                kind,
                board_x + x * CELL_SIZE,
                board_y + y * CELL_SIZE,
                scale=scale,
                alpha=alpha,
                link_mask=player.board.connection_mask(x, y),
            )

            center_x = board_x + x * CELL_SIZE + CELL_SIZE // 2
            center_y = board_y + y * CELL_SIZE + CELL_SIZE // 2
            color = CELL_COLORS[kind]
            # Les particules sont déterministes : aucune allocation d'objet ni
            # générateur aléatoire dans la boucle d'affichage.
            for particle in range(6):
                angle = particle * math.tau / 6 + (x * 0.73 + y * 0.41)
                distance = 5 + 27 * progress
                px = int(center_x + math.cos(angle) * distance)
                py = int(center_y + math.sin(angle) * distance)
                radius = max(1, int(4 * (1.0 - progress)))
                pygame.draw.circle(self.screen, color, (px, py), radius)

        if player.resolution_chain >= 2 and progress < 0.82:
            flash = self.font_big.render(f"CHAÎNE ×{player.resolution_chain}", True, ACCENT)
            flash.set_alpha(max(0, int(255 * (1.0 - progress / 0.82))))
            self.screen.blit(
                flash,
                flash.get_rect(
                    center=(
                        board_x + BOARD_WIDTH * CELL_SIZE // 2,
                        board_y + BOARD_HEIGHT * CELL_SIZE // 2,
                    )
                ),
            )

    def draw_garbage_flights(self, flights: list["GarbageFlight"]) -> None:
        """Dessine les déchets sur une trajectoire en cloche entre plateaux."""

        for flight in flights:
            start = (388, 130) if flight.from_side == "left" else (892, 130)
            end = (892, 130) if flight.from_side == "left" else (388, 130)
            visible_count = min(8, flight.amount)
            leader_position: tuple[int, int] | None = None
            for index in range(visible_count):
                delay = index * 0.045
                local = max(0.0, min(1.0, (flight.progress - delay) / (1.0 - delay)))
                if flight.progress < delay:
                    continue
                x = start[0] + (end[0] - start[0]) * local
                y = start[1] + (end[1] - start[1]) * local - 92 * math.sin(math.pi * local)
                y += math.sin(local * math.tau * 2 + index) * 5
                position = (int(x), int(y + index % 2 * 5))
                if index == 0:
                    leader_position = position
                radius = 9 if index == 0 else 7
                pygame.draw.circle(self.screen, (74, 88, 98), position, radius + 3)
                pygame.draw.circle(self.screen, (158, 171, 177), position, radius)
                pygame.draw.circle(self.screen, (225, 235, 236), (position[0] - 3, position[1] - 3), 2)
                pygame.draw.line(
                    self.screen,
                    (53, 63, 70),
                    (position[0] - 4, position[1] + 3),
                    (position[0] + 4, position[1] - 3),
                    2,
                )
            if flight.amount > visible_count and leader_position is not None:
                badge = self.font_small.render(f"×{flight.amount}", True, TEXT)
                badge_rect = badge.get_rect(midleft=(leader_position[0] + 13, leader_position[1]))
                pygame.draw.rect(self.screen, PANEL, badge_rect.inflate(8, 4), border_radius=7)
                self.screen.blit(badge, badge_rect)

    def draw_portrait(
        self,
        center: tuple[int, int],
        color: tuple[int, int, int],
        level: int,
    ) -> None:
        """Petit antagoniste procédural : original et sans fichier image."""

        x, y = center
        pulse = 3 + int(math.sin(pygame.time.get_ticks() / 250) * 2)
        pygame.draw.circle(self.screen, _mix(color, (0, 0, 0), 0.45), (x, y + 7), 59)
        pygame.draw.circle(self.screen, color, (x, y), 55)
        pygame.draw.rect(self.screen, PANEL_LIGHT, (x - 38, y - 24, 76, 50), border_radius=15)
        eye_y = y - 4
        pygame.draw.circle(self.screen, TEXT, (x - 18, eye_y), 10)
        pygame.draw.circle(self.screen, TEXT, (x + 18, eye_y), 10)
        pygame.draw.circle(self.screen, (10, 24, 31), (x - 18 + pulse // 2, eye_y), 4)
        pygame.draw.circle(self.screen, (10, 24, 31), (x + 18 - pulse // 2, eye_y), 4)
        pygame.draw.arc(self.screen, WARNING, (x - 22, y + 2, 44, 30), math.pi, math.tau, 3)
        self.text(str(level), (x, y + 42), font=self.font_small, color=(10, 24, 31), center=True)

    def card(self, rect: pygame.Rect, *, border: tuple[int, int, int] = PANEL_LIGHT) -> None:
        pygame.draw.rect(self.screen, PANEL, rect, border_radius=18)
        pygame.draw.rect(self.screen, border, rect, 2, border_radius=18)
