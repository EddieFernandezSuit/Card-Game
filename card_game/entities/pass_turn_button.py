from card_game.entities.entity import Entity
import pygame
from card_game.components.image_component import ImageComponent
from card_game.components.click_component import ClickComponent
from card_game.components.transform_component import TransformComponent
from card_game.core.match_stats import record
from card_game.core.paths import asset_path

class PassTurnButton(Entity):
    def __init__(self, game):
        super().__init__(game)
        self.handlers = []
        size = 100
        self.transform_component = TransformComponent(game, pygame.Vector2(game.SCREEN_WIDTH - 200, game.SCREEN_HEIGHT/2 - 50), width=size, height=size)
        file_path = asset_path(
            'images',
            'pass_turn_cyan.png' if self.game.currentState.client.client_id == 0 else 'PassTurn.png',
        )
        self.image_component = ImageComponent(game, filePath=file_path, entity=self)
        self.click_component = ClickComponent((), self)
        self.y_position_turn_rectangle = [0, 450]
        self.sound = pygame.mixer.Sound(asset_path('sounds/metal_card_shuffle.wav'))
        

    def on_click(self):
        if self.game.currentState.client.client_id == self.game.currentState.turn:
            self.pass_turn()
            pass_message = {'pass': True}
            self.game.send(pass_message)

    def on_delete(self):
        self.transform_component.delete()
        self.image_component.delete()
        self.click_component.delete()
    
    def pass_turn(self):
        self.game.currentState.selectedCard = None
        self.sound.set_volume(self.game.volume)
        self.sound.play()
        for player in self.game.currentState.players:
            if not player:
                continue
            for card in player.field:
                card.attackUsed = 0

        self.game.currentState.turn = self.game.currentState.turn == 0
        record(self.game.currentState, 'turns')
        file_path = asset_path(
            'images',
            'pass_turn_cyan.png' if self.game.currentState.turn == self.game.currentState.client.client_id else 'PassTurn.png',
        )
        self.image_component.set_image(file_path)

        turn = self.game.currentState.turn
        players = self.game.currentState.players
        if len(players) <= turn or not players[turn]:
            return
        turn_player = players[turn]
        turn_player.totalMana += 1
        turn_player.stats_component.set_stat('Mana', turn_player.totalMana)

        if not turn_player.deck:
            # Last, because it can end the match and switch to the victory screen.
            turn_player.take_fatigue()
        elif len(turn_player.hand) < 5:
            turn_player.draw_card()

