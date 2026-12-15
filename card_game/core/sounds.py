"""Play short sound effects, loading each file only once."""

import pygame

from card_game.core.paths import asset_path

LEVEL_UP = 'sounds/level_up.wav'
CARD_DEATH = 'sounds/card_death.wav'

_cache = {}


def play_sound(game, name):
    """Play ``name`` (a path under assets/) at the game's volume.

    Does nothing if sound is unavailable, e.g. no audio device.
    """
    try:
        sound = _cache.get(name)
        if sound is None:
            sound = _cache[name] = pygame.mixer.Sound(asset_path(name))
        sound.set_volume(game.volume)
        sound.play()
    except pygame.error:
        pass
