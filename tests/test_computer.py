import pygame

from card_game.ai import computer
from card_game.ai.computer import ComputerClient, choose_action, load_deck
from card_game.core.game_state import GameState
from card_game.entities.player import Player
from card_game.network.session import disconnect_client
from card_game.states.play import click_play, try_pass_turn


def make_players(game, human_cards, computer_cards):
    players = [Player(game, 0, human_cards), Player(game, 1, computer_cards)]
    game.currentState.players = players
    game.currentState.selectedCard = None
    game.currentState.arrowFlies = 0
    return players


def put_on_field(player, card):
    """Place a card from the player's hand into their first free zone."""
    zone = next(zone for zone in player.zones if not zone.isFull)
    zone.isFull = True
    card.place = 'field'
    card.emptyZone = zone
    player.hand.remove(card)
    player.field.append(card)


def test_plays_most_expensive_affordable_card(game):
    human, bot = make_players(game, [], ['Jungle Delver', 'Bird', 'Shark'])
    bot.stats['Mana'] = 2

    assert choose_action(bot, human) == {'play': 'Bird'}


def test_attacks_player_when_their_field_is_empty(game):
    human, bot = make_players(game, [], ['Bird'])
    put_on_field(bot, bot.hand[0])
    bot.stats['Mana'] = 0

    assert choose_action(bot, human) == {
        'attacker': {'player_num': 1, 'field_id': 0},
        'targets': [{'player_num': 0, 'field_id': 'player'}],
    }


def test_attacks_the_card_it_can_destroy(game):
    human, bot = make_players(game, ['Shark', 'Jungle Delver'], ['Bird'])
    for card in list(human.hand):
        put_on_field(human, card)
    put_on_field(bot, bot.hand[0])
    bot.stats['Mana'] = 0

    action = choose_action(bot, human)

    jungle_delver_index = [card.name for card in human.field].index('Jungle Delver')
    assert action['targets'] == [{'player_num': 0, 'field_id': jungle_delver_index}]


def test_passes_when_nothing_is_left_to_do(game):
    human, bot = make_players(game, [], ['Shark'])
    bot.stats['Mana'] = 0

    assert choose_action(bot, human) == {'pass': True}


def test_load_deck_uses_seat_one_deck():
    names = load_deck()
    assert names
    assert all(isinstance(name, str) for name in names)


def test_answers_the_players_deck_with_its_own(game, monkeypatch):
    monkeypatch.setattr(computer, 'load_deck', lambda: ['Bird'])
    client = ComputerClient(game)
    received = []
    client.update_game_state = received.append

    client.send({'deck': ['Turtle']})
    client.process_messages()

    assert received == [{'deck': ['Bird']}]


def test_can_be_disconnected_like_a_network_client(game):
    disconnect_client(ComputerClient(game))


def test_computer_wins_against_a_player_who_only_passes(game):
    """Run a whole offline match through the real play-state code."""
    game.events = []
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    game.states = {
        'play': GameState(game, 'play'),
        'connect': GameState(game, 'connect'),
        'victory': GameState(game, 'victory', lambda game: None),
    }
    game.set_state = lambda name: setattr(game, 'currentState', game.states[name])

    click_play(game, ComputerClient(game, think_frames=1))
    play_state = game.states['play']

    for _ in range(20000):
        if game.currentState is not play_state:
            break
        play_state.update_objects()
        play_state.process_network()
        if play_state.turn == 0 and not play_state.arrowFlies:
            try_pass_turn(game)

    assert game.currentState is game.states['victory']
    assert game.states['victory'].winner_num == 1


def test_match_stats_count_turns_and_plays(game):
    """The stats the victory screen shows are counted during a real match."""
    game.events = []
    game.screen = pygame.Surface((game.SCREEN_WIDTH, game.SCREEN_HEIGHT))
    game.states = {
        'play': GameState(game, 'play'),
        'connect': GameState(game, 'connect'),
        'victory': GameState(game, 'victory', lambda game: None),
    }
    game.set_state = lambda name: setattr(game, 'currentState', game.states[name])

    click_play(game, ComputerClient(game, think_frames=1))
    play_state = game.states['play']
    for _ in range(20000):
        if game.currentState is not play_state:
            break
        play_state.update_objects()
        play_state.process_network()
        if play_state.turn == 0 and not play_state.arrowFlies:
            try_pass_turn(game)

    stats = play_state.match_stats
    assert stats['turns'] > 1
    assert stats['played'][0] == 0  # The human only passed
    assert stats['played'][1] > 0
    assert game.states['victory'].summary['health'][0] == 0
