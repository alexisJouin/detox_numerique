"""Rendu Pygame entièrement procédural."""

from __future__ import annotations

import math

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

    def draw_cell(self, kind: int, x: int, y: int, *, ghost: bool = False) -> None:
        color = CELL_COLORS[kind]
        margin = 4
        rect = pygame.Rect(x + margin, y + margin, CELL_SIZE - 2 * margin, CELL_SIZE - 2 * margin)
        if ghost:
            layer = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
            pygame.draw.circle(layer, (*color, 72), (CELL_SIZE // 2, CELL_SIZE // 2), CELL_SIZE // 2 - 5, 2)
            self.screen.blit(layer, (x, y))
            return

        if kind == GARBAGE:
            pygame.draw.rect(self.screen, color, rect, border_radius=7)
            pygame.draw.rect(self.screen, (178, 190, 194), rect, 2, border_radius=7)
        else:
            pygame.draw.circle(self.screen, color, rect.center, rect.width // 2)
            shine = _mix(color, (255, 255, 255), 0.55)
            pygame.draw.circle(self.screen, shine, (rect.x + 9, rect.y + 8), 4)
            shadow = _mix(color, (0, 0, 0), 0.32)
            pygame.draw.arc(self.screen, shadow, rect.inflate(-3, -3), 0.1, 2.3, 3)
        label = self.cell_font.render(CELL_LABELS[kind], True, (10, 28, 34))
        self.screen.blit(label, label.get_rect(center=rect.center))

    def _draw_pair(self, pair: Pair | None, board_x: int, board_y: int, *, ghost: bool = False) -> None:
        if pair is None:
            return
        for x, y, kind in pair.cells():
            if y < 0:
                continue
            self.draw_cell(kind, board_x + x * CELL_SIZE, board_y + y * CELL_SIZE, ghost=ghost)

    def draw_board(
        self,
        player: PlayerState,
        board_x: int,
        board_y: int,
        accent: tuple[int, int, int],
    ) -> None:
        board_w = BOARD_WIDTH * CELL_SIZE
        board_h = BOARD_HEIGHT * CELL_SIZE
        panel = pygame.Rect(board_x - 30, board_y - 84, board_w + 60, board_h + 142)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=18)
        pygame.draw.rect(self.screen, accent, panel, 2, border_radius=18)
        self.text(player.name, (panel.centerx, panel.y + 24), font=self.font_bold, center=True)
        self.text(f"Score : {player.score}", (board_x, board_y - 40), font=self.font_small, color=TEXT_MUTED)
        self.text(f"Déchets : {player.pending_garbage}", (board_x + 112, board_y - 40), font=self.font_small, color=WARNING)

        grid_rect = pygame.Rect(board_x, board_y, board_w, board_h)
        pygame.draw.rect(self.screen, (7, 20, 29), grid_rect, border_radius=7)
        for y in range(BOARD_HEIGHT):
            for x in range(BOARD_WIDTH):
                rect = pygame.Rect(board_x + x * CELL_SIZE, board_y + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(self.screen, GRID_LINE, rect, 1)
                kind = player.board.grid[y][x]
                if kind:
                    self.draw_cell(kind, rect.x, rect.y)

        # Ligne d'alerte : si elle est encombrée, le débordement approche.
        pygame.draw.line(self.screen, WARNING, (board_x, board_y + 2 * CELL_SIZE), (board_x + board_w, board_y + 2 * CELL_SIZE), 2)
        self._draw_pair(player.ghost_pair(), board_x, board_y, ghost=True)
        self._draw_pair(player.active, board_x, board_y)

        next_y = board_y + board_h + 18
        self.text("SUIVANT", (board_x, next_y + 5), font=self.font_small, color=TEXT_MUTED)
        first, second = player.next_kinds
        self.draw_cell(first, board_x + 78, next_y - 3)
        self.draw_cell(second, board_x + 112, next_y - 3)
        if player.last_chain >= 2:
            self.text(f"CHAÎNE ×{player.last_chain}", (board_x + board_w - 3, next_y + 12), font=self.font_small, color=ACCENT, center=True)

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

