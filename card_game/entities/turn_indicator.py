"""Shows whose turn it is: a label by the pass button, and a parchment scroll
that unrolls across the middle of the screen when the turn changes."""

import pygame

from card_game.core.constants import CYAN, LIGHT_RED
from card_game.entities.scroll import draw_scroll, make_paper, make_roll, open_amount

BANNER_FRAMES = 150  # About 1.25 seconds at 120 FPS
UNROLL_FRAMES = 28
ROLL_UP_FRAMES = 24
BANNER_PAPER_HEIGHT = 96
BANNER_PADDING = 70  # Parchment either side of the words
BANNER_ROLL_WIDTH = 24
BANNER_HANDLE = 10

# Ink on the parchment: dark enough to read, tinted like the turn label
MY_TURN_INK = (18, 84, 104)
THEIR_TURN_INK = (150, 26, 26)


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
        self.banner_cache = {}
        self.banner_rect = None  # Screen area of the scroll while it shows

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

        self.banner_rect = None
        if self.banner_frames_left > 0:
            self.banner_frames_left -= 1
            self.draw_banner(text, MY_TURN_INK if mine else THEIR_TURN_INK)

    def banner_parts(self, text, ink):
        """The scroll's paper (with the words) and its rolled end, cached."""
        key = (text, ink)
        if key not in self.banner_cache:
            words = self.game.fonts['large'].render(text, True, ink)
            paper = make_paper(words, BANNER_PADDING, BANNER_PAPER_HEIGHT)
            roll = make_roll(BANNER_ROLL_WIDTH, BANNER_PAPER_HEIGHT + 14, BANNER_HANDLE)
            self.banner_cache[key] = paper, roll
        return self.banner_cache[key]

    def banner_open_amount(self):
        frame = BANNER_FRAMES - self.banner_frames_left
        return open_amount(frame, BANNER_FRAMES, UNROLL_FRAMES, ROLL_UP_FRAMES)

    def draw_banner(self, text, ink):
        paper, roll = self.banner_parts(text, ink)
        center = (self.game.SCREEN_WIDTH / 2, self.game.SCREEN_HEIGHT / 2)
        self.banner_rect = draw_scroll(self.game.screen, paper, roll, center, self.banner_open_amount())
