import pygame

from card_game.core.constants import (
    CYAN,
    FONT_SIZE_LARGE,
    FONT_SIZE_MEDIUM,
    FONT_SIZE_SMALL,
    GOLD,
    LIGHT_RED,
)
from card_game.core.game_state import GameState
from card_game.entities.panel import ButtonPanel, Panel
from card_game.entities.player import Player
from card_game.entities.text import Text
from card_game.states.victory import (
    back_to_menu,
    create_victory_state,
    end_match,
    play_again,
    victory_details,
)
from card_game.entities.victory_effects import Backdrop, Confetti


class FakeMusic:
    def __init__(self):
        self.stop_calls = 0

    def stop(self):
        self.stop_calls += 1


class FakeSocket:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeClient:
    def __init__(self, client_id):
        self.client_id = client_id
        self.client = FakeSocket()
        self.sent = []
        self.update_game_state = None

    def send(self, message):
        self.sent.append(message)


class FakeScreen:
    def get_size(self):
        return (1500, 750)


class FakeGame:
    def __init__(self, client_id=0):
        self.SCREEN_WIDTH = 1500
        self.SCREEN_HEIGHT = 750
        self.volume = .2
        self.fonts = {
            'small': pygame.font.SysFont('freesansbold', FONT_SIZE_SMALL),
            'medium': pygame.font.SysFont('freesansbold', FONT_SIZE_MEDIUM),
            'large': pygame.font.SysFont('freesansbold', FONT_SIZE_LARGE),
        }
        self.screen = FakeScreen()
        self.states = {
            'menu': GameState(self, 'menu'),
            'play': GameState(self, 'play'),
            'victory': GameState(self, 'victory', create_victory_state),
        }
        self.play_state = self.states['play']
        self.play_state.background_music = FakeMusic()
        self.play_state.client = FakeClient(client_id)
        self.currentState = self.play_state
        self.set_state_calls = []

    def set_state(self, name):
        self.set_state_calls.append(name)
        self.currentState = self.states[name]
        if not self.currentState.is_state_created:
            self.currentState.is_state_created = True
            self.currentState.create()


def victory_texts(state):
    return [entity.str for entity in state.gameObjects if isinstance(entity, Text)]


def test_end_match_stops_music_disconnects_and_shows_victory():
    game = FakeGame(client_id=1)

    end_match(game, 0)

    assert game.currentState.state_name == 'victory'
    assert game.currentState.winner_num == 0
    assert game.currentState.local_client_id == 1
    assert game.play_state.background_music.stop_calls == 1
    assert game.play_state.client.sent == [{'leave_game': ''}]
    assert game.play_state.client.client.closed is True
    assert game.currentState.gameObjects


def test_end_match_ignores_repeated_calls():
    game = FakeGame()

    end_match(game, 1)
    objects = game.currentState.gameObjects
    end_match(game, 0)

    assert game.currentState.winner_num == 1
    assert game.currentState.gameObjects is objects
    assert game.play_state.client.sent == [{'leave_game': ''}]


def test_victory_screen_congratulates_the_local_winner():
    game = FakeGame(client_id=0)

    end_match(game, 0)

    texts = victory_texts(game.currentState)
    assert 'You Win!' in texts
    assert 'Player 1 wins' in texts


def test_victory_screen_shows_loss_for_the_local_loser():
    game = FakeGame(client_id=0)

    end_match(game, 1)

    texts = victory_texts(game.currentState)
    assert 'You Lose!' in texts
    assert 'Player 2 wins' in texts


def test_victory_screen_returns_to_menu():
    game = FakeGame()

    end_match(game, 0)
    back_to_menu(game)

    assert game.set_state_calls == ['victory', 'menu']
    assert game.currentState.state_name == 'menu'


def test_losing_player_ends_match_with_other_player_as_winner():
    game = FakeGame(client_id=0)
    game.play_state.players = [Player(game, 0), Player(game, 1)]

    game.play_state.players[0].delete()

    assert game.currentState.state_name == 'victory'
    assert game.currentState.winner_num == 1


def test_victory_details_use_outcome_colours():
    assert victory_details(0, 0) == ('You Win!', 'Player 1 wins', 'Victory', GOLD)
    assert victory_details(1, 0) == ('You Lose!', 'Player 2 wins', 'Defeat', LIGHT_RED)
    assert victory_details(0, None) == ('Player 1 Wins!', '', 'Match Over', GOLD)
    assert victory_details(None, None) == ('Game Over', '', 'Match Over', CYAN)


def test_victory_screen_has_a_styled_dialog():
    game = FakeGame(client_id=0)

    end_match(game, 0)

    panels = [e for e in game.currentState.gameObjects if isinstance(e, Panel)]
    assert any(not isinstance(e, ButtonPanel) for e in panels)
    assert any(isinstance(e, ButtonPanel) for e in panels)
    assert len(panels) >= 4

    texts = victory_texts(game.currentState)
    assert 'VICTORY' in texts
    assert 'Back to Menu' in texts


def test_victory_title_uses_the_win_colour():
    game = FakeGame(client_id=0)

    end_match(game, 0)

    title = next(e for e in game.currentState.gameObjects
                 if isinstance(e, Text) and e.str == 'You Win!')
    assert title.color == GOLD



def finished_match(game, turns=7):
    """Give the play state players and stats, as a real match would."""
    game.play_state.players = [Player(game, 0, ['Bird']), Player(game, 1, ['Bird'])]
    game.play_state.players[1].stats['Health'] = -2
    game.play_state.match_stats = {'turns': turns, 'played': [3, 4], 'destroyed': [2, 1]}


def test_victory_screen_shows_match_stats_for_the_local_player():
    game = FakeGame(client_id=0)
    finished_match(game)

    end_match(game, 0)

    assert game.currentState.summary == {
        'turns': 7, 'health': [20, 0], 'played': [3, 4], 'destroyed': [2, 1],
    }
    texts = victory_texts(game.currentState)
    assert 'Won in 7 turns' in texts
    for label in ('Your Health', 'Their Health', 'Cards Played', 'Destroyed'):
        assert label in texts
    assert texts.index('Your Health') > texts.index('20')


def test_loss_subtitle_counts_turns_and_handles_one_turn():
    game = FakeGame(client_id=0)
    finished_match(game, turns=1)

    end_match(game, 1)

    assert 'Lost in 1 turn' in victory_texts(game.currentState)


def test_play_again_is_offered_only_when_the_match_allows_a_rematch():
    game = FakeGame()
    end_match(game, 0)
    assert 'Play Again' not in victory_texts(game.currentState)

    game = FakeGame()
    rematches = []
    game.play_state.rematch = lambda: rematches.append(True)
    end_match(game, 0)
    assert 'Play Again' in victory_texts(game.currentState)

    play_again(game)
    assert rematches == [True]


def test_confetti_only_for_a_win():
    game = FakeGame(client_id=0)
    end_match(game, 0)
    assert any(isinstance(e, Confetti) for e in game.currentState.gameObjects)

    game = FakeGame(client_id=0)
    end_match(game, 1)
    assert not any(isinstance(e, Confetti) for e in game.currentState.gameObjects)


def test_backdrop_uses_a_snapshot_of_the_final_board():
    game = FakeGame(client_id=0)
    game.screen = pygame.Surface((1500, 750))

    end_match(game, 0)

    backdrop = next(e for e in game.currentState.gameObjects if isinstance(e, Backdrop))
    assert backdrop.snapshot is not None
