import pygame
from card_game.components.stats_component import StatsComponent
from card_game.entities.entity import Entity
from card_game.entities.card import Card
from card_game.entities.zone import Zone
from card_game.entities.text import Text
from card_game.core.constants import *
from card_game.core.paths import data_path
from card_game.states.victory import end_match
import random
import json


class Player(Entity):
    def __init__(self, game, num, cards_in_deck=None) -> None:
        """Create a player.

        cards_in_deck lists card names for a deck received from the opponent.
        Without it, the deck is built from decks.json and, being the local
        player's own deck, sent to the opponent.
        """
        super().__init__(game)

        self.impaledArrows = []
        self.fatigue = 0
        self.totalMana = int(num == 0)
        self.stats = {
            'Armor': 0,
            'Health': 20,
            'Mana': self.totalMana
        }
        self.stats_component = StatsComponent(self,self.stats)

        self.deck = []
        self.hand = []
        self.field = []
        self.zones = []
        self.num = num

        mana_ui_x_offset = 250
        mana_ui_x = game.SCREEN_WIDTH - mana_ui_x_offset
        ManaUI = [(mana_ui_x, 50), (mana_ui_x, game.SCREEN_HEIGHT - 100)]

        self.statsText = {
            'Health': Text(game, position=ManaUI[self.num], font_size='large', color=HEALTH_COLOR),
            'Mana': Text(game, position=(ManaUI[self.num][0], ManaUI[self.num][1] + game.fonts['large'].size('1')[1]),
                         font_size='large', color=MANA_COLOR),
        }

        self.transform_component = self.statsText['Health'].transform_component

        self.zones = [Zone((card_position(self.game, y, num, 'field')), num, game) for y in range(5)]

        if cards_in_deck is not None:
            self.create_deck_using_names(cards_in_deck)
        else:
            self.create_deck_using_json(data_path('decks.json'))
            self.send_deck()

        for _ in range(4):
            self.draw_card()


    def send_deck(self):
        card_names_deck = self.convert_deck_to_card_names()
        self.game.currentState.client.send({'deck': card_names_deck})
    
    def create_deck_using_names(self, list_of_card_names):
        for card_name in list_of_card_names:
            self.deck.append(Card(self.game, self.num, card_name))

    def create_deck_using_json(self, file_name):
        with open(file_name) as deckboxFile:
            deckBoxData = json.load(deckboxFile)
            if self.num < len(deckBoxData):
                deck = deckBoxData[list(deckBoxData.keys())[self.num]]
                for card in deck:
                    quantity = card['quantity']
                    card_name = card['name']
                    for x in range(int(quantity)):
                        self.deck.append(Card(self.game, self.num, card_name))
        random.shuffle(self.deck)

    def draw_card(self):
        if self.deck:
            self.hand.append(self.deck[-1])
            self.deck.pop(-1)
            self.hand[-1].transform_component.position = card_position(self.game, (len(self.hand)-1), self.num)
        
    def take_fatigue(self):
        """Lose health for starting a turn with an empty deck.

        Each time costs 1 more than the last (1, 2, 3, ...), so a match where
        both players run out of cards still ends.
        """
        self.fatigue += 1
        self.stats_component.set_stat('Health', self.stats['Health'] - self.fatigue)
        if self.stats['Health'] <= 0:
            self.delete()

    def update(self):
        self.statsText['Health'].str = f'Health: {max(0, self.stats["Health"])}'
        self.statsText['Mana'].str = f'Mana: {self.stats["Mana"]}/{self.totalMana}'
        for index, card in enumerate(self.hand):
            card.transform_component.position = card_position(self.game, index, self.num)

    def delete(self):
        # The player who died lost, so the other seat is the winner.
        end_match(self.game, 1 - self.num)
    
    def convert_deck_to_card_names(self):
        list_of_card_names = [card.name for card in self.deck]
        return list_of_card_names
    
    def get_card_in_hand(self, name):
        for card in self.hand:
            if card.name == name:
                return card

def card_position(game, x_index, player_num, place = 'hand'):
    """
    Calculate the x position of a card based on its index in the hand.

    Args:
    i (int): The index of the card in the hand.
    card_width (int): The width of the card. Defaults to 210.
    padding (int): The padding between cards. Defaults to 5.

    Returns:
    int: The x position of the card.

    Raises:
    ValueError: If the index is not a non-negative integer.
    """

    card_size = CARD_SIZE
    PADDING = 10
    y_grid = 2 if place == 'field' else 1
    
    y_position = [(card_size + PADDING) * (y_grid - 1) + PADDING, game.SCREEN_HEIGHT - (card_size + PADDING) * y_grid - PADDING]
    return pygame.Vector2((PADDING + card_size) * (x_index + 1), y_position[player_num])
