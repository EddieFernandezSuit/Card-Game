"""A stat change, e.g. "-2" and a heart, sliding a short way right from the
number that changed, so it stays on that stat's line."""

import pygame

from card_game.core.constants import BLACK, GREY, LIGHT_GREEN, LIGHT_RED
from card_game.core.stat_icons import stat_icon
from card_game.entities.entity import Entity

POPUP_FRAMES = 140  # About 1.2 seconds at 120 FPS
FADE_FRAMES = 40
SLIDE_PIXELS = 20
GAP_AFTER_NUMBER = 5


def change_text(change):
    return f'+{change}' if change > 0 else str(change)


def change_color(change):
    if change > 0:
        return LIGHT_GREEN
    if change < 0:
        return LIGHT_RED
    return GREY


def beside_number(text, font=None):
    """Where a popup starts for a stat shown by ``text``: just right of the
    number, at the middle of its line. ``font`` measures the number at another
    size, e.g. the bigger size it pulses to, so the popup clears it."""
    width = (font or text.font).size(text.str)[0]
    height = text.font.size(text.str)[1]
    position = text.transform_component.position
    return pygame.Vector2(position.x + width + GAP_AFTER_NUMBER, position.y + height / 2)


class StatPopup(Entity):
    def on_init(self, stat, change, position, font_size='small'):
        """``position`` is the popup's left end, at the middle of the stat's line."""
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
        """Top-left of the popup now: it eases right, quickly then slowly."""
        progress = min(1, self.frame / POPUP_FRAMES)
        slide = SLIDE_PIXELS * (1 - (1 - progress) ** 2)
        return pygame.Vector2(self.start.x + slide, self.start.y - self.image.get_height() / 2)

    def update(self):
        self.frame += 1
        if self.frame > POPUP_FRAMES:
            self.delete()
            return
        frames_left = POPUP_FRAMES - self.frame
        self.image.set_alpha(int(255 * min(1, frames_left / FADE_FRAMES)))
        self.game.screen.blit(self.image, self.position())
