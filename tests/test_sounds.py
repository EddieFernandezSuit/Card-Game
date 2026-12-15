import wave

import pygame

from card_game.core import sounds
from card_game.core.paths import asset_path
from card_game.core.sounds import CARD_DEATH, LEVEL_UP
from card_game.entities import card as card_module
from card_game.entities.card import LEVEL_UP_DELAY_FRAMES, Card


def record_sounds(monkeypatch):
    played = []
    monkeypatch.setattr(card_module, 'play_sound', lambda game, name: played.append(name))
    return played


def board(game, attacker_name, target_name):
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    attacker = Card(game, 0, attacker_name)
    target = Card(game, 1, target_name)
    target.emptyZone = type('Z', (), {'isFull': 1})()
    game.currentState.players = [type('P', (), {'field': [attacker]})(),
                                 type('P', (), {'field': [target]})()]
    return attacker, target


def test_sound_files_exist_and_are_short():
    for name in (LEVEL_UP, CARD_DEATH):
        with wave.open(asset_path(name)) as clip:
            seconds = clip.getnframes() / clip.getframerate()
        assert 0.3 < seconds < 1.5


def test_killing_a_card_plays_death_now_and_level_up_with_its_scroll(game, monkeypatch):
    played = record_sounds(monkeypatch)
    attacker, target = board(game, 'Shark', 'Jungle Delver')

    attacker.deal_damage(target)
    assert played == [CARD_DEATH]  # The death is heard as the hit lands

    attacker.stats_component.flush()
    assert played == [CARD_DEATH, LEVEL_UP]  # Level up as its +1 appears


def test_a_hit_that_does_not_kill_plays_neither(game, monkeypatch):
    played = record_sounds(monkeypatch)
    attacker, target = board(game, 'Jungle Delver', 'Shark')

    attacker.deal_damage(target)
    attacker.stats_component.flush()
    target.stats_component.flush()

    assert played == []


def test_play_sound_loads_each_file_once_and_survives_no_audio(game, monkeypatch):
    loads = []

    class FakeSound:
        def __init__(self, path):
            loads.append(path)

        def set_volume(self, volume):
            pass

        def play(self):
            pass

    monkeypatch.setattr(sounds, '_cache', {})
    monkeypatch.setattr(pygame.mixer, 'Sound', FakeSound)
    sounds.play_sound(game, LEVEL_UP)
    sounds.play_sound(game, LEVEL_UP)
    assert len(loads) == 1

    def no_audio(path):
        raise pygame.error('no audio device')

    monkeypatch.setattr(sounds, '_cache', {})
    monkeypatch.setattr(pygame.mixer, 'Sound', no_audio)
    sounds.play_sound(game, CARD_DEATH)  # Must not raise


def test_level_up_waits_until_after_the_death_sound(game, monkeypatch):
    played = record_sounds(monkeypatch)
    attacker, target = board(game, 'Bird', 'Jungle Delver')

    attacker.deal_damage(target)
    for _ in range(LEVEL_UP_DELAY_FRAMES - 1):
        attacker.stats_component.update()
    assert played == [CARD_DEATH]

    for _ in range(10):
        attacker.stats_component.update()
    assert played == [CARD_DEATH, LEVEL_UP]
