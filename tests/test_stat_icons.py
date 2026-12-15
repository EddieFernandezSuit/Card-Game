import json

import pygame
import pytest

from card_game.core.paths import data_path
from card_game.core.stat_icons import DRAWERS, stat_icon
from card_game.entities.card import Card
from card_game.entities.stat_icon import StatIcon

CARD_STATS = ['Mana', 'Health', 'Damage', 'Splash', 'Armor', 'Drain', 'Devour']


def test_every_card_stat_has_an_icon():
    with open(data_path('card_data.json')) as card_file:
        card_data = json.load(card_file)
    used = {key for card in card_data.values() for key in card
            if key not in ('Name', 'Growth Type')}

    assert used <= set(DRAWERS)


@pytest.mark.parametrize('stat', CARD_STATS)
def test_icons_are_square_and_visible(stat):
    icon = stat_icon(stat, 20)

    assert icon.get_size() == (20, 20)
    assert icon.get_bounding_rect().width > 10  # Something was drawn


def test_icons_are_cached_and_unknown_stats_have_none():
    assert stat_icon('Health', 20) is stat_icon('Health', 20)
    assert stat_icon('Name') is None


def card_on_screen(game, name):
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    card = Card(game, 0, name)
    card.transform_component.position = pygame.Vector2(100, 100)
    card.update()
    return card


def test_card_shows_an_icon_and_number_for_each_stat(game):
    card = card_on_screen(game, 'Bird')

    assert set(card.statIcons) == {'Mana', 'Health', 'Damage'}
    assert card.statsText['Health'].str == '3'
    assert card.statsText['Name'].str == 'Bird'


def test_icons_sit_left_of_their_numbers_on_the_same_line(game):
    card = card_on_screen(game, 'Bird')

    for stat, icon in card.statIcons.items():
        text = card.statsText[stat].transform_component.position
        assert icon.position.x < text.x
        # Vertically within the text's line
        assert text.y - 1 <= icon.position.y <= text.y + card.statsText['Name'].height


def test_stat_change_updates_the_number_only(game):
    card = card_on_screen(game, 'Bird')

    card.stats_component.set_stat('Health', 5)
    card.stats_component.flush()

    assert card.statsText['Health'].str == '5'


def test_a_stat_that_starts_at_zero_gains_an_icon_when_it_grows(game):
    card = card_on_screen(game, 'Bird')
    assert 'Armor' not in card.statIcons

    card.stats_component.set_stat('Armor', 1)
    card.stats_component.flush()

    assert isinstance(card.statIcons['Armor'], StatIcon)
    assert card.statsText['Armor'].str == '1'


def test_destroying_a_card_removes_its_icons(game):
    card = card_on_screen(game, 'Bird')
    game.currentState.players = [type('P', (), {'field': [card]})()]
    card.emptyZone = type('Z', (), {'isFull': 1})()
    icons = list(card.statIcons.values())

    card.delete()

    assert not any(icon in game.currentState.gameObjects for icon in icons)


def test_player_stats_show_an_icon_beside_each_number(game):
    from card_game.entities.player import Player

    player = Player(game, 0, ['Bird'])
    player.update()

    assert set(player.statIcons) == {'Health', 'Mana'}
    assert player.statsText['Health'].str == '20'
    assert player.statsText['Mana'].str == '1/1'
    for stat, icon in player.statIcons.items():
        text = player.statsText[stat].transform_component.position
        assert icon.position.x < text.x
        assert text.y <= icon.position.y < text.y + player.statsText[stat].height


def test_card_stats_have_a_dark_backing_behind_them(game):
    card = card_on_screen(game, 'Bird')
    objects = game.currentState.gameObjects
    backing = card.statBacking

    for stat, icon in card.statIcons.items():
        text = card.statsText[stat].transform_component
        text_rect = pygame.Rect(text.position, text.rect.size)
        assert backing.rect.collidepoint(icon.position)
        assert backing.rect.left <= text_rect.left and text_rect.right <= backing.rect.right
        # Drawn underneath: created before the icons and numbers
        assert objects.index(backing) < objects.index(icon)
        assert objects.index(backing) < objects.index(card.statsText[stat])

    name = card.statsText['Name'].transform_component
    assert backing.rect.top >= name.position.y + card.statsText['Name'].height - 2


def test_destroying_a_card_removes_its_backing(game):
    card = card_on_screen(game, 'Bird')
    game.currentState.players = [type('P', (), {'field': [card]})()]
    card.emptyZone = type('Z', (), {'isFull': 1})()

    card.delete()

    assert card.statBacking not in game.currentState.gameObjects
