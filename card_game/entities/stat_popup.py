"""A stat change, e.g. "-2" with a heart, sliding out sideways from the stat
that changed, so it stays on that stat's line."""

import pygame

from card_game.core.constants import BLACK, GREY, LIGHT_GREEN, LIGHT_RED
from card_game.core.stat_icons import stat_icon
from card_game.entities.entity import Entity

POPUP_FRAMES = 80
FADE_FRAMES = 25
SLIDE_PIXELS = 45


def change_text(change):
    return f'+{change}' if change > 0 else str(change)


def change_color(change):
    if change > 0:
        return LIGHT_GREEN
    if change < 0:
        return LIGHT_RED
    return GREY


class StatPopup(Entity):
    def on_init(self, stat, change, position, font_size='small', direction=1):
        """direction: 1 slides right, -1 slides left."""
        self.direction = direction
        self.change = change
        self.text = change_text(change)
        self.start = pygame.Vector2(position)
        self.frame = 0
        self.image = self.render(stat, font_size)

    def render(self, stat, font_size):
        font = self.game.fonts[font_size]
        label = font.render(self.text, True, change_color(self.change))
        outline = font.render(self.text, True, BLACK)
        icon = stat_icon(stat, label.get_height())

        icon_width = icon.get_width() + 3 if icon is not None else 0
        surface = pygame.Surface(
            (icon_width + label.get_width() + 4, label.get_height() + 4), pygame.SRCALPHA)
        for dx in (0, 2, 4):
            for dy in (0, 2, 4):
                if (dx, dy) != (2, 2):
                    surface.blit(outline, (dx, dy))
        surface.blit(label, (2, 2))
        if icon is not None:
            # Number first, then the icon, e.g. "-2" then a heart.
            surface.blit(icon, (label.get_width() + 7, 2))
        return surface

    def position(self):
        progress = min(1, self.frame / POPUP_FRAMES)
        slide = SLIDE_PIXELS * (1 - (1 - progress) ** 2) * self.direction
        # Sliding left, the popup ends where it started minus its own width.
        x = self.start.x + slide - (self.image.get_width() if self.direction < 0 else 0)
        return pygame.Vector2(x, self.start.y)

    def update(self):
        self.frame += 1
        if self.frame > POPUP_FRAMES:
            self.delete()
            return
        frames_left = POPUP_FRAMES - self.frame
        self.image.set_alpha(int(255 * min(1, frames_left / FADE_FRAMES)))
        self.game.screen.blit(self.image, self.position())
