"""Victory-screen state setup and match-end handling."""

import pygame

from card_game.core.constants import CYAN, GOLD, LIGHT_RED, LIGHTCYAN, WHITE
from card_game.entities.background import Background
from card_game.entities.clickable_text import ClickableText
from card_game.entities.panel import ButtonPanel, Panel
from card_game.entities.text import Text
from card_game.entities.victory_effects import Backdrop, Confetti
from card_game.network.session import disconnect_client

MUTED = (150, 160, 185)
CONFETTI_COLORS = [GOLD, CYAN, LIGHTCYAN, (255, 120, 160), (140, 255, 140)]


def back_to_menu(game):
    """Leave the victory screen and return to the main menu."""
    game.set_state('menu')


def play_again(game):
    """Start another match of the same kind, if the match offered one."""
    rematch = getattr(game.currentState, 'rematch', None)
    if rematch is not None:
        rematch()


def match_summary(play_state):
    """Collect the numbers shown on the result screen, or None if untracked."""
    stats = getattr(play_state, 'match_stats', None)
    players = getattr(play_state, 'players', None) or []
    if stats is None or len(players) < 2 or None in players:
        return None
    return {
        'turns': stats['turns'],
        'health': [max(0, player.stats['Health']) for player in players],
        'played': list(stats['played']),
        'destroyed': list(stats['destroyed']),
    }


def screen_snapshot(game, play_state):
    """Copy of the last drawn frame (the final board), if the screen allows.

    The fatal hit lands mid-frame, after the health labels were drawn, so
    redraw them first: the backdrop should not show health from before it.
    """
    copy = getattr(game.screen, 'copy', None)
    if copy is None:
        return None
    background = getattr(getattr(play_state, 'background', None), 'image_component', None)
    for player in getattr(play_state, 'players', None) or []:
        if player is None or background is None:
            continue
        old_rects = [label.transform_component.rect.copy() for label in player.statsText.values()]
        player.update()
        for label, old_rect in zip(player.statsText.values(), old_rects):
            label.update()
            # Paint the table back over the stale label, then draw the new one.
            area = old_rect.union(label.transform_component.rect).inflate(4, 4)
            game.screen.blit(background.image, area.topleft, area)
            for image in label.image_components:
                image.draw()
    return copy()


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
    victory_state.summary = match_summary(play_state)
    victory_state.rematch = getattr(play_state, 'rematch', None)
    victory_state.snapshot = screen_snapshot(game, play_state)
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


def summary_tiles(summary, seat):
    """(label, value) pairs for the stats row, from ``seat``'s point of view."""
    other = 1 - seat
    return [
        ('Your Health', summary['health'][seat]),
        ('Their Health', summary['health'][other]),
        ('Cards Played', summary['played'][seat]),
        ('Destroyed', summary['destroyed'][seat]),
    ]


def create_victory_state(game):
    """Build the result screen: final board, dialog, stats and buttons."""
    state = game.currentState
    winner_num = getattr(state, 'winner_num', None)
    local_client_id = getattr(state, 'local_client_id', None)
    summary = getattr(state, 'summary', None)
    rematch = getattr(state, 'rematch', None)
    snapshot = getattr(state, 'snapshot', None)

    title, subtitle, eyebrow, accent = victory_details(winner_num, local_client_id)
    won = local_client_id is not None and winner_num == local_client_id
    if summary and local_client_id is not None and winner_num is not None:
        turns = summary['turns']
        subtitle = f"{'Won' if won else 'Lost'} in {turns} turn{'' if turns == 1 else 's'}"

    # Show the final board behind the dialog; fall back to the table art.
    Backdrop(game, snapshot, None if snapshot is not None else Background(game=game))
    if won:
        Confetti(game, CONFETTI_COLORS)

    center_x = game.SCREEN_WIDTH / 2
    tiles = summary_tiles(summary, local_client_id or 0) if summary else []

    # Heights of each block, top to bottom, so the dialog fits its content.
    small_h = game.fonts['small'].get_linesize()
    medium_h = game.fonts['medium'].get_linesize()
    large_h = game.fonts['large'].get_linesize()
    tile_h = small_h + large_h + 18
    button_h = medium_h + 22
    padding = 40
    content_h = (
        small_h + 10 + large_h
        + (6 + medium_h if subtitle else 0)
        + (32 + tile_h if tiles else 0)
        + 36 + button_h
    )
    panel_width = 760 if tiles else 640
    panel_height = content_h + padding * 2
    panel_left = center_x - panel_width / 2
    panel_top = (game.SCREEN_HEIGHT - panel_height) / 2

    # Shadow first so the dialog sits above it.
    Panel(game, (panel_left + 10, panel_top + 12), (panel_width, panel_height),
          color=(0, 0, 0, 120), radius=22)
    Panel(game, (panel_left, panel_top), (panel_width, panel_height),
          color=(18, 20, 32, 240), border_color=accent, border_width=3, radius=22)
    # Accent strip along the top edge, inside the border.
    Panel(game, (center_x - 70, panel_top + 14), (140, 5), color=accent, radius=3)

    def centered_text(value, font_size, color, top):
        entity = Text(game, str=value, font_size=font_size, color=color)
        entity.transform_component.position = pygame.Vector2(center_x - entity.width / 2, top)
        return entity

    y = panel_top + padding
    centered_text(eyebrow.upper(), 'small', accent, y)
    y += small_h + 10
    centered_text(title, 'large', accent, y)
    y += large_h
    if subtitle:
        y += 6
        centered_text(subtitle, 'medium', LIGHTCYAN, y)
        y += medium_h

    if tiles:
        y += 32
        gap = 12
        inner = panel_width - padding * 2
        tile_w = (inner - gap * (len(tiles) - 1)) / len(tiles)
        for index, (label, value) in enumerate(tiles):
            left = panel_left + padding + index * (tile_w + gap)
            Panel(game, (left, y), (tile_w, tile_h), color=(255, 255, 255, 14),
                  border_color=(255, 255, 255, 40), border_width=1, radius=12)
            tile_center = left + tile_w / 2
            value_text = Text(game, str=str(value), font_size='large', color=WHITE)
            value_text.transform_component.position = pygame.Vector2(
                tile_center - value_text.width / 2, y + 8)
            label_text = Text(game, str=label, font_size='small', color=MUTED)
            label_text.transform_component.position = pygame.Vector2(
                tile_center - label_text.width / 2, y + 8 + large_h)
        y += tile_h

    y += 36
    buttons = [('Back to Menu', back_to_menu, False)]
    if rematch is not None:
        buttons.insert(0, ('Play Again', play_again, True))

    widths = [game.fonts['medium'].size(label)[0] + 64 for label, _, _ in buttons]
    gap = 20
    left = center_x - (sum(widths) + gap * (len(buttons) - 1)) / 2
    for (label, on_click, primary), width in zip(buttons, widths):
        make_button(game, label, on_click, (left, y), (width, button_h), accent, primary)
        left += width + gap


def make_button(game, label, on_click, position, size, accent, primary):
    """A rounded button; the primary one is filled with the accent colour."""
    if primary:
        color = tuple(int(c * 0.55) for c in accent) + (255,)
        hover = tuple(int(c * 0.75) for c in accent) + (255,)
    else:
        color, hover = (40, 45, 65, 245), (70, 85, 120, 255)

    # The panel is created before the label so the label draws on top of it.
    panel = ButtonPanel(game, None, position, size, color=color, hover_color=hover,
                        border_color=accent, border_width=2, radius=12)
    button_label = ClickableText(game, str=label, font_size='medium',
                                 on_click=on_click, args=[game])
    panel.target = button_label
    label_w, label_h = game.fonts['medium'].size(label)
    button_label.transform_component.position = pygame.Vector2(
        position[0] + (size[0] - label_w) / 2, position[1] + (size[1] - label_h) / 2)
    button_label.transform_component.rect.topleft = button_label.transform_component.position
    return panel
