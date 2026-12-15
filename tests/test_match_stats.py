from card_game.core.match_stats import new_match_stats, record
from card_game.entities.card import Card


def test_destroying_a_card_counts_for_the_attacker(game):
    game.currentState.match_stats = new_match_stats()
    attacker = Card(game, 1, 'Bats')
    defender = Card(game, 0, 'Jungle Delver')
    game.currentState.players = [type('P', (), {'field': [defender]})(),
                                 type('P', (), {'field': [attacker]})()]
    defender.emptyZone = type('Z', (), {'isFull': 1})()

    attacker.deal_damage(defender)

    assert game.currentState.match_stats['destroyed'] == [0, 1]


def test_surviving_target_is_not_counted(game):
    game.currentState.match_stats = new_match_stats()
    attacker = Card(game, 0, 'Jungle Delver')
    defender = Card(game, 1, 'Shark')

    attacker.deal_damage(defender)

    assert game.currentState.match_stats['destroyed'] == [0, 0]


def test_record_ignores_states_without_stats(game):
    record(game.currentState, 'turns')  # No match_stats: must not raise
