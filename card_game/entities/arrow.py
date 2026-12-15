import pygame
import math
from card_game.entities.entity import Entity
from card_game.components.image_component import ImageComponent
from card_game.components.transform_component import TransformComponent
from card_game.core.paths import asset_path

ARROW_SCALE = 0.75

class Arrow(Entity):
    def on_init(self, origin_object, target_object):
        self.used = 0
        self.origin_object = origin_object
        self.target_object = target_object

        self.arrow_sound = pygame.mixer.Sound(asset_path('sounds/arrow-impact.mp3'))
        self.add_components(
            TransformComponent(self.game, self.origin_object.transform_component.rect.center, speed=50),
            ImageComponent(self.game, filePath=asset_path('images/arrow.jpg'), entity=self)
        )

        # Draw the arrow a bit smaller than its image file
        image = self.image_component.image
        self.image_component.image = pygame.transform.smoothscale(
            image, (round(image.get_width() * ARROW_SCALE), round(image.get_height() * ARROW_SCALE)))

        self.transform_component.direction = (pygame.Vector2(self.target_object.transform_component.rect.center) - self.transform_component.rect.center).normalize()
        self.image_component.set_rotation(math.degrees(math.atan2(*self.transform_component.direction)) + 180)

    def update(self):
        if(self.transform_component.rect.colliderect(self.target_object.transform_component.rect)):
            if self.used == 0:
                self.used = 1
                self.transform_component.speed = 0
                # deal_damage can end the match and switch game.currentState to
                # the victory screen. Update the counter on the play state this
                # arrow belongs to, not on whichever state is active now.
                state = self.state
                if state is not None and hasattr(state, 'arrowFlies'):
                    state.arrowFlies = max(0, state.arrowFlies - 1)
                self.target_object.impaledArrows.append(self)
                self.origin_object.deal_damage(self.target_object)
                self.arrow_sound.set_volume(self.game.volume)
                self.arrow_sound.play()
