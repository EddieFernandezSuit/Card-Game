"""Victory-screen state setup and match-end handling."""

import pygame

from card_game.core.constants import CYAN, GOLD, LIGHT_RED, LIGHTCYAN
from card_game.entities.background import Background
from card_game.entities.clickable_text import ClickableText
from card_game.entities.panel import ButtonPanel, Panel
from card_game.entities.text import Text
from card_game.network.session import disconnect_client


def back_to_menu(game):
    """Leave the victory screen and return to the main menu."""
    game.set_state('menu')


def end_match(game, winner_num):
    """Stop the current match and show the victory screen.

    ``winner_num`` is the seat number of the winning player. Both clients
    simulate attacks locally, so each one calls this with the same winner.
    """
    current_state = getattr(game, 'currentState', None)
    if getattr(current_state, 'state_name', None) == 'victory':
        return

    states = getattr(game, 'states', {})
    play_state = states.get('play', current_state)

    background_music = getattr(play_state, 'background_music', None)
    if background_music is not None:
        background_music.stop()

    client = getattr(play_state, 'client', None)
    local_client_id = getattr(client, 'client_id', None)
    # The match is over: ignore any late messages (including the opponent's
    # disconnect) and release the connection before showing the result.
    disconnect_client(client)

    victory_state = states.get('victory')
    if victory_state is None:
        return

    # Rebuild on every visit so a previous result is never left on screen.
    victory_state.is_state_created = False
    victory_state.gameObjects.clear()
    victory_state.winner_num = winner_num
    victory_state.local_client_id = local_client_id
    game.set_state('victory')


def victory_details(winner_num, local_client_id):
    """Return the title, subtitle, eyebrow and accent colour for a result."""
    if winner_num is None:
        return 'Game Over', '', 'Match Over', CYAN
    if local_client_id is None:
        return f'Player {winner_num + 1} Wins!', '', 'Match Over', GOLD
    if winner_num == local_client_id:
        return 'You Win!', f'Player {winner_num + 1} wins', 'Victory', GOLD
    return 'You Lose!', f'Player {winner_num + 1} wins', 'Defeat', LIGHT_RED


def create_victory_state(game):
    """Build a styled result screen with a dialog and outcome colours."""
    Background(game=game)

    state = game.currentState
    title, subtitle, eyebrow, accent = victory_details(
        getattr(state, 'winner_num', None),
        getattr(state, 'local_client_id', None),
    )

    center_x = game.SCREEN_WIDTH / 2
    center_y = game.SCREEN_HEIGHT / 2

    panel_width, panel_height = 720, 440
    panel_top = center_y - panel_height / 2
    # Soft drop shadow, drawn first so the dialog sits above it.
    Panel(
        game,
        (center_x - panel_width / 2 + 8, panel_top + 8),
        (panel_width, panel_height),
        color=(0, 0, 0, 110),
        radius=18,
    )
    Panel(
        game,
        (center_x - panel_width / 2, panel_top),
        (panel_width, panel_height),
        color=(18, 20, 32, 230),
        border_color=accent,
        border_width=3,
        radius=18,
    )
    Panel(
        game,
        (center_x - 160, panel_top + 30),
        (320, 6),
        color=accent,
        radius=3,
    )

    def centered_text(value, font_size, color, top):
        entity = Text(game, str=value, font_size=font_size, color=color)
        entity.transform_component.position = pygame.Vector2(
            center_x - entity.width / 2, top
        )
        return entity

    y = center_y - 120
    eyebrow_text = centered_text(eyebrow.upper(), 'small', accent, y)
    y += eyebrow_text.height + 16

    title_text = centered_text(title, 'large', accent, y)
    y += title_text.height + 10

    if subtitle:
        subtitle_text = centered_text(subtitle, 'medium', LIGHTCYAN, y)
        y += subtitle_text.height + 20
    else:
        y += 24

    Panel(
        game,
        (center_x - 180, y + 4),
        (360, 2),
        color=(255, 255, 255, 70),
    )

    label = 'Back to Menu'
    label_width, label_height = game.fonts['medium'].size(label)
    button_width, button_height = label_width + 64, label_height + 24
    button_top = y + 26

    # The panel is created before the label so the label draws on top of it.
    button_panel = ButtonPanel(
        game,
        None,
        (center_x - button_width / 2, button_top),
        (button_width, button_height),
        color=(40, 45, 65, 245),
        hover_color=(70, 85, 120, 255),
        border_color=accent,
        border_width=2,
        radius=12,
    )
    button_label = ClickableText(
        game,
        str=label,
        font_size='medium',
        on_click=back_to_menu,
        args=[game],
    )
    button_panel.target = button_label
    button_label.transform_component.position = pygame.Vector2(
        center_x - label_width / 2,
        button_top + (button_height - label_height) / 2,
    )
    button_label.transform_component.rect.topleft = (
        button_label.transform_component.position
    )
