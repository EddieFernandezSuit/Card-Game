import pygame

from card_game.ai.computer import ComputerClient
from card_game.core.game_state import GameState
from card_game.entities import card_preview
from card_game.entities.card_preview import CardPreview, hovered_card, preview_lines
from card_game.entities.pass_turn_button import PassTurnButton
from card_game.entities.player import Player
from card_game.entities.turn_indicator import TurnIndicator, turn_label


class Client:
    def __init__(self, client_id=0, is_computer=False):
        self.client_id = client_id
        self.is_computer = is_computer

    def send(self, message):
        pass


def setup_match(game, decks=(['Bird'], [])):
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    game.currentState.client = Client()
    game.currentState.turn = 0
    game.currentState.selectedCard = None
    players = [Player(game, 0, list(decks[0])), Player(game, 1, list(decks[1]))]
    game.currentState.players = players
    return players


# Health labels

def test_health_label_never_shows_a_negative_number(game):
    player = Player(game, 0, ['Bird'])
    player.stats['Health'] = -3

    player.update()

    assert player.statsText['Health'].str == '0'


# Fatigue

def test_fatigue_grows_by_one_each_time(game):
    player = Player(game, 0, [])
    player.stats['Health'] = 20

    player.take_fatigue()
    player.take_fatigue()
    player.take_fatigue()

    assert player.stats['Health'] == 20 - 1 - 2 - 3


def test_starting_a_turn_with_an_empty_deck_causes_fatigue(game):
    human, opponent = setup_match(game)
    button = PassTurnButton(game)

    button.pass_turn()  # Opponent's turn starts; their deck is empty

    assert opponent.fatigue == 1
    assert opponent.stats['Health'] == 19


def test_drawing_from_a_deck_causes_no_fatigue(game):
    human, opponent = setup_match(game, decks=([], ['Bird'] * 10))
    button = PassTurnButton(game)

    button.pass_turn()

    assert opponent.fatigue == 0
    assert opponent.stats['Health'] == 20


def test_fatal_fatigue_ends_the_match(game, monkeypatch):
    ended = []
    monkeypatch.setattr('card_game.entities.player.end_match',
                        lambda game, winner: ended.append(winner))
    player = Player(game, 1, [])
    player.stats['Health'] = 1

    player.take_fatigue()

    assert ended == [0]


# Turn indicator

def test_turn_label_names_whose_turn_it_is(game):
    state = game.currentState
    state.client = Client(client_id=0)
    state.turn = 0
    assert turn_label(state) == 'Your Turn'

    state.turn = 1
    assert turn_label(state) == "Opponent's Turn"

    state.client = ComputerClient(game)
    assert turn_label(state) == "Computer's Turn"


def test_banner_appears_when_the_turn_changes_but_not_at_the_start(game):
    setup_match(game)
    indicator = TurnIndicator(game)

    indicator.update()
    assert indicator.banner_frames_left == 0

    game.currentState.turn = 1
    indicator.update()
    assert indicator.banner_frames_left > 0


# Card preview

def test_hovered_card_finds_cards_in_hand_and_on_field(game):
    human, _ = setup_match(game, decks=(['Bird'] * 5, []))
    hand_card = human.hand[0]
    point = hand_card.transform_component.rect.center

    assert hovered_card(game.currentState, point) is hand_card
    assert hovered_card(game.currentState, (-50, -50)) is None


def test_preview_lists_current_stats(game):
    human, _ = setup_match(game, decks=(['Bird'] * 5, []))
    card = human.hand[0]
    card.stats_component.set_stat('Health', 1)

    lines = preview_lines(card)
    texts = [text for _, text, _ in lines]

    assert '1 Health' in texts  # The preview spells out stat names
    assert ('Health', '1 Health') in [(stat, text) for stat, text, _ in lines]
    assert 'Bird' not in texts  # The name is drawn separately as the title


def test_preview_draws_beside_the_hovered_card(game, monkeypatch):
    human, _ = setup_match(game, decks=(['Bird'] * 5, []))
    card = human.hand[0]
    card.transform_component.update()  # Move the rect to the card's hand slot
    assert card.transform_component.rect.right < game.SCREEN_WIDTH
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: card.transform_component.rect.center)
    blits = []

    class Recorder:
        def blit(self, image, pos, *args):
            blits.append(pos)

    game.screen = Recorder()
    CardPreview(game, delay_ms=0).update()

    assert len(blits) == 1
    left, top = blits[0]
    assert left >= card.transform_component.rect.right
    assert 0 <= top <= game.SCREEN_HEIGHT


def hover_setup(game, monkeypatch):
    """Two hand cards, a controllable clock and mouse, and a draw counter."""
    human, _ = setup_match(game, decks=(['Bird', 'Turtle'] * 3, []))
    for card in human.hand:
        card.transform_component.update()
    now = {'ms': 0}
    mouse = {'pos': human.hand[0].transform_component.rect.center}
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: mouse['pos'])
    preview = CardPreview(game, delay_ms=1000, clock=lambda: now['ms'])
    drawn = []
    monkeypatch.setattr(preview, 'draw', drawn.append)
    return human, preview, now, mouse, drawn


def test_preview_waits_for_the_hover_delay(game, monkeypatch):
    human, preview, now, mouse, drawn = hover_setup(game, monkeypatch)

    preview.update()
    now['ms'] = 999
    preview.update()
    assert drawn == []

    now['ms'] = 1000
    preview.update()
    assert drawn == [human.hand[0]]


def test_moving_to_another_card_restarts_the_delay(game, monkeypatch):
    human, preview, now, mouse, drawn = hover_setup(game, monkeypatch)

    preview.update()
    now['ms'] = 800
    mouse['pos'] = human.hand[1].transform_component.rect.center
    preview.update()
    now['ms'] = 1500  # 1.5 s since the first card, only 0.7 s on this one
    preview.update()
    assert drawn == []

    now['ms'] = 1800
    preview.update()
    assert drawn == [human.hand[1]]


def test_leaving_the_card_hides_the_preview_and_resets(game, monkeypatch):
    human, preview, now, mouse, drawn = hover_setup(game, monkeypatch)

    preview.update()
    now['ms'] = 1000
    preview.update()
    assert len(drawn) == 1

    mouse['pos'] = (-50, -50)
    now['ms'] = 1100
    preview.update()
    mouse['pos'] = human.hand[0].transform_component.rect.center
    now['ms'] = 1200
    preview.update()
    assert len(drawn) == 1  # Back on the card, but the wait starts over


def test_card_art_is_loaded_once_per_card(game):
    card_preview._image_cache.clear()
    game.screen = pygame.Surface((10, 10))

    first = card_preview.card_art('Bird')
    second = card_preview.card_art('Bird')

    assert first is second
    assert first.get_size() == (card_preview.IMAGE_SIZE, card_preview.IMAGE_SIZE)


def test_play_state_draws_overlays_after_entities(game):
    from card_game import app

    calls = []
    state = GameState(game, 'play')
    state.overlays = [type('O', (), {'update': lambda self: calls.append('overlay')})()]
    game.currentState = state
    game.clock = type('C', (), {'get_fps': lambda self: 0})()

    app.update(game)

    assert calls == ['overlay']


def test_player_health_and_mana_labels_have_their_own_colours(game):
    from card_game.core.constants import HEALTH_COLOR, MANA_COLOR

    player = Player(game, 0, ['Bird'])

    assert player.statsText['Health'].color == HEALTH_COLOR
    assert player.statsText['Mana'].color == MANA_COLOR


def banner_widths(game, indicator, frames):
    widths = []
    for _ in range(frames):
        indicator.update()
        widths.append(indicator.banner_rect.width if indicator.banner_rect else 0)
    return widths


def test_turn_banner_is_a_scroll_that_unrolls_from_the_centre_then_rolls_up(game):
    from card_game.entities.turn_indicator import BANNER_FRAMES, ROLL_UP_FRAMES, UNROLL_FRAMES

    setup_match(game)
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    indicator = TurnIndicator(game)
    indicator.update()
    game.currentState.turn = 1

    opening = banner_widths(game, indicator, UNROLL_FRAMES)
    assert opening == sorted(opening) and opening[0] < opening[-1]
    assert abs(indicator.banner_rect.centerx - game.SCREEN_WIDTH / 2) <= 1  # Opens from the middle

    held = banner_widths(game, indicator, BANNER_FRAMES - UNROLL_FRAMES - ROLL_UP_FRAMES)
    assert len(set(held)) == 1 and held[0] >= opening[-1]
    assert held[0] < game.SCREEN_WIDTH  # A scroll, not a full-width band

    closing = banner_widths(game, indicator, ROLL_UP_FRAMES)
    assert closing == sorted(closing, reverse=True)
    indicator.update()
    assert indicator.banner_rect is None  # Gone once rolled up


def test_turn_banner_is_parchment_with_dark_ink(game):
    from card_game.entities.scroll import PARCHMENT
    from card_game.entities.turn_indicator import THEIR_TURN_INK, UNROLL_FRAMES

    setup_match(game)
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    indicator = TurnIndicator(game)
    indicator.update()
    game.currentState.turn = 1
    for _ in range(UNROLL_FRAMES + 1):
        indicator.update()

    area = indicator.banner_rect
    colors = {tuple(game.screen.get_at((x, y)))[:3]
              for x in range(area.left, area.right, 2) for y in range(area.top, area.bottom, 2)}
    assert PARCHMENT in colors
    assert THEIR_TURN_INK in colors


def test_scroll_open_amount_unrolls_holds_and_rolls_up():
    from card_game.entities.scroll import open_amount

    assert open_amount(0, 100, 10, 10) == 0
    assert 0 < open_amount(5, 100, 10, 10) < 1
    assert open_amount(50, 100, 10, 10) == 1
    assert 0 < open_amount(95, 100, 10, 10) < 1
    assert open_amount(100, 100, 10, 10) == 0
