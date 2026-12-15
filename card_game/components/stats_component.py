from card_game.entities.entity import Entity
from card_game.entities.stat_popup import StatPopup
from card_game.entities.text import Text

# Frames before a change is shown, and between changes to the same card or
# player, so several changes (a hit, then Devour gains) play one at a time.
FIRST_SHOW_FRAMES = 4
SHOW_SPACING_FRAMES = 25


class StatsComponent(Entity):
    """Changes an entity's stats and shows each change on screen.

    The value changes at once, because game rules read it. What the player
    sees (the number on the card, a popup rising from that stat, a pulse,
    a shake when hit) happens together a moment later, one change at a time.

    The entity can provide, all optional:
      stat_label(value)     text beside a stat's icon (default "3 Health")
      add_stat_line(stat)   create the line for a stat that was hidden at 0
      stat_anchor(stat)     where that stat's popup starts
      popup_direction       1 to slide popups right (default), -1 left
      flash_stat(stat, change)  pulse the number
      on_hit()              react to losing health
    """

    def __init__(self, entity, stats):
        super().__init__(entity.game)
        self.stats = stats
        self.entity = entity
        # [frames_left, stat, new_value, change], in the order to show them
        self.pending = []

    def set_stat(self, stat_name, new_stat, delay=0):
        """Set a stat now and queue showing the change. ``delay`` adds frames."""
        change = new_stat - self.stats[stat_name]
        self.stats[stat_name] = new_stat
        wait = FIRST_SHOW_FRAMES + SHOW_SPACING_FRAMES * len(self.pending) + delay
        self.pending.append([wait, stat_name, new_stat, change])

    def update(self):
        for item in self.pending:
            item[0] -= 1
        while self.pending and self.pending[0][0] <= 0:
            _, stat, value, change = self.pending.pop(0)
            self.show_change(stat, value, change)

    def flush(self, popups_only=False):
        """Show every queued change now.

        A card that is destroyed calls this with popups_only, so the hit that
        killed it still shows where it was, without touching its own lines.
        """
        pending, self.pending = self.pending, []
        for _, stat, value, change in pending:
            self.show_change(stat, value, change, popups_only)

    def show_change(self, stat, value, change, popups_only=False):
        entity = self.entity
        if not popups_only:
            if stat not in entity.statsText:
                add_stat_line = getattr(entity, 'add_stat_line', None)
                if add_stat_line is not None:
                    add_stat_line(stat)
                else:
                    entity.statsText[stat] = Text(self.game)
            stat_label = getattr(entity, 'stat_label', None)
            entity.statsText[stat].str = stat_label(value) if stat_label else f'{value} {stat}'

        anchor = getattr(entity, 'stat_anchor', None)
        position = anchor(stat) if anchor else None
        if position is None:
            position = entity.transform_component.position
        StatPopup(self.game, stat, change, position, getattr(entity, 'popup_font', 'small'),
                  getattr(entity, 'popup_direction', 1))

        if popups_only:
            return
        flash_stat = getattr(entity, 'flash_stat', None)
        if flash_stat is not None:
            flash_stat(stat, change)
        on_hit = getattr(entity, 'on_hit', None)
        if stat == 'Health' and change < 0 and on_hit is not None:
            on_hit()
