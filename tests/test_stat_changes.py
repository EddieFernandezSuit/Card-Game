import pygame

from card_game.components.stats_component import FIRST_SHOW_FRAMES, SHOW_SPACING_FRAMES
from card_game.core.constants import LIGHT_GREEN, LIGHT_RED, LIGHTCYAN, WHITE
from card_game.entities.card import FLASH_FRAMES, GROW_FRAMES, SHAKE_FRAMES, Card
from card_game.entities.player import Player
from card_game.entities.stat_popup import (
    GAIN_INK, LOSS_INK, POPUP_FRAMES, UNROLL_FRAMES, StatPopup, change_color, change_text)


def card_on_screen(game, name='Bird', player_num=0):
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    card = Card(game, player_num, name)
    card.transform_component.position = pygame.Vector2(200, 200)
    card.update()
    return card


def popups(game):
    return [obj for obj in game.currentState.gameObjects if isinstance(obj, StatPopup)]


def tick(entity, frames):
    for _ in range(frames):
        entity.stats_component.update()


# Timing

def test_value_changes_now_but_the_number_changes_with_its_popup(game):
    card = card_on_screen(game)

    card.stats_component.set_stat('Health', 1)

    assert card.stats['Health'] == 1  # Game rules see the new value at once
    assert card.statsText['Health'].str == '3'
    assert popups(game) == []

    tick(card, FIRST_SHOW_FRAMES)

    assert card.statsText['Health'].str == '1'
    assert len(popups(game)) == 1


def test_several_changes_are_shown_one_at_a_time(game):
    card = card_on_screen(game)

    card.stats_component.set_stat('Health', 5)
    card.stats_component.set_stat('Damage', 2)

    tick(card, FIRST_SHOW_FRAMES)
    assert card.statsText['Health'].str == '5'
    assert card.statsText['Damage'].str == '1'

    tick(card, SHOW_SPACING_FRAMES)
    assert card.statsText['Damage'].str == '2'
    assert len(popups(game)) == 2


def test_devour_gains_are_shown_in_turn(game):
    shark = card_on_screen(game, 'Shark', player_num=1)
    victim = Card(game, 0, 'Jungle Delver')
    victim.emptyZone = type('Z', (), {'isFull': 1})()
    game.currentState.players = [type('P', (), {'field': [victim]})(),
                                 type('P', (), {'field': [shark]})()]
    before = dict(shark.stats)

    shark.deal_damage(victim)

    queued = [item[1] for item in shark.stats_component.pending]
    assert len(queued) >= 2
    waits = [item[0] for item in shark.stats_component.pending]
    assert waits == sorted(waits) and len(set(waits)) == len(waits)
    assert shark.stats['Health'] > before['Health']  # Already applied


# Popups

def test_popup_text_and_colour_follow_the_change():
    assert change_text(2) == '+2' and change_color(2) == GAIN_INK
    assert change_text(-3) == '-3' and change_color(-3) == LOSS_INK
    assert change_text(0) == '0'


def test_popup_starts_at_the_changed_stat(game):
    card = card_on_screen(game)

    card.stats_component.set_stat('Damage', 4)
    card.stats_component.flush()

    popup = popups(game)[0]
    icon = card.statIcons['Damage'].position
    number = card.statsText['Damage']
    number_right = number.transform_component.position.x + number.font.size(number.str)[0]
    icon_middle = icon.y + card.statIcons['Damage'].image.get_height() / 2
    # On the same line, just right of the number, so other stats stay visible
    assert number_right < popup.start.x <= number_right + 10
    assert abs(popup.start.y - icon_middle) <= 3


def scroll_widths(popup, frames):
    widths = []
    for _ in range(frames):
        popup.update()
        widths.append(popup.rect().width)
    return widths


def test_scroll_unrolls_right_holds_then_rolls_up_and_goes(game):
    card = card_on_screen(game)
    card.stats_component.set_stat('Health', 1)
    card.stats_component.flush()
    popup = popups(game)[0]
    left = popup.rect().left

    opening = scroll_widths(popup, UNROLL_FRAMES)
    assert opening == sorted(opening) and opening[0] < opening[-1]

    held = scroll_widths(popup, POPUP_FRAMES - 2 * UNROLL_FRAMES)
    assert len(set(held)) == 1 and held[0] == opening[-1]

    closing = scroll_widths(popup, UNROLL_FRAMES - 1)
    assert closing == sorted(closing, reverse=True) and closing[-1] < held[0]
    assert popup.rect().left == left  # Anchored at the stat; only the right end moves

    for _ in range(5):
        popup.update()
    assert popup not in game.currentState.gameObjects


def test_scroll_shows_the_change_in_coloured_ink(game):
    card = card_on_screen(game)
    card.stats_component.set_stat('Health', 1)
    card.stats_component.flush()
    popup = popups(game)[0]
    for _ in range(UNROLL_FRAMES + 1):
        popup.update()

    area = popup.rect()
    pixels = {tuple(game.screen.get_at((x, y)))[:3]
              for x in range(area.left, area.right) for y in range(area.top, area.bottom)}
    assert any(r > 120 and g < 80 and b < 80 for r, g, b in pixels)  # Red ink for a loss


def test_a_destroyed_card_still_shows_the_killing_blow(game):
    card = card_on_screen(game)
    card.emptyZone = type('Z', (), {'isFull': 1})()
    game.currentState.players = [type('P', (), {'field': [card]})()]
    card.stats_component.set_stat('Health', -1)

    card.delete()

    assert [p.change for p in popups(game)] == [-4]


# Colours and pulse

def test_stat_colours_show_damage_buffs_and_growth(game):
    card = card_on_screen(game, 'Jungle Delver')  # Grows in Health

    assert card.stat_color('Health') == LIGHTCYAN
    assert card.stat_color('Damage') == WHITE

    card.stats_component.set_stat('Health', 0)
    card.stats_component.set_stat('Damage', 3)
    card.stats_component.flush()
    assert card.stat_color('Health') == LIGHT_RED
    assert card.stat_color('Damage') == LIGHT_GREEN


def test_changed_number_pulses_bigger_then_settles(game):
    card = card_on_screen(game)
    small, medium = game.fonts['small'], game.fonts['medium']

    card.stats_component.set_stat('Health', 1)
    card.stats_component.flush()
    card.update()

    text = card.statsText['Health']
    assert text.font is medium and text.color == LIGHT_RED

    for _ in range(GROW_FRAMES):
        card.update()
    assert text.font is small

    for _ in range(FLASH_FRAMES):
        card.update()
    assert 'Health' not in card.stat_flash
    assert text.color == LIGHT_RED  # Still damaged, so it stays red


# Hit shake

def test_losing_health_shakes_the_card_then_it_settles(game):
    card = card_on_screen(game)

    card.stats_component.set_stat('Health', 2)
    card.stats_component.flush()
    assert card.hit_frames == SHAKE_FRAMES

    offsets = []
    for _ in range(SHAKE_FRAMES + 2):
        card.update()
        offsets.append(card.image_component.position_offset.x)

    assert any(abs(x) > 1 for x in offsets)
    assert offsets[-1] == 0
    assert card.hit_frames == 0


def test_gaining_health_does_not_shake(game):
    card = card_on_screen(game)

    card.stats_component.set_stat('Health', 6)
    card.stats_component.flush()

    assert card.hit_frames == 0


def test_hit_flash_is_drawn_while_shaking(game, monkeypatch):
    card = card_on_screen(game)
    drawn = []
    monkeypatch.setattr(card.target_highlight, 'draw_hit_flash', lambda: drawn.append(True))

    card.target_highlight.update()
    assert drawn == []

    card.on_hit()
    card.target_highlight.update()
    assert drawn == [True]


# Players

def test_player_changes_unroll_right_of_the_number_and_flash(game):
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    player = Player(game, 0, ['Bird'])

    player.stats_component.set_stat('Health', 17)
    player.stats_component.flush()
    player.update()

    popup = popups(game)[0]
    number = player.statsText['Health']
    number_right = number.transform_component.position.x + number.font.size(number.str)[0]
    # Same side as on cards: after the number
    assert number_right < popup.start.x <= number_right + 10
    for _ in range(UNROLL_FRAMES):
        popup.update()
    assert popup.rect().right <= game.SCREEN_WIDTH  # Fits on screen
    assert player.statsText['Health'].color == WHITE

    for _ in range(40):
        player.update()
    assert player.statsText['Health'].color != WHITE


def test_colour_matches_the_number_shown_until_its_popup_plays(game):
    card = card_on_screen(game)  # Bird: 1 Damage, grows in Damage

    card.stats_component.set_stat('Damage', 3)
    card.update()
    assert card.statsText['Damage'].str == '1'
    assert card.statsText['Damage'].color == LIGHTCYAN  # Not green yet

    card.stats_component.flush()
    for _ in range(FLASH_FRAMES + 1):
        card.update()
    assert card.statsText['Damage'].color == LIGHT_GREEN


def test_a_newer_change_replaces_that_stats_popup(game):
    card = card_on_screen(game)

    card.stats_component.set_stat('Health', 1)
    card.stats_component.set_stat('Health', 2)
    card.stats_component.set_stat('Damage', 2)
    card.stats_component.flush()

    shown = sorted((p.text, p.start.y) for p in popups(game))
    assert [text for text, _ in shown] == ['+1', '+1']  # Health +1, Damage +1
    assert shown[0][1] != shown[1][1]  # On different lines


def test_player_mana_scroll_starts_after_the_whole_label(game):
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    player = Player(game, 0, ['Bird'])
    player.totalMana = 3
    player.stats['Mana'] = 3

    player.stats_component.set_stat('Mana', 1)
    player.stats_component.flush()

    number = player.statsText['Mana']
    label_right = number.transform_component.position.x + number.font.size('1/3')[0]
    assert popups(game)[0].start.x > label_right
