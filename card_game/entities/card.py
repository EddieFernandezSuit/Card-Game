from card_game.components.stats_component import StatsComponent
from card_game.components.image_component import ImageComponent
from card_game.entities.text import Text
from card_game.components.transform_component import TransformComponent
from card_game.components.click_component import ClickComponent
from card_game.entities.entity import Entity
from card_game.entities.arrow import Arrow
from card_game.entities.play_card_rectangle import PlayCardRectangle
from card_game.entities.selected_text import SelectedCardMarker
from card_game.entities.stat_icon import StatIcon, layout_stat_lines, make_stat_lines
from card_game.entities.stat_popup import beside_number
from card_game.entities.target_highlight import TargetHighlight
from card_game.core.constants import *
from card_game.core.paths import asset_path, data_path
from card_game.core import timer
from card_game.core.match_stats import record
from card_game.core.sounds import CARD_DEATH, LEVEL_UP, play_sound
import pygame
import json
import math

# Stat-change feedback, in frames and pixels
FLASH_FRAMES = 40   # how long a changed number stays highlighted
GROW_FRAMES = 14    # how long it is drawn bigger at the start
SHAKE_FRAMES = 18
LEVEL_UP_DELAY_FRAMES = 45  # About 0.4 seconds after the kill
SHAKE_PIXELS = 5
DAMAGED_COLOR = LIGHT_RED
BUFFED_COLOR = LIGHT_GREEN

class Card(Entity):
    def on_init(self, playerNum, name) -> None:
        card_data = json.load(open(data_path('card_data.json')))
        self.name = name
        self.stats = card_data[name]
        # Starting values: a stat below its start shows red, above it green.
        self.base_stats = dict(self.stats)
        self.stats['base_health'] = self.stats['Health']
        self.stat_flash = {}  # stat -> [frames_left, color] while it pulses
        self.hit_frames = 0  # counts down while the card shakes from a hit
        self.shake_offset = pygame.Vector2(0, 0)
        self.playerNum = playerNum
        self.place = 'hand'
        self.attackUsed = 0
        self.recoil_timer = None
        self.size = CARD_SIZE
        self.arrow_woosh_sound = pygame.mixer.Sound(asset_path('sounds/arrow_woosh.mp3'))
        self.emptyZone = 0
        self.impaledArrows = []
        filename = asset_path('images', name.lower() + '.jpg')

        self.add_components(
            TransformComponent(self.game, (self.game.SCREEN_WIDTH + 100,0), width=self.size, height=self.size),
            ImageComponent(self.game, filePath=filename, entity=self, scaled_size=self.size),
            ClickComponent(entity=self),
            StatsComponent(self, self.stats)
        )

        # Each stat shows as an icon and a number; the name line has no icon.
        self.statsText, self.statIcons, self.statBacking = make_stat_lines(
            self.game, self.stats, self.stat_label)
        self.refresh_stat_colors()

        self.play_rectangle = PlayCardRectangle(self.game, self)
        # Created last so it is drawn after this card's image, otherwise the
        # card covers the selected marker
        self.selected_marker = SelectedCardMarker(self.game, self)
        # Highlights this card while the selected card can attack it
        self.target_highlight = TargetHighlight(self.game, self)

    def on_click(self):        
        if self.game.currentState.arrowFlies:
            return

        if self.game.currentState.selectedCard == self:
            self.game.currentState.selectedCard = None
        elif self.game.currentState.selectedCard == None:
            turn = self.game.currentState.turn 
            if turn == self.playerNum and turn == self.game.currentState.client.client_id:
                player = self.game.currentState.players[self.playerNum]
                if self.place == 'field' and self.attackUsed == 0:
                    targets = self.get_attack_targets()
                    if targets:
                        self.send_attack_message(targets)
                        self.attack(targets)
                    else:
                        # No splash targets: let the player pick one manually.
                        self.game.currentState.selectedCard = self

                elif self.place == 'hand' and player.stats['Mana'] >= self.stats['Mana']:
                    self.play()
                    play_message = {'play': self.name}
                    self.game.send(play_message)

        elif (self.place == 'field'
              and self.game.currentState.selectedCard.place == 'field'
              and self.playerNum != self.game.currentState.selectedCard.playerNum):
            attacker = self.game.currentState.selectedCard
            attacker.send_attack_message([self])
            attacker.attack([self])

    def get_attack_targets(self):
        """Targets this card hits when clicked without a manual selection.

        An empty list means the player has to click a target themselves.
        """
        opponent = self.game.get_opponent(self.game)
        enemy_cards = opponent.field

        if not enemy_cards:
            return [opponent]

        splash = self.stats.get('Splash', 0)
        if splash > 0:
            return enemy_cards[:splash + 1]

        if len(enemy_cards) == 1:
            return [enemy_cards[0]]

        return []

    def is_attack_target(self):
        """Whether this card can be attacked by the currently selected card."""
        selected = getattr(self.game.currentState, 'selectedCard', None)
        if not isinstance(selected, Card) or selected is self:
            return False

        return (
            selected.place == 'field'
            and selected.attackUsed == 0
            and self.place == 'field'
            and self.playerNum != selected.playerNum
        )

    def send_attack_message(self, targets):
        """Send one message for the whole attack, including splash targets."""
        defending_player_num = 1 - self.playerNum
        target_payload = []
        for target in targets:
            if isinstance(target, Card):
                field_id = target.get_field_id(defending_player_num)
            else:
                field_id = 'player'
            target_payload.append({'player_num': defending_player_num, 'field_id': field_id})

        self.game.send({
            'attacker': {
                'player_num': self.playerNum,
                'field_id': self.get_field_id(self.playerNum),
            },
            'targets': target_payload,
        })

    def get_field_id(self, player_num):
        for index, card in enumerate(self.game.currentState.players[player_num].field):
            if self == card:
                return index
        return 0

    def play(self):
        player = self.game.currentState.players[self.playerNum]
        flip_card_sound = pygame.mixer.Sound(asset_path('sounds/flip_card.mp3'))
        flip_card_sound.set_volume(self.game.volume)
        flip_card_sound.play()

        self.handle_bird_sound()
        zone = next((zone for zone in player.zones if not zone.isFull), None)
        if zone:
            self.game.currentState.selectedCard = self
            zone.on_click()

    def handle_bird_sound(self):
        BIRD_SOUND_FILE = asset_path('sounds/bird.mp3')
        if self.stats['Name'] == 'Bird':
            bird_sound = pygame.mixer.Sound(BIRD_SOUND_FILE)
            bird_sound.set_volume(self.game.volume)
            bird_sound.play()
            # pygame.mixer.Sound(BIRD_SOUND_FILE).play()

    def stat_label(self, value):
        """Text shown beside a stat's icon on the card."""
        return str(value)

    def add_stat_line(self, stat):
        """Show a stat that was hidden because it started at 0."""
        self.statsText[stat] = Text(self.game, font_size='small')
        self.statIcons[stat] = StatIcon(self.game, stat)

    def stat_color(self, stat):
        """Red below the card's starting value, green above it. At its
        starting value, the stat the card grows in is cyan, others white."""
        # The number on screen, which can lag the real value until its popup
        # plays, so colour and number always agree.
        shown = self.statsText[stat].str if stat in self.statsText else ''
        value = int(shown) if shown.lstrip('-').isdigit() else self.stats[stat]
        base = self.base_stats.get(stat, 0)
        if value < base:
            return DAMAGED_COLOR
        if value > base:
            return BUFFED_COLOR
        return LIGHTCYAN if stat == self.stats['Growth Type'] else WHITE

    def refresh_stat_colors(self):
        """Colour and size each number: pulsing if it just changed, else by value."""
        for stat, text in self.statsText.items():
            if stat == 'Name':
                continue
            flash = self.stat_flash.get(stat)
            if flash is not None:
                flash[0] -= 1
                color, grown = flash[1], flash[0] > FLASH_FRAMES - GROW_FRAMES
                if flash[0] <= 0:
                    del self.stat_flash[stat]
            else:
                color, grown = self.stat_color(stat), False
            font = self.game.fonts['medium' if grown else 'small']
            if text.font is not font:
                text.font = font
                text._last_render_key = None  # Re-render at the new size
            text.color = color

    def stat_anchor(self, stat):
        """Changes unroll to the right of the stat's number, over the art."""
        if stat not in self.statIcons:
            return None
        # Measured at the pulse size, so the growing number doesn't hit the scroll
        return beside_number(self.statsText[stat], self.game.fonts['medium'])

    def flash_stat(self, stat, change):
        """Pulse a number that just changed: briefly bigger, green or red."""
        if change:
            self.stat_flash[stat] = [FLASH_FRAMES, LIGHT_GREEN if change > 0 else LIGHT_RED]

    def on_hit(self):
        """Shake, with a red flash drawn by the card's TargetHighlight."""
        self.hit_frames = SHAKE_FRAMES

    def hit_strength(self):
        """1 right after a hit, falling to 0 as the shake ends."""
        return self.hit_frames / SHAKE_FRAMES

    def on_delete(self):
        # The hit that destroyed this card still pops up where it was.
        self.stats_component.flush(popups_only=True)
        for statsText in self.statsText:
            self.statsText[statsText].delete()
        for icon in self.statIcons.values():
            icon.delete()
        self.statBacking.delete()

        for arrow in self.impaledArrows:
            arrow.delete()

        self.emptyZone.isFull = 0
        self.game.currentState.players[self.playerNum].field.remove(self)
        self.play_rectangle.delete()
        self.selected_marker.delete()
        self.target_highlight.delete()

    def update(self):
        if self.hit_frames > 0:
            self.hit_frames -= 1
            strength = SHAKE_PIXELS * self.hit_frames / SHAKE_FRAMES
            self.shake_offset = pygame.Vector2(math.sin(self.hit_frames * 2.2) * strength, 0)
        else:
            self.shake_offset = pygame.Vector2(0, 0)
        self.image_component.position_offset = self.shake_offset

        self.refresh_stat_colors()
        layout_stat_lines(self.transform_component.position + self.shake_offset, self.statsText,
                          self.statIcons, self.game.fonts['small'].get_linesize(), self.statBacking)
        if self.recoil_timer:
            self.recoil_timer.update()

    def deal_damage(self, target):
        true_damage = max(0, self.stats["Damage"] - target.stats['Armor'])
        target.stats_component.set_stat('Health', target.stats['Health'] - true_damage)

        if self.stats['Drain'] > 0:
            self.stats_component.set_stat('Health',self.stats['Health'] + self.stats['Drain'])
        
        if target.stats['Health'] <= 0:
            devourable_stats = [stat for stat in list(self.stats) if stat not in ['Growth Type', 'Mana', 'Name', 'base_health'] and self.stats[stat] > 0][:self.stats['Devour']]
            for stat in devourable_stats:
                if 'base_health' in target.stats:
                    # StatsComponent shows each gain in turn, one after another.
                    self.stats_component.set_stat(stat, self.stats[stat] + (target.stats['base_health'] if stat == 'Health' else target.stats[stat]))
            
            # Level up: heard as its +1 appears, after any Devour gains and a
            # short pause so it doesn't blur with the death sound
            self.stats_component.set_stat(self.stats['Growth Type'], self.stats[self.stats['Growth Type']] + 1,
                                          delay=LEVEL_UP_DELAY_FRAMES,
                                          on_show=lambda: play_sound(self.game, LEVEL_UP))
            if isinstance(target, Card):
                record(self.state, 'destroyed', self.playerNum)
                play_sound(self.game, CARD_DEATH)
            target.delete()

    def attack(self, targets):
        targets = list(targets)
        if not targets:
            return

        self.attackUsed = 1
        # Count arrows so the board stays locked until every splash arrow has
        # landed instead of unlocking when the first one hits.
        self.game.currentState.arrowFlies += len(targets)
        self.game.currentState.selectedCard = None
        self.arrow_woosh_sound.play()
        self.handle_bird_sound()
        arrows = [Arrow(self.game, self, target) for target in targets]
        # Copy: TransformComponent mutates its position Vector2 in place.
        self.before_position = self.transform_component.position.copy()
        home_position = self.before_position
        if self.place == 'field' and self.emptyZone:
            home_position = self.emptyZone.transform_component.position.copy()
            self.before_position = home_position.copy()
        self.transform_component.direction = -arrows[0].transform_component.direction
        self.transform_component.speed = 2

        def stop():
            self.transform_component.speed = 0
            self.recoil_timer = None
            self.transform_component.position = home_position.copy()
            self.transform_component.rect.topleft = self.transform_component.position

        def go_back():
            self.transform_component.direction = arrows[0].transform_component.direction
            self.recoil_timer = timer.Timer(5,stop)

        self.recoil_timer = timer.Timer(5,go_back)
        