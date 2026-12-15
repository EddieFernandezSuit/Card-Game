from card_game.entities.entity import Entity
from card_game.components.click_component import ClickComponent
from card_game.components.transform_component import TransformComponent
from card_game.core.match_stats import record

class Zone(Entity):
    def __init__(self, position=(0,0), playerNum=0, game=None):
        super().__init__(game)
        zone_size = 200
        self.transform_component = TransformComponent(game, position, zone_size, zone_size)
        self.isFull = 0
        self.playerNum = playerNum
        self.clicker = ClickComponent((), self)

    def on_click(self):
        selected_card = self.game.currentState.selectedCard

        if not self.isFull and selected_card != None and self.playerNum == selected_card.playerNum and selected_card.place == 'hand':
            self.isFull = True
            selected_card.place = 'field'
            # Copy: the card's TransformComponent mutates its position in place,
            # so sharing the zone's Vector2 would drag the zone along whenever
            # the card moves (e.g. attack recoil), and the card would snap back
            # to a drifted "home" position after attacking.
            selected_card.transform_component.position = self.transform_component.position.copy()
            selected_card.transform_component.rect.topleft = selected_card.transform_component.position
            selected_card_player = self.game.currentState.players[selected_card.playerNum]
            selected_card_player.field.append(selected_card)
            selected_card_player.stats['Mana'] -= selected_card.stats['Mana']
            selected_card_player.hand.remove(selected_card)
            selected_card.emptyZone = self
            record(self.game.currentState, 'played', selected_card.playerNum)
            self.game.currentState.selectedCard = None