"""Rounded rectangle panels used for dialogs and styled buttons."""

import pygame

from card_game.components.transform_component import TransformComponent
from card_game.entities.entity import Entity


class Panel(Entity):
    """A rounded rectangle drawn from an off-screen surface.

    Rendering through a surface (instead of ``pygame.draw`` on the display)
    keeps panels working in the headless test setup, which only provides a
    screen object that understands ``blit``.
    """

    def on_init(
        self,
        position,
        size,
        color,
        border_color=None,
        border_width=0,
        radius=0,
    ):
        self.size = (int(size[0]), int(size[1]))
        self.color = color
        self.border_color = border_color
        self.border_width = border_width
        self.radius = radius
        self.add_components(
            TransformComponent(
                self.game, position, width=self.size[0], height=self.size[1]
            )
        )
        self.redraw()

    def redraw(self):
        self.image = pygame.Surface(self.size, pygame.SRCALPHA)
        rect = pygame.Rect((0, 0), self.size)
        pygame.draw.rect(self.image, self.color, rect, border_radius=self.radius)
        if self.border_color is not None and self.border_width:
            pygame.draw.rect(
                self.image,
                self.border_color,
                rect,
                width=self.border_width,
                border_radius=self.radius,
            )

    def update(self):
        self.game.screen.blit(self.image, self.transform_component.position)


class ButtonPanel(Panel):
    """A panel that brightens while its label is hovered."""

    def on_init(
        self,
        target,
        position,
        size,
        color,
        hover_color,
        border_color=None,
        border_width=0,
        radius=0,
    ):
        self.target = target
        self.base_color = color
        self.hover_color = hover_color
        self._hovered = None
        super().on_init(
            position,
            size,
            color,
            border_color=border_color,
            border_width=border_width,
            radius=radius,
        )

    def update(self):
        if self.target is None:
            super().update()
            return

        hovered = self.target.transform_component.rect.collidepoint(
            pygame.mouse.get_pos()
        )
        if hovered != self._hovered:
            self._hovered = hovered
            self.color = self.hover_color if hovered else self.base_color
            self.redraw()
        super().update()
