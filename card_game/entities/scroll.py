"""Drawing a parchment scroll that unrolls from its centre and rolls back up."""

import pygame

PARCHMENT = (238, 222, 182)
PARCHMENT_SHADE = (214, 192, 146)
INK_EDGE = (96, 62, 30)
ROLL_LIGHT = (226, 204, 156)
ROLL_DARK = (140, 102, 58)
HANDLE = (92, 56, 28)


def ease_out(t):
    return 1 - (1 - t) ** 3


def open_amount(frame, total_frames, unroll_frames, roll_up_frames):
    """How far a scroll is open at ``frame``: 0 rolled up, 1 fully open.

    It unrolls over the first ``unroll_frames``, stays open, then rolls back
    up over the last ``roll_up_frames``.
    """
    if frame < unroll_frames:
        return ease_out(frame / unroll_frames)
    frames_left = total_frames - frame
    if frames_left < roll_up_frames:
        return ease_out(max(0, frames_left) / roll_up_frames)
    return 1


def make_roll(width, height, handle=0):
    """A rolled end: a shaded cylinder, with wooden handle tips if ``handle``."""
    roll = pygame.Surface((width, height + handle * 2), pygame.SRCALPHA)
    if handle:
        tip = pygame.Rect(width // 4, 0, width - width // 2, handle * 2 + height)
        pygame.draw.rect(roll, HANDLE, tip, border_radius=max(2, width // 6))
    for x in range(width):
        # Light in the middle, darker at the sides, so it looks round
        t = abs(x - (width - 1) / 2) / ((width - 1) / 2)
        color = [int(light + (dark - light) * t * t) for light, dark in zip(ROLL_LIGHT, ROLL_DARK)]
        pygame.draw.line(roll, color, (x, handle + 1), (x, handle + height - 2))
    pygame.draw.rect(roll, INK_EDGE, pygame.Rect(0, handle, width, height), 2 if width > 12 else 1,
                     border_radius=width // 3)
    return roll


def make_paper(content, padding, height=None):
    """The unrolled paper with ``content`` (a surface) centred on it."""
    width = content.get_width() + padding * 2
    height = height or content.get_height() + 2
    paper = pygame.Surface((width, height), pygame.SRCALPHA)
    paper.fill(PARCHMENT)
    edge = max(1, height // 30)
    shade = max(2, height // 12)
    pygame.draw.rect(paper, PARCHMENT_SHADE, (0, height - edge - shade, width, shade))
    pygame.draw.rect(paper, PARCHMENT_SHADE, (0, edge, width, shade // 2))
    pygame.draw.rect(paper, INK_EDGE, (0, 0, width, edge))
    pygame.draw.rect(paper, INK_EDGE, (0, height - edge, width, edge))
    paper.blit(content, ((width - content.get_width()) // 2, (height - content.get_height()) // 2))
    return paper


def draw_scroll(screen, paper, roll, center, amount):
    """Draw the scroll centred on ``center``, ``amount`` open (0 to 1).

    The paper is revealed from the middle outwards, with a roll at each edge.
    Returns the screen area it covers.
    """
    paper_w, paper_h = paper.get_size()
    roll_w, roll_h = roll.get_size()
    open_w = int(paper_w * amount)
    left = round(center[0] - open_w / 2)
    if open_w > 0:
        hidden = (paper_w - open_w) // 2
        screen.blit(paper, (left, round(center[1] - paper_h / 2)), pygame.Rect(hidden, 0, open_w, paper_h))
    roll_top = round(center[1] - roll_h / 2)
    screen.blit(roll, (left - roll_w, roll_top))
    screen.blit(roll, (left + open_w, roll_top))
    return pygame.Rect(left - roll_w, roll_top, open_w + roll_w * 2, roll_h)
