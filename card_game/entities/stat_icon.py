"""Stat icons drawn on cards, and the layout of a card's stat lines."""

import pygame

from card_game.core.stat_icons import stat_icon
from card_game.entities.entity import Entity
from card_game.entities.text import Text

CARD_ICON_SIZE = 20
ICON_GAP = 4
MARGIN = 5


class StatIcon(Entity):
    """Draws one stat's icon at ``position``, which the card keeps updated."""

    def on_init(self, stat, size=CARD_ICON_SIZE):
        self.image = stat_icon(stat, size)
        self.position = pygame.Vector2(0, 0)

    def update(self):
        if self.image is not None:
            self.game.screen.blit(self.image, self.position)


def make_stat_lines(game, stats, label=str):
    """Text and icon entities for every stat a card shows, keyed by stat.

    The name line has no icon. Growth Type and zero-value stats are hidden.
    """
    texts, icons = {}, {}
    for key, value in stats.items():
        if key in ('Growth Type', 'base_health') or not value:
            continue
        if key == 'Name':
            texts[key] = Text(game, str(value), font_size='small')
            continue
        texts[key] = Text(game, label(value), font_size='small')
        icons[key] = StatIcon(game, key)
    return texts, icons


def layout_stat_lines(origin, texts, icons, line_height):
    """Stack the name, then one icon-and-number line per stat, from ``origin``."""
    for line, (key, text) in enumerate(texts.items()):
        top = origin + pygame.Vector2(MARGIN, MARGIN + line_height * line)
        icon = icons.get(key)
        if icon is None:
            text.transform_component.position = top
            continue
        icon_top = top.y + (line_height - CARD_ICON_SIZE) / 2
        icon.position = pygame.Vector2(top.x, icon_top)
        text.transform_component.position = pygame.Vector2(top.x + CARD_ICON_SIZE + ICON_GAP, top.y)
