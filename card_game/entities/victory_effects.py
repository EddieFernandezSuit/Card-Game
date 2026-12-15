"""Backdrop and confetti for the victory screen."""

import random

import pygame

from card_game.entities.entity import Entity

FADE_FRAMES = 30
CONFETTI_FRAMES = 150


class Backdrop(Entity):
    """The final board, darkening over the first frames of the result."""

    def on_init(self, snapshot, fallback=None, darkness=175):
        self.snapshot = snapshot
        self.fallback = fallback
        self.darkness = darkness
        self.frame = 0
        self.shade = pygame.Surface(
            (self.game.SCREEN_WIDTH, self.game.SCREEN_HEIGHT), pygame.SRCALPHA
        )

    def update(self):
        if self.snapshot is not None:
            self.game.screen.blit(self.snapshot, (0, 0))
        elif self.fallback is not None:
            self.fallback.image_component.draw()

        self.frame += 1
        progress = min(1, self.frame / FADE_FRAMES)
        self.shade.fill((8, 10, 18, int(self.darkness * progress)))
        self.game.screen.blit(self.shade, (0, 0))


class Confetti(Entity):
    """Falling, swaying pieces of colour, spawned for a short burst."""

    def on_init(self, colors, pieces_per_frame=3):
        self.colors = colors
        self.pieces_per_frame = pieces_per_frame
        self.frame = 0
        self.pieces = []

    def spawn(self):
        width = random.randint(6, 12)
        piece = pygame.Surface((width, width // 2 + 3), pygame.SRCALPHA)
        piece.fill(random.choice(self.colors))
        self.pieces.append({
            'image': piece,
            'position': pygame.Vector2(random.uniform(0, self.game.SCREEN_WIDTH), -10),
            'velocity': pygame.Vector2(random.uniform(-1, 1), random.uniform(2, 4.5)),
            'angle': random.uniform(0, 360),
            'spin': random.uniform(-8, 8),
        })

    def update(self):
        self.frame += 1
        if self.frame < CONFETTI_FRAMES:
            for _ in range(self.pieces_per_frame):
                self.spawn()

        for piece in self.pieces:
            piece['velocity'].x += random.uniform(-0.15, 0.15)
            piece['position'] += piece['velocity']
            piece['angle'] += piece['spin']
            image = pygame.transform.rotate(piece['image'], piece['angle'])
            self.game.screen.blit(image, piece['position'])

        self.pieces = [p for p in self.pieces if p['position'].y < self.game.SCREEN_HEIGHT + 20]
