"""Shows whose turn it is: a label by the pass button and a banner on change."""

import pygame

from card_game.core.constants import CYAN, LIGHT_RED, WHITE

BANNER_FRAMES = 110
BANNER_FADE_FRAMES = 30


def turn_label(state):
    """'Your Turn', or whose turn it is when it is not the local player's."""
    client = getattr(state, 'client', None)
    if state.turn == getattr(client, 'client_id', None):
        return 'Your Turn'
    if getattr(client, 'is_computer', False):
        return "Computer's Turn"
    return "Opponent's Turn"


class TurnIndicator:
    """An overlay: app.update draws it after every entity, so it sits on top."""

    def __init__(self, game):
        self.game = game
        self.last_turn = None
        self.banner_frames_left = 0
        self.label_cache = {}

    def render_label(self, text, font_size, color):
        key = (text, font_size, color)
        if key not in self.label_cache:
            font = self.game.fonts[font_size]
            label = font.render(text, True, color)
            outline = font.render(text, True, (0, 0, 0))
            surface = pygame.Surface(
                (label.get_width() + 4, label.get_height() + 4), pygame.SRCALPHA)
            for dx, dy in ((0, 0), (4, 0), (0, 4), (4, 4), (2, 0), (0, 2), (4, 2), (2, 4)):
                surface.blit(outline, (dx, dy))
            surface.blit(label, (2, 2))
            self.label_cache[key] = surface
        return self.label_cache[key]

    def update(self):
        state = self.game.currentState
        if getattr(state, 'turn', None) is None:
            return

        text = turn_label(state)
        mine = text == 'Your Turn'
        color = CYAN if mine else LIGHT_RED

        # Small label centred above the pass-turn button.
        label = self.render_label(text, 'small', color)
        center_x = self.game.SCREEN_WIDTH - 150
        top = self.game.SCREEN_HEIGHT / 2 - 50 - label.get_height() - 8
        self.game.screen.blit(label, (center_x - label.get_width() / 2, top))

        # A large banner whenever the turn changes, except at the very start.
        turn = int(state.turn)
        if self.last_turn is not None and turn != self.last_turn:
            self.banner_frames_left = BANNER_FRAMES
        self.last_turn = turn

        if self.banner_frames_left > 0:
            self.banner_frames_left -= 1
            self.draw_banner(text, WHITE if mine else LIGHT_RED, color)

    def draw_banner(self, text, text_color, accent):
        width, height = self.game.SCREEN_WIDTH, 90
        top = self.game.SCREEN_HEIGHT / 2 - height / 2
        alpha = min(1, self.banner_frames_left / BANNER_FADE_FRAMES)

        band = pygame.Surface((width, height), pygame.SRCALPHA)
        band.fill((10, 12, 22, int(170 * alpha)))
        pygame.draw.line(band, (*accent, int(255 * alpha)), (0, 0), (width, 0), 2)
        pygame.draw.line(band, (*accent, int(255 * alpha)), (0, height - 2), (width, height - 2), 2)
        self.game.screen.blit(band, (0, top))

        label = self.render_label(text, 'large', text_color).copy()
        label.set_alpha(int(255 * alpha))
        self.game.screen.blit(
            label, (width / 2 - label.get_width() / 2, top + (height - label.get_height()) / 2))
