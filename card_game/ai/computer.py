"""A computer opponent that plays without a server.

ComputerClient stands in for the network Client. The local player is always
seat 0; the computer is seat 1. Instead of receiving the opponent's moves over
a socket, the computer chooses them itself and delivers them through
update_game_state, so they run through the same handle_game_message code as
an online opponent's moves.
"""

import json
import random

from card_game.core.paths import data_path

HUMAN_SEAT = 0
COMPUTER_SEAT = 1
# Frames to wait before each computer action, so the player can follow along.
THINK_FRAMES = 60


def load_deck(deck_index=COMPUTER_SEAT):
    """Return a shuffled list of card names from decks.json."""
    with open(data_path('decks.json')) as deck_file:
        decks = list(json.load(deck_file).values())
    if not decks:
        return []
    deck = decks[deck_index] if deck_index < len(decks) else decks[0]
    names = [card['name'] for card in deck for _ in range(int(card['quantity']))]
    random.shuffle(names)
    return names


def choose_target(attacker, enemy_cards):
    """Pick the enemy card a single-target attack should hit.

    Prefer the most expensive card the attack destroys; otherwise hit the
    card with the least health left, to set up a kill next turn.
    """
    def damage_to(card):
        return max(0, attacker.stats['Damage'] - card.stats['Armor'])

    killable = [card for card in enemy_cards if damage_to(card) >= card.stats['Health']]
    if killable:
        return max(killable, key=lambda card: card.stats['Mana'])
    return min(enemy_cards, key=lambda card: card.stats['Health'])


def attack_targets(attacker, human):
    """Targets for an attack, following the same rules the player has."""
    if not human.field:
        return [human]
    splash = attacker.stats.get('Splash', 0)
    if splash > 0:
        return human.field[:splash + 1]
    return [choose_target(attacker, human.field)]


def choose_action(computer, human):
    """Return the next move message for the computer's turn.

    Order: play the most expensive affordable card, then attack with every
    ready card, then pass. Attacks never cost the attacker anything, so every
    ready card attacks.
    """
    has_free_zone = any(not zone.isFull for zone in computer.zones)
    affordable = [card for card in computer.hand if card.stats['Mana'] <= computer.stats['Mana']]
    if has_free_zone and affordable:
        card = max(affordable, key=lambda card: card.stats['Mana'])
        return {'play': card.name}

    for field_id, attacker in enumerate(computer.field):
        if attacker.attackUsed == 0:
            targets = [
                {
                    'player_num': human.num,
                    'field_id': 'player' if target is human else human.field.index(target),
                }
                for target in attack_targets(attacker, human)
            ]
            return {
                'attacker': {'player_num': computer.num, 'field_id': field_id},
                'targets': targets,
            }

    return {'pass': True}


class _NoSocket:
    """Lets disconnect_client close a ComputerClient like a real Client."""

    def close(self):
        pass


class ComputerClient:
    """Offline replacement for network.Client that plays seat 1 itself."""

    is_computer = True

    def __init__(self, game, think_frames=THINK_FRAMES):
        self.game = game
        self.client_id = HUMAN_SEAT
        self.client = _NoSocket()
        self.update_game_state = lambda msg: None
        self.think_frames = think_frames
        self.wait = think_frames
        self.pending = []

    def send(self, msg):
        """Receive the human's moves. Only their deck needs an answer."""
        if 'deck' in msg:
            self.pending.append({'deck': load_deck()})

    def process_messages(self):
        """Called every frame: deliver queued messages, then take a turn."""
        while self.pending:
            self.update_game_state(self.pending.pop(0))

        state = self.game.currentState
        players = getattr(state, 'players', [])
        if getattr(state, 'turn', None) != COMPUTER_SEAT or len(players) < 2 or None in players:
            self.wait = self.think_frames
            return

        # Let arrows land first: cards that die change the field indices.
        if state.arrowFlies:
            return

        self.wait -= 1
        if self.wait > 0:
            return
        self.wait = self.think_frames
        self.update_game_state(choose_action(players[COMPUTER_SEAT], players[HUMAN_SEAT]))
