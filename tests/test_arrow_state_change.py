import pygame

from card_game.core.constants import FONT_SIZE_LARGE, FONT_SIZE_MEDIUM, FONT_SIZE_SMALL
from card_game.core.game_state import GameState
from card_game.entities.arrow import Arrow
from card_game.entities.card import Card
from card_game.entities.player import Player
from card_game.states.victory import create_victory_state


class FakeSocket:
    def close(self):
        pass


class FakeClient:
    def __init__(self):
        self.client_id = 0
        self.client = FakeSocket()
        self.sent = []

    def send(self, message):
        self.sent.append(message)


class FakeScreen:
    def blit(self, *args, **kwargs):
        pass

    def get_size(self):
        return (1500, 750)


class FakeGame:
    def __init__(self):
        self.SCREEN_WIDTH = 1500
        self.SCREEN_HEIGHT = 750
        self.volume = 0.2
        self.events = []
        self.screen = FakeScreen()
        self.fonts = {
            'small': pygame.font.SysFont('freesansbold', FONT_SIZE_SMALL),
            'medium': pygame.font.SysFont('freesansbold', FONT_SIZE_MEDIUM),
            'large': pygame.font.SysFont('freesansbold', FONT_SIZE_LARGE),
        }
        self.states = {
            'menu': GameState(self, 'menu'),
            'play': GameState(self, 'play'),
            'victory': GameState(self, 'victory', create_victory_state),
        }
        self.currentState = self.states['play']
        self.currentState.client = FakeClient()

    def set_state(self, name):
        self.currentState = self.states[name]
        if not self.currentState.is_state_created:
            self.currentState.is_state_created = True
            self.currentState.create()


def make_game_with_fatal_arrow():
    game = FakeGame()
    players = [
        Player(game, 0, cards_in_deck=['Bird']),
        Player(game, 1, cards_in_deck=['Bird']),
    ]
    game.currentState.players = players
    game.currentState.arrowFlies = 1

    attacker = Card(game, 0, 'Bird')
    attacker.place = 'field'
    players[0].field.append(attacker)
    attacker.transform_component.rect.center = (100, 100)

    target = players[1]
    target.transform_component.rect = pygame.Rect(250, 50, 100, 100)
    target.stats['Health'] = 1

    arrow = Arrow(game, attacker, target)
    arrow.transform_component.rect.center = target.transform_component.rect.center
    return game, arrow


def test_arrow_killing_a_player_switches_to_victory_without_crashing():
    game, arrow = make_game_with_fatal_arrow()

    arrow.update()

    assert game.currentState.state_name == 'victory'
    assert game.states['play'].arrowFlies == 0


def test_state_stops_updating_objects_after_a_state_switch():
    game, arrow = make_game_with_fatal_arrow()

    class Spy:
        def __init__(self):
            self.updates = 0

        def update(self):
            self.updates += 1

    before, after = Spy(), Spy()
    state = GameState(game, 'test', gameObjects=[before, arrow, after])
    game.currentState = state

    state.update_objects()

    assert before.updates == 1
    assert after.updates == 0
    assert game.currentState.state_name == 'victory'


def test_arrows_are_drawn_smaller_than_their_image():
    from card_game.entities.arrow import ARROW_SCALE
    from card_game.core.paths import asset_path

    pygame.display.init()
    pygame.display.set_mode((1, 1))
    full = pygame.image.load(asset_path('images/arrow.jpg'))
    assert ARROW_SCALE < 1
    # A vertical arrow is not rotated much, so its size shows the scale
    game = FakeGame()
    game.currentState = GameState(game, 'play')
    origin = type('O', (), {})()
    target = type('T', (), {})()
    origin.transform_component = type('TC', (), {'rect': pygame.Rect(100, 300, 10, 10)})()
    target.transform_component = type('TC', (), {'rect': pygame.Rect(100, 100, 10, 10)})()
    arrow = Arrow(game, origin, target)
    width, height = arrow.image_component.image.get_size()
    assert height <= full.get_height() * ARROW_SCALE + 2
    assert height >= full.get_height() * ARROW_SCALE - 2
