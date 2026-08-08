"""Boucle Pygame et gestion des écrans."""

from __future__ import annotations

import sys

import pygame

from .config import (
    ACCENT,
    CAMPAIGN,
    FPS,
    PANEL,
    PANEL_LIGHT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TEXT,
    TEXT_MUTED,
    WARNING,
)
from .match import Match
from .ui import Renderer


class GameApp:
    """Application principale organisée comme une petite machine à états."""

    MENU = "menu"
    HELP = "help"
    PLAY = "play"
    RESULT = "result"
    COMPLETE = "complete"

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Détox Numérique V2 — Bataille des éco-bits")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.renderer = Renderer(self.screen)

        self.scene = self.MENU
        self.menu_items = (
            "Campagne — 13 niveaux",
            "Duel local — 2 joueurs",
            "Règles et commandes",
            "Quitter",
        )
        self.menu_index = 0
        self.campaign_index = 0
        self.match: Match | None = None
        self.paused = False
        self.running = True

    def start_campaign_level(self) -> None:
        if self.campaign_index >= len(CAMPAIGN):
            self.scene = self.COMPLETE
            self.match = None
            return
        self.match = Match(opponent=CAMPAIGN[self.campaign_index])
        self.scene = self.PLAY
        self.paused = False

    def start_local(self) -> None:
        self.match = Match()
        self.scene = self.PLAY
        self.paused = False

    def handle_menu_key(self, key: int) -> None:
        if key in (pygame.K_UP, pygame.K_z):
            self.menu_index = (self.menu_index - 1) % len(self.menu_items)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.menu_index = (self.menu_index + 1) % len(self.menu_items)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.menu_index == 0:
                self.campaign_index = 0
                self.start_campaign_level()
            elif self.menu_index == 1:
                self.start_local()
            elif self.menu_index == 2:
                self.scene = self.HELP
            else:
                self.running = False

    def handle_play_key(self, key: int) -> None:
        assert self.match is not None
        if key == pygame.K_ESCAPE:
            self.scene = self.MENU
            return
        if key == pygame.K_p:
            self.paused = not self.paused
            return
        if self.paused:
            return

        # Joueur 1 — disposition AZERTY.
        left_actions = {
            pygame.K_q: "left",
            pygame.K_d: "right",
            pygame.K_a: "rotate_ccw",
            pygame.K_e: "rotate_cw",
            pygame.K_SPACE: "drop",
        }
        # Joueur 2 — flèches + N/M + Entrée.
        right_actions = {
            pygame.K_LEFT: "left",
            pygame.K_RIGHT: "right",
            pygame.K_n: "rotate_ccw",
            pygame.K_m: "rotate_cw",
            pygame.K_RETURN: "drop",
        }
        if key in left_actions:
            self.match.command("left", left_actions[key])
        elif key in right_actions:
            self.match.command("right", right_actions[key])

    def handle_result_key(self, key: int) -> None:
        assert self.match is not None
        if key == pygame.K_ESCAPE:
            self.scene = self.MENU
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.match.mode == "local":
                self.start_local()
            elif self.match.winner == "left":
                self.campaign_index += 1
                self.start_campaign_level()
            else:
                self.start_campaign_level()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type != pygame.KEYDOWN:
            return
        elif self.scene == self.MENU:
            self.handle_menu_key(event.key)
        elif self.scene == self.HELP:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.scene = self.MENU
        elif self.scene == self.PLAY:
            self.handle_play_key(event.key)
        elif self.scene == self.RESULT:
            self.handle_result_key(event.key)
        elif self.scene == self.COMPLETE:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self.scene = self.MENU

    def update(self, dt: float) -> None:
        if self.scene != self.PLAY or self.paused or self.match is None:
            return
        keys = pygame.key.get_pressed()
        soft_left = keys[pygame.K_s]
        soft_right = keys[pygame.K_DOWN]
        self.match.update(dt, soft_left, soft_right)
        if self.match.finished:
            self.scene = self.RESULT

    def draw_logo(self, y: int = 62) -> None:
        self.renderer.text(
            "DÉTOX NUMÉRIQUE",
            (SCREEN_WIDTH // 2, y),
            font=self.renderer.font_title,
            color=ACCENT,
            center=True,
        )
        self.renderer.text(
            "Bataille des éco-bits",
            (SCREEN_WIDTH // 2, y + 47),
            font=self.renderer.font_big,
            center=True,
        )

    def draw_menu(self) -> None:
        self.renderer.begin()
        self.draw_logo(100)
        self.renderer.text(
            "Aligne 4 polluants, déclenche des chaînes et nettoie le réseau.",
            (SCREEN_WIDTH // 2, 190),
            color=TEXT_MUTED,
            center=True,
        )
        menu_rect = pygame.Rect(365, 245, 550, 310)
        self.renderer.card(menu_rect, border=ACCENT)
        for index, label in enumerate(self.menu_items):
            item_rect = pygame.Rect(menu_rect.x + 30, menu_rect.y + 28 + index * 65, menu_rect.width - 60, 48)
            selected = index == self.menu_index
            pygame.draw.rect(
                self.screen,
                ACCENT if selected else PANEL_LIGHT,
                item_rect,
                border_radius=12,
            )
            self.renderer.text(
                ("▶  " if selected else "   ") + label,
                item_rect.center,
                font=self.renderer.font_bold if selected else self.renderer.font,
                color=(7, 28, 31) if selected else TEXT,
                center=True,
            )
        self.renderer.text(
            "↑ ↓ pour choisir • Entrée pour valider",
            (SCREEN_WIDTH // 2, 600),
            font=self.renderer.font_small,
            color=TEXT_MUTED,
            center=True,
        )

    def draw_help(self) -> None:
        self.renderer.begin()
        self.renderer.text("RÈGLES ET COMMANDES", (SCREEN_WIDTH // 2, 58), font=self.renderer.font_big, color=ACCENT, center=True)
        left = pygame.Rect(80, 115, 530, 485)
        right = pygame.Rect(670, 115, 530, 485)
        self.renderer.card(left, border=ACCENT)
        self.renderer.card(right, border=WARNING)
        self.renderer.text("MÉCANIQUE", (left.centerx, left.y + 40), font=self.renderer.font_bold, center=True)
        rules = (
            "• Une paire de capsules tombe du haut.",
            "• Déplace-la et fais-la tourner avant son arrivée.",
            "• Un groupe orthogonal de 4 capsules identiques disparaît.",
            "• Les capsules restantes tombent : une nouvelle disparition crée une chaîne.",
            "• Les chaînes envoient des blocs de pollution à l'adversaire.",
            "• La partie est perdue lorsqu'une nouvelle paire ne peut plus apparaître.",
        )
        y = left.y + 95
        for rule in rules:
            self.renderer.wrapped_text(rule, pygame.Rect(left.x + 34, y, left.width - 68, 65), color=TEXT)
            y += 64

        self.renderer.text("CLAVIER", (right.centerx, right.y + 40), font=self.renderer.font_bold, center=True)
        controls = (
            ("Joueur 1", "Q / D : déplacer", "S : accélérer", "A / E : tourner", "Espace : chute directe"),
            ("Joueur 2", "← / → : déplacer", "↓ : accélérer", "N / M : tourner", "Entrée : chute directe"),
        )
        y = right.y + 95
        for title, *lines in controls:
            self.renderer.text(title, (right.x + 45, y), font=self.renderer.font_bold, color=WARNING)
            y += 39
            for line in lines:
                self.renderer.text(line, (right.x + 65, y), color=TEXT_MUTED)
                y += 34
            y += 25
        self.renderer.text("P : pause  •  Échap : menu", (right.centerx, right.bottom - 48), font=self.renderer.font_small, color=ACCENT, center=True)
        self.renderer.text("Entrée ou Échap pour revenir", (SCREEN_WIDTH // 2, 655), font=self.renderer.font_small, color=TEXT_MUTED, center=True)

    def draw_center_campaign(self) -> None:
        assert self.match is not None and self.match.opponent is not None
        opponent = self.match.opponent
        rect = pygame.Rect(470, 135, 340, 430)
        self.renderer.card(rect, border=opponent.color)
        self.renderer.text(
            f"NIVEAU {self.campaign_index + 1} / {len(CAMPAIGN)}",
            (rect.centerx, rect.y + 30),
            font=self.renderer.font_small,
            color=ACCENT,
            center=True,
        )
        self.renderer.draw_portrait((rect.centerx, rect.y + 125), opponent.color, self.campaign_index + 1)
        self.renderer.text(opponent.name, (rect.centerx, rect.y + 205), font=self.renderer.font_bold, center=True)
        self.renderer.wrapped_text(opponent.title, pygame.Rect(rect.x + 30, rect.y + 238, rect.width - 60, 55), color=opponent.color, center=True)
        pygame.draw.line(self.screen, PANEL_LIGHT, (rect.x + 40, rect.y + 308), (rect.right - 40, rect.y + 308), 2)
        self.renderer.wrapped_text(opponent.lesson, pygame.Rect(rect.x + 34, rect.y + 330, rect.width - 68, 82), center=True)

    def draw_center_local(self) -> None:
        rect = pygame.Rect(485, 205, 310, 245)
        self.renderer.card(rect, border=WARNING)
        self.renderer.text("DUEL LOCAL", (rect.centerx, rect.y + 42), font=self.renderer.font_big, color=WARNING, center=True)
        self.renderer.text("J1", (rect.x + 75, rect.y + 112), font=self.renderer.font_big, color=ACCENT, center=True)
        self.renderer.text("VS", (rect.centerx, rect.y + 112), font=self.renderer.font_big, center=True)
        self.renderer.text("J2", (rect.right - 75, rect.y + 112), font=self.renderer.font_big, color=WARNING, center=True)
        self.renderer.text("Q D S • A E • ESPACE", (rect.centerx, rect.y + 169), font=self.renderer.font_small, color=TEXT_MUTED, center=True)
        self.renderer.text("FLÈCHES • N M • ENTRÉE", (rect.centerx, rect.y + 202), font=self.renderer.font_small, color=TEXT_MUTED, center=True)

    def draw_play(self) -> None:
        assert self.match is not None
        self.renderer.begin()
        self.renderer.draw_board(
            self.match.left,
            155,
            155,
            ACCENT,
            incoming=self.match.incoming_garbage("left"),
        )
        right_accent = self.match.opponent.color if self.match.opponent else WARNING
        self.renderer.draw_board(
            self.match.right,
            909,
            155,
            right_accent,
            incoming=self.match.incoming_garbage("right"),
        )
        if self.match.mode == "campaign":
            self.draw_center_campaign()
        else:
            self.draw_center_local()
        self.renderer.draw_garbage_flights(self.match.garbage_flights)
        self.renderer.text("P : pause  •  Échap : menu", (SCREEN_WIDTH // 2, 665), font=self.renderer.font_small, color=TEXT_MUTED, center=True)
        if self.paused:
            self.draw_overlay("PAUSE", "Appuie sur P pour reprendre")

    def draw_overlay(self, title: str, subtitle: str) -> None:
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        veil.fill((3, 10, 18, 205))
        self.screen.blit(veil, (0, 0))
        rect = pygame.Rect(330, 245, 620, 220)
        self.renderer.card(rect, border=ACCENT)
        self.renderer.text(title, (rect.centerx, rect.y + 68), font=self.renderer.font_title, color=ACCENT, center=True)
        self.renderer.text(subtitle, (rect.centerx, rect.y + 145), color=TEXT_MUTED, center=True)

    def draw_result(self) -> None:
        self.draw_play()
        assert self.match is not None
        if self.match.winner == "draw":
            title = "ÉGALITÉ"
        elif self.match.winner == "left":
            title = "RÉSEAU NETTOYÉ !" if self.match.mode == "campaign" else "JOUEUR 1 GAGNE"
        else:
            title = "POLLUTION EN HAUSSE…" if self.match.mode == "campaign" else "JOUEUR 2 GAGNE"

        if self.match.mode == "campaign":
            if self.match.winner == "left" and self.campaign_index == len(CAMPAIGN) - 1:
                subtitle = "Entrée : bilan final  •  Échap : menu"
            elif self.match.winner == "left":
                subtitle = "Entrée : niveau suivant  •  Échap : menu"
            else:
                subtitle = "Entrée : réessayer  •  Échap : menu"
        else:
            subtitle = "Entrée : revanche  •  Échap : menu"
        self.draw_overlay(title, subtitle)

    def draw_complete(self) -> None:
        self.renderer.begin()
        self.draw_logo(85)
        rect = pygame.Rect(245, 205, 790, 345)
        self.renderer.card(rect, border=ACCENT)
        self.renderer.text("CAMPAGNE TERMINÉE", (rect.centerx, rect.y + 60), font=self.renderer.font_big, color=ACCENT, center=True)
        self.renderer.text("Les 13 sources de pollution ont été neutralisées.", (rect.centerx, rect.y + 118), center=True)
        self.renderer.wrapped_text(
            "La meilleure technologie est aussi celle que l'on conçoit pour durer, que l'on utilise avec discernement et que l'on sait réparer.",
            pygame.Rect(rect.x + 100, rect.y + 165, rect.width - 200, 90),
            color=TEXT_MUTED,
            center=True,
        )
        self.renderer.text("Entrée : retour au menu", (rect.centerx, rect.bottom - 55), font=self.renderer.font_small, color=WARNING, center=True)

    def draw(self) -> None:
        if self.scene == self.MENU:
            self.draw_menu()
        elif self.scene == self.HELP:
            self.draw_help()
        elif self.scene == self.PLAY:
            self.draw_play()
        elif self.scene == self.RESULT:
            self.draw_result()
        elif self.scene == self.COMPLETE:
            self.draw_complete()
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            # La borne évite un grand saut temporel après un déplacement de fenêtre.
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
        pygame.quit()


def run() -> None:
    try:
        GameApp().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
