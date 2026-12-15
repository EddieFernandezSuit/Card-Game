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
    sees (the number on the card, a popup sliding out beside that stat, a pulse,
    a shake when hit) happens together a moment later, one change at a time.

    The entity can provide, all optional:
      stat_label(value)     text beside a stat's icon (default "3 Health")
      add_stat_line(stat)   create the line for a stat that was hidden at 0
      stat_anchor(stat)     where that stat's popup starts
      flash_stat(stat, change)  pulse the number
      on_hit()              react to losing health
    """

    def __init__(self, entity, stats):
        super().__init__(entity.game)
        self.stats = stats
        self.entity = entity
        # [frames_left, stat, new_value, change, on_show], in the order to show them
        self.pending = []
        self.popups = {}  # stat -> its latest StatPopup

    def set_stat(self, stat_name, new_stat, delay=0, on_show=None):
        """Set a stat now and queue showing the change. ``delay`` adds frames.
        ``on_show`` is called when the change appears, e.g. to play a sound."""
        change = new_stat - self.stats[stat_name]
        self.stats[stat_name] = new_stat
        wait = FIRST_SHOW_FRAMES + SHOW_SPACING_FRAMES * len(self.pending) + delay
        self.pending.append([wait, stat_name, new_stat, change, on_show])

    def update(self):
        for item in self.pending:
            item[0] -= 1
        while self.pending and self.pending[0][0] <= 0:
            _, stat, value, change, on_show = self.pending.pop(0)
            self.show_change(stat, value, change, on_show=on_show)

    def flush(self, popups_only=False):
        """Show every queued change now.

        A card that is destroyed calls this with popups_only, so the hit that
        killed it still shows where it was, without touching its own lines.
        """
        pending, self.pending = self.pending, []
        for _, stat, value, change, on_show in pending:
            self.show_change(stat, value, change, popups_only, on_show)

    def show_change(self, stat, value, change, popups_only=False, on_show=None):
        entity = self.entity
        if on_show is not None:
            on_show()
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
        # A newer change to the same stat replaces its popup, so they never
        # pile up on one line (e.g. a recoil hit, then a Drain heal).
        old = self.popups.get(stat)
        if old is not None and old in self.game.currentState.gameObjects:
            old.delete()
        self.popups[stat] = StatPopup(self.game, stat, change, position,
                                      getattr(entity, 'popup_font', 'small'))

        if popups_only:
            return
        flash_stat = getattr(entity, 'flash_stat', None)
        if flash_stat is not None:
            flash_stat(stat, change)
        on_hit = getattr(entity, 'on_hit', None)
        if stat == 'Health' and change < 0 and on_hit is not None:
            on_hit()
