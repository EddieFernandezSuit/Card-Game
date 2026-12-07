import json
import threading

from card_game import server as server_module
from card_game.entities.player import Player
from card_game.network.network import NetworkObject, Server


class ScriptedSocket:
    """Socket that replays client messages, then reports a disconnect."""

    def __init__(self, messages):
        self.chunks = [(json.dumps(m) + '\n').encode() for m in messages]
        self.sent = []

    def recv(self, n):
        return self.chunks.pop(0) if self.chunks else b''

    def sendall(self, data):
        message = json.loads(data)
        message.pop('timestamp', None)
        self.sent.append(message)


def make_server():
    server = Server.__new__(Server)
    server.clients = []
    server.rooms = {}
    server.next_room_id = 0
    server._clients_lock = threading.Lock()
    server._rooms_lock = threading.Lock()
    return server


def test_leaving_a_game_does_not_reuse_room_ids():
    server = make_server()
    first = ScriptedSocket([{'create_room': 'new_room'}, {'leave_game': ''}])
    server.client_thread(first, 0)

    second = ScriptedSocket([{'create_room': 'new_room'}])
    server.client_thread(second, 1)

    assert {'joined_room': 0} in first.sent
    assert {'joined_room': 1} in second.sent


def test_network_threads_are_daemon_threads():
    network = NetworkObject.__new__(NetworkObject)
    done = threading.Event()

    thread = network.start_thread(done.set)
    thread.join(1)

    assert done.is_set()
    assert thread.daemon


def test_server_main_waits_for_listening_thread(monkeypatch):
    class FakeServer:
        def __init__(self, port):
            self.thread = threading.Thread(target=lambda: None)
            self.thread.start()

    monkeypatch.setattr(server_module, 'Server', FakeServer)
    server_module.main()  # Returns once the listening thread has stopped


class RecordingClient:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


def test_only_the_local_player_sends_its_deck(game):
    game.currentState.client = RecordingClient()

    Player(game, 1, ['Bird', 'Turtle'])  # Opponent, deck came from network
    assert game.currentState.client.sent == []

    Player(game, 0)  # Local player, deck read from decks.json
    assert [list(m) for m in game.currentState.client.sent] == [['deck']]


def test_players_do_not_share_default_decks(game):
    first = Player(game, 0, [])
    second = Player(game, 1, [])
    first.deck.append('card')

    assert second.deck == []
