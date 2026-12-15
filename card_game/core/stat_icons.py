"""Small icons for card stats, drawn with pygame so no image files are needed.

Each icon is drawn at 4x size and smooth-scaled down, which gives soft
edges, then given a thin dark outline so it reads on top of card art.
"""

import math

import pygame

SUPERSAMPLE = 4
_cache = {}


def _points(size, *coords):
    return [(x * size, y * size) for x, y in coords]


def _mana(surface, d):
    pygame.draw.polygon(surface, (60, 130, 255), _points(d, (.5, .04), (.92, .42), (.5, .96), (.08, .42)))
    pygame.draw.polygon(surface, (150, 200, 255), _points(d, (.5, .04), (.5, .42), (.08, .42)))
    pygame.draw.polygon(surface, (35, 90, 210), _points(d, (.5, .42), (.92, .42), (.5, .96)))


def _health(surface, d):
    color = (235, 55, 70)
    pygame.draw.circle(surface, color, (.3 * d, .36 * d), .24 * d)
    pygame.draw.circle(surface, color, (.7 * d, .36 * d), .24 * d)
    pygame.draw.polygon(surface, color, _points(d, (.075, .46), (.5, .94), (.925, .46), (.5, .3)))
    pygame.draw.circle(surface, (255, 160, 165), (.27 * d, .3 * d), .07 * d)


def _damage(surface, d):
    pygame.draw.polygon(surface, (225, 230, 240),
                        _points(d, (.95, .05), (.9, .2), (.42, .68), (.32, .58), (.8, .1)))
    pygame.draw.line(surface, (200, 160, 60), (.18 * d, .56 * d), (.44 * d, .82 * d), int(.12 * d))
    pygame.draw.line(surface, (125, 75, 40), (.3 * d, .7 * d), (.1 * d, .9 * d), int(.11 * d))
    pygame.draw.circle(surface, (200, 160, 60), (.09 * d, .91 * d), .08 * d)


def _splash(surface, d):
    center, outer, inner, spikes = .5 * d, .48 * d, .2 * d, 8
    points = []
    for i in range(spikes * 2):
        angle = math.pi * i / spikes - math.pi / 2
        radius = outer if i % 2 == 0 else inner
        points.append((center + math.cos(angle) * radius, center + math.sin(angle) * radius))
    pygame.draw.polygon(surface, (255, 165, 40), points)
    pygame.draw.circle(surface, (255, 230, 120), (center, center), .16 * d)


def _armor(surface, d):
    pygame.draw.polygon(surface, (165, 175, 192),
                        _points(d, (.5, .04), (.92, .18), (.86, .56), (.5, .96), (.14, .56), (.08, .18)))
    pygame.draw.polygon(surface, (215, 222, 235),
                        _points(d, (.5, .04), (.5, .96), (.14, .56), (.08, .18)))


def _drain(surface, d):
    color = (175, 80, 235)
    pygame.draw.circle(surface, color, (.5 * d, .64 * d), .3 * d)
    pygame.draw.polygon(surface, color, _points(d, (.5, .03), (.215, .56), (.785, .56)))
    pygame.draw.circle(surface, (225, 180, 255), (.4 * d, .62 * d), .08 * d)


def _devour(surface, d):
    pygame.draw.ellipse(surface, (110, 15, 25), pygame.Rect(.04 * d, .16 * d, .92 * d, .68 * d))
    for i in range(4):
        x = (.17 + i * .22) * d
        pygame.draw.polygon(surface, (250, 250, 245),
                            [(x - .09 * d, .22 * d), (x + .09 * d, .22 * d), (x, .5 * d)])
    for i in range(3):
        x = (.28 + i * .22) * d
        pygame.draw.polygon(surface, (250, 250, 245),
                            [(x - .09 * d, .78 * d), (x + .09 * d, .78 * d), (x, .52 * d)])


DRAWERS = {
    'Mana': _mana,
    'Health': _health,
    'Damage': _damage,
    'Splash': _splash,
    'Armor': _armor,
    'Drain': _drain,
    'Devour': _devour,
}


def stat_icon(stat, size=18):
    """The icon for a stat at ``size`` pixels square, or None if it has none."""
    drawer = DRAWERS.get(stat)
    if drawer is None:
        return None
    key = (stat, size)
    if key not in _cache:
        big = size * SUPERSAMPLE
        shape = pygame.Surface((big, big), pygame.SRCALPHA)
        drawer(shape, big)

        outline = pygame.mask.from_surface(shape).to_surface(
            setcolor=(10, 10, 15, 255), unsetcolor=(0, 0, 0, 0))
        # Padding around the shape so its outline is not cut off at the edges.
        width = SUPERSAMPLE
        framed = pygame.Surface((big + width * 2, big + width * 2), pygame.SRCALPHA)
        for dx in (0, width, width * 2):
            for dy in (0, width, width * 2):
                if (dx, dy) != (width, width):
                    framed.blit(outline, (dx, dy))
        framed.blit(shape, (width, width))
        _cache[key] = pygame.transform.smoothscale(framed, (size, size))
    return _cache[key]
