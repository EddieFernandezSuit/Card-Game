from card_game.core.game_state import GameState
from card_game.entities.text import Text
from card_game.network.network import HOST
from card_game.states import connect


def refuse_connection(*args, **kwargs):
    raise ConnectionRefusedError(10061, 'target machine actively refused it')


def open_lobby_without_server(game, monkeypatch):
    monkeypatch.setattr(connect, 'Client', refuse_connection)
    game.screen.get_size = lambda: (game.SCREEN_WIDTH, game.SCREEN_HEIGHT)
    state = GameState(game, 'connect', connect.create_connect_state)
    game.states = {'connect': state}
    game.currentState = state
    connect.create_connect_state(game)
    return state


def test_unreachable_server_leaves_no_client_and_shows_message(game, monkeypatch):
    state = open_lobby_without_server(game, monkeypatch)

    assert state.client is None
    messages = [obj.str for obj in state.gameObjects if isinstance(obj, Text)]
    assert any("Can't reach the server" in message for message in messages)
    assert not any(HOST in message for message in messages)


def test_lobby_buttons_do_nothing_without_server(game, monkeypatch):
    state = open_lobby_without_server(game, monkeypatch)

    connect.create_room(game)
    connect.click_on_room(game, 0)

    assert not hasattr(state, 'YOU_ARE_IN_ROOM_TEXT')
