import json
import os

from card_game.core.paths import asset_path, data_path
from card_game.entities.card import Card


def load(name):
    with open(data_path(name)) as f:
        return json.load(f)


def test_every_card_has_art():
    for name in load('card_data.json'):
        art = asset_path('images', name.lstrip('_').lower() + '.jpg')
        assert os.path.exists(art), name


def test_ant_is_a_cheap_armoured_card_that_grows_armour(game):
    ant = Card(game, 0, 'Ant')

    assert ant.stats['Mana'] == 2
    assert ant.stats['Armor'] == 1
    assert ant.stats['Growth Type'] == 'Armor'
    assert ant.image_component.image is not None


def test_ant_shrugs_off_one_damage_hits(game):
    import pygame
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    delver = Card(game, 0, 'Jungle Delver')
    ant = Card(game, 1, 'Ant')
    game.currentState.players = [type('P', (), {'field': [delver]})(),
                                 type('P', (), {'field': [ant]})()]

    delver.deal_damage(ant)

    assert ant.stats['Health'] == 2


def test_starter_decks_are_varied_and_use_real_cards():
    cards = load('card_data.json')
    decks = list(load('decks.json').values())

    assert len(decks) >= 3
    for deck in decks[:3]:
        names = [entry['name'] for entry in deck]
        assert all(name in cards for name in names)
        assert len(set(names)) >= 5  # A mix of cards, not one or two
        assert sum(entry['quantity'] for entry in deck) == 20
        assert 'Ant' in names

    # Each starter deck has its own mix
    mixes = [tuple(sorted((e['name'], e['quantity']) for e in deck)) for deck in decks[:3]]
    assert len(set(mixes)) == 3
