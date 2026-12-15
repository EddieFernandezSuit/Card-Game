from card_game.entities.entity import Entity
from card_game.components.transform_component import TransformComponent
from card_game.components.image_component import ImageComponent
from card_game.entities.stat_icon import layout_stat_lines, make_stat_lines
from card_game.components.click_component import ClickComponent
from card_game.core.constants import *
from card_game.core.paths import asset_path, data_path
import json
import pygame

class DeckBuilderCard(Entity):
    def on_init(self, cardName, position: tuple) -> None:
        cardData = json.load(open(data_path('card_data.json')))
        self.stats = cardData[cardName]
        self.cardName = cardName
        self.add_components(
            TransformComponent(self.game, position),
            ImageComponent(self.game, filePath=asset_path('images', self.cardName.lower() + '.jpg'), entity=self),
            ClickComponent(entity=self)
        )
        self.statsText, self.statIcons, self.statBacking = make_stat_lines(self.game, self.stats)
        self.statsText[self.stats['Growth Type']].color = LIGHTCYAN

    def on_click(self):
        self.game.currentState.deckBox.addCard(self.cardName)

    def update(self):
        textHeight = self.game.fonts['small'].size('A')[1]
        layout_stat_lines(self.transform_component.position, self.statsText, self.statIcons, textHeight,
                          self.statBacking)

    on_init.__annotations__ = {'cardName': str, 'position': 'Tuple[int, int]', 'return': None}
    