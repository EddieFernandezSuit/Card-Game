"""A stat change shown on a small parchment scroll, e.g. "-2" and a heart.

The scroll unrolls to the right from the stat that changed, holds so it can be
read, then rolls back up. It stays on that stat's line throughout.
"""

import pygame

from card_game.core.stat_icons import stat_icon
from card_game.entities.entity import Entity

POPUP_FRAMES = 140  # About 1.2 seconds at 120 FPS
UNROLL_FRAMES = 16
ROLL_UP_FRAMES = 16

PARCHMENT = (238, 222, 182)
PARCHMENT_SHADE = (208, 184, 136)
INK_EDGE = (96, 62, 30)
ROLL_LIGHT = (226, 204, 156)
ROLL_DARK = (150, 112, 66)

GAIN_INK = (24, 112, 36)
LOSS_INK = (172, 26, 26)
NO_CHANGE_INK = (90, 90, 90)

TEXT_PADDING = 6  # Between a roll and the writing
GAP_AFTER_NUMBER = 5


def change_text(change):
    return f'+{change}' if change > 0 else str(change)


def change_color(change):
    """Ink colour: dark enough to read on parchment."""
    if change > 0:
        return GAIN_INK
    if change < 0:
        return LOSS_INK
    return NO_CHANGE_INK


def beside_number(text, font=None):
    """Where a scroll starts for a stat shown by ``text``: just right of the
    number, at the middle of its line. ``font`` measures the number at another
    size, e.g. the bigger size it pulses to, so the scroll clears it."""
    width = (font or text.font).size(text.str)[0]
    height = text.font.size(text.str)[1]
    position = text.transform_component.position
    return pygame.Vector2(position.x + width + GAP_AFTER_NUMBER, position.y + height / 2)


def ease_out(t):
    return 1 - (1 - t) ** 3


def draw_roll(height, width):
    """One rolled end of the scroll: a shaded cylinder, a bit taller than the paper."""
    roll = pygame.Surface((width, height), pygame.SRCALPHA)
    for x in range(width):
        # Light in the middle, darker at the sides, so it looks round
        t = abs(x - (width - 1) / 2) / ((width - 1) / 2)
        color = [int(light + (dark - light) * t * t) for light, dark in zip(ROLL_LIGHT, ROLL_DARK)]
        pygame.draw.line(roll, color, (x, 1), (x, height - 2))
    pygame.draw.rect(roll, INK_EDGE, roll.get_rect(), 1, border_radius=width // 2)
    return roll


class StatPopup(Entity):
    def on_init(self, stat, change, position, font_size='small'):
        """``position`` is the left end of the scroll, at the middle of the stat's line."""
        self.change = change
        self.text = change_text(change)
        self.start = pygame.Vector2(position)
        self.frame = 0
        self.paper, self.roll = self.render(stat, font_size)

    def render(self, stat, font_size):
        font = self.game.fonts[font_size]
        label = font.render(self.text, True, change_color(self.change))
        icon = stat_icon(stat, label.get_height())
        content_width = label.get_width() + (icon.get_width() + 3 if icon is not None else 0)

        paper_height = label.get_height() + 2
        roll_width = max(6, paper_height // 3)
        roll = draw_roll(paper_height + 4, roll_width)

        # The paper between the rolls; it is revealed from the left as it unrolls.
        width = content_width + TEXT_PADDING * 2
        paper = pygame.Surface((width, paper_height), pygame.SRCALPHA)
        paper.fill(PARCHMENT)
        pygame.draw.line(paper, PARCHMENT_SHADE, (0, paper_height - 3), (width, paper_height - 3), 2)
        pygame.draw.line(paper, INK_EDGE, (0, 0), (width, 0))
        pygame.draw.line(paper, INK_EDGE, (0, paper_height - 1), (width, paper_height - 1))
        paper.blit(label, (TEXT_PADDING, 1))
        if icon is not None:
            paper.blit(icon, (TEXT_PADDING + label.get_width() + 3, 1))
        return paper, roll

    def unrolled(self):
        """How far the scroll is open: 0 rolled up, 1 fully open."""
        if self.frame < UNROLL_FRAMES:
            return ease_out(self.frame / UNROLL_FRAMES)
        frames_left = POPUP_FRAMES - self.frame
        if frames_left < ROLL_UP_FRAMES:
            return ease_out(max(0, frames_left) / ROLL_UP_FRAMES)
        return 1

    def rect(self):
        """Screen area the scroll covers right now, rolls included."""
        roll_width, roll_height = self.roll.get_size()
        open_width = int(self.paper.get_width() * self.unrolled())
        return pygame.Rect(round(self.start.x), round(self.start.y - roll_height / 2),
                           open_width + roll_width * 2, roll_height)

    def update(self):
        self.frame += 1
        if self.frame > POPUP_FRAMES:
            self.delete()
            return
        area = self.rect()
        roll_width = self.roll.get_width()
        open_width = area.width - roll_width * 2
        paper_y = round(self.start.y - self.paper.get_height() / 2)
        screen = self.game.screen
        if open_width > 0:
            screen.blit(self.paper, (area.x + roll_width, paper_y),
                        pygame.Rect(0, 0, open_width, self.paper.get_height()))
        screen.blit(self.roll, area.topleft)
        screen.blit(self.roll, (area.right - roll_width, area.y))
