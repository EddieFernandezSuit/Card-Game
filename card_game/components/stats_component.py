from card_game.entities.entity import Entity
from card_game.entities.flying_num import FlyingNum
from card_game.core.constants import *
from card_game.entities.text import Text
from card_game.core.timer import Timer


class StatsComponent(Entity):
    def __init__(self, entity, stats):
        super().__init__(entity.game)
        self.stats = stats
        self.entity = entity
        self.timers = []
        self.stats_to_create = []

        # FlyingNum(self.game, str, position, color)

    def set_stat(self, stat_name, new_stat, delay=0):
        stat_change = new_stat - self.stats[stat_name]
        if stat_change > 0: color = LIGHT_GREEN
        if stat_change < 0: color = LIGHT_RED
        if stat_change == 0: color = GREY

        stat_change_text = f'+{stat_change}' if stat_change > 0 else str(stat_change)
        
        def create_flying_num():
            FlyingNum(self.game, f'{stat_change_text} {stat_name}', self.entity.transform_component.position, color)
            self.timers.pop(0)
        
        delay = (25 * (len(self.timers))) + 4
        self.timers.append(Timer(delay, create_flying_num))

        self.stats[stat_name] = new_stat

        if stat_name not in self.entity.statsText:
            add_stat_line = getattr(self.entity, 'add_stat_line', None)
            if add_stat_line is not None:
                add_stat_line(stat_name)
            else:
                self.entity.statsText[stat_name] = Text(self.game)

        # Cards show just the number beside the stat's icon.
        stat_label = getattr(self.entity, 'stat_label', None)
        self.entity.statsText[stat_name].str = (
            stat_label(new_stat) if stat_label else f'{new_stat} {stat_name}')
    
    def update(self):
        for timer in self.timers:
            timer.update()