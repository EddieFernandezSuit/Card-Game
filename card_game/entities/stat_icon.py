"""Stat icons drawn on cards, and the layout of a card's stat lines."""

import pygame

from card_game.core.stat_icons import stat_icon
from card_game.entities.entity import Entity
from card_game.entities.text import Text

CARD_ICON_SIZE = 22
ICON_GAP = 3
MARGIN = 5
BACKING_PADDING = 3
BACKING_COLOR = (8, 10, 18, 175)


class StatIcon(Entity):
    """Draws one stat's icon at ``position``, which the card keeps updated."""

    def on_init(self, stat, size=CARD_ICON_SIZE):
        self.image = stat_icon(stat, size)
        self.position = pygame.Vector2(0, 0)

    def update(self):
        if self.image is not None:
            self.game.screen.blit(self.image, self.position)


class StatBacking(Entity):
    """A dark, rounded panel behind a card's stat column, so the icons and
    numbers stand out from busy card art. Created before the icons and
    numbers, so it is drawn underneath them."""

    def on_init(self):
        self.rect = pygame.Rect(0, 0, 0, 0)
        self._surface = None

    def update(self):
        if not self.rect.width or not self.rect.height:
            return
        if self._surface is None or self._surface.get_size() != self.rect.size:
            self._surface = pygame.Surface(self.rect.size, pygame.SRCALPHA)
            pygame.draw.rect(self._surface, BACKING_COLOR, self._surface.get_rect(), border_radius=7)
        self.game.screen.blit(self._surface, self.rect.topleft)


def make_stat_lines(game, stats, label=str):
    """Backing, text and icon entities for the stats a card shows.

    Returns (texts, icons, backing); texts and icons are keyed by stat. The
    name line has no icon. Growth Type and zero-value stats are hidden.
    """
    backing = StatBacking(game)
    texts, icons = {}, {}
    for key, value in stats.items():
        if key in ('Growth Type', 'base_health') or not value:
            continue
        if key == 'Name':
            texts[key] = Text(game, str(value), font_size='small')
            continue
        icons[key] = StatIcon(game, key)
        texts[key] = Text(game, label(value), font_size='small')
    return texts, icons, backing


def layout_stat_lines(origin, texts, icons, line_height, backing=None):
    """Stack the name, then one icon-and-number line per stat, from ``origin``.

    ``backing``, if given, is sized to fit behind the icon lines.
    """
    stat_rows = []
    for line, (key, text) in enumerate(texts.items()):
        top = origin + pygame.Vector2(MARGIN, MARGIN + line_height * line)
        icon = icons.get(key)
        if icon is None:
            text.transform_component.position = top
            continue
        icon_top = top.y + (line_height - CARD_ICON_SIZE) / 2
        icon.position = pygame.Vector2(top.x, icon_top)
        text_x = top.x + CARD_ICON_SIZE + ICON_GAP
        text.transform_component.position = pygame.Vector2(text_x, top.y)
        stat_rows.append(pygame.Rect(top.x, min(top.y, icon_top),
                                     text_x - top.x + text.transform_component.rect.width,
                                     max(line_height, CARD_ICON_SIZE)))

    if backing is not None:
        if stat_rows:
            area = stat_rows[0].unionall(stat_rows[1:])
            backing.rect = area.inflate(BACKING_PADDING * 2, BACKING_PADDING)
        else:
            backing.rect = pygame.Rect(0, 0, 0, 0)
