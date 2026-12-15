"""A large view of the card under the mouse, so its stats are easy to read."""

import pygame

from card_game.core.constants import GOLD
from card_game.core.paths import asset_path
from card_game.core.stat_icons import stat_icon

IMAGE_SIZE = 300
PADDING = 10
GAP = 14
PREVIEW_ICON_SIZE = 24
# How long the mouse must rest on a card before its preview appears.
HOVER_DELAY_MS = 1000
_image_cache = {}


def card_art(name):
    """The card's artwork at preview size, loaded once per card name."""
    if name not in _image_cache:
        image = pygame.image.load(asset_path('images', name.lower() + '.jpg')).convert()
        _image_cache[name] = pygame.transform.smoothscale(image, (IMAGE_SIZE, IMAGE_SIZE))
    return _image_cache[name]


def hovered_card(state, mouse_position):
    """The card in a hand or on the field under the mouse, if any."""
    for player in getattr(state, 'players', None) or []:
        if player is None:
            continue
        for card in list(player.hand) + list(player.field):
            if card.transform_component.rect.collidepoint(mouse_position):
                return card
    return None


def preview_lines(card):
    """(stat, text, color) for each stat, in the same order and colours as the card.

    The preview spells out each stat's name next to its icon, so it also
    teaches what the icons on the cards mean.
    """
    return [(key, f'{card.stats[key]} {key}', text.color)
            for key, text in card.statsText.items() if key != 'Name']


class CardPreview:
    """An overlay: app.update draws it after every entity, so it sits on top.

    The preview appears only once the mouse has rested on the same card for
    ``delay_ms``, so it does not flash up while moving across the board.
    """

    def __init__(self, game, delay_ms=HOVER_DELAY_MS, clock=pygame.time.get_ticks):
        self.game = game
        self.delay_ms = delay_ms
        self.clock = clock
        self.card = None
        self.hover_started = 0

    def update(self):
        card = hovered_card(self.game.currentState, pygame.mouse.get_pos())
        if card is not self.card:
            self.card = card
            self.hover_started = self.clock()
        if card is not None and self.clock() - self.hover_started >= self.delay_ms:
            self.draw(card)

    def draw(self, card):
        fonts = self.game.fonts
        name = fonts['medium'].render(card.stats['Name'], True, GOLD)
        lines = [(stat_icon(stat, PREVIEW_ICON_SIZE), fonts['small'].render(text, True, color))
                 for stat, text, color in preview_lines(card)]
        line_height = max([PREVIEW_ICON_SIZE + 4] + [label.get_height() for _, label in lines])

        width = IMAGE_SIZE + PADDING * 2
        height = (PADDING + IMAGE_SIZE + 8 + name.get_height()
                  + line_height * len(lines) + PADDING)

        # Beside the card, on whichever side has room, kept on screen.
        rect = card.transform_component.rect
        left = rect.right + GAP
        if left + width > self.game.SCREEN_WIDTH:
            left = rect.left - GAP - width
        top = rect.centery - height / 2
        top = max(PADDING, min(top, self.game.SCREEN_HEIGHT - height - PADDING))

        panel = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.rect(panel, (14, 16, 26, 255), panel.get_rect(), border_radius=14)
        pygame.draw.rect(panel, (255, 255, 255, 70), panel.get_rect(), width=2, border_radius=14)
        panel.blit(card_art(card.name), (PADDING, PADDING))
        y = PADDING + IMAGE_SIZE + 8
        panel.blit(name, (PADDING + 4, y))
        y += name.get_height()
        for icon, label in lines:
            if icon is not None:
                panel.blit(icon, (PADDING + 4, y + (line_height - icon.get_height()) / 2))
            panel.blit(label, (PADDING + 12 + PREVIEW_ICON_SIZE, y + (line_height - label.get_height()) / 2))
            y += line_height
        self.game.screen.blit(panel, (left, top))
