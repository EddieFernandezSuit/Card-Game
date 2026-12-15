import pygame
from card_game.entities.entity import Entity
from card_game.core.constants import RED


class TargetHighlight(Entity):
    """Draws a red overlay over a card while it can be attacked.

    There is one highlight per card (like PlayCardRectangle and
    SelectedCardMarker) so it is always drawn right after its own card. A
    single shared highlight would be added to the game objects before the
    cards exist and every card image would paint over it.
    """

    def on_init(self, card) -> None:
        self.card = card
        self.outline_thickness = 5
        self.create_surface()

    def create_surface(self):
        width, height = self.card.transform_component.rect.size
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.surface.fill((*RED, 60))
        pygame.draw.rect(self.surface, RED, self.surface.get_rect(), self.outline_thickness)

        # Red flash while the card shakes from a hit
        self.hit_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.hit_surface.fill((255, 40, 40))

    def draw(self):
        self.game.screen.blit(self.surface, self.card.transform_component.rect.topleft)

    def draw_hit_flash(self):
        self.hit_surface.set_alpha(int(130 * self.card.hit_strength()))
        position = pygame.Vector2(self.card.transform_component.rect.topleft) + self.card.shake_offset
        self.game.screen.blit(self.hit_surface, position)

    def update(self):
        if self.card.is_attack_target():
            self.draw()
        if self.card.hit_frames > 0:
            self.draw_hit_flash()
