"""Control central: estados, entrada, simulación, cámara, interfaces y persistencia. La simulación avanza por fotogramas con un objetivo de 60 FPS."""
import pygame as p, json, math, random
from pathlib import Path
from .art import *
from .physics import overlap, line, raster_rule, dda_line, midpoint_circle
from . import bosses, beasts
from .living import Living
from .persistence import atomic_save, record, merge_records, recover_records
ROOT = Path(__file__).resolve().parents[1]
# False restaura la progresión normal.
TEST_ALL_SKILLS = False

def fit_world_background(image, width, height):
    """Ajusta el fondo a las dimensiones del mundo conservando la relación de aspecto."""
    # Preserve aspect ratio; crop only the excess outside the world.
    iw, ih = image.get_size()
    if (iw, ih) == (width, height):
        return image
    scale = max(width / iw, height / ih)
    sw, sh = (max(width, round(iw * scale)), max(height, round(ih * scale)))
    scaled = p.transform.smoothscale(image, (sw, sh))
    return scaled.subsurface(p.Rect((sw - width) // 2, (sh - height) // 2, width, height)).copy()
DEFAULT_KEYS = {'left': p.K_j, 'right': p.K_l, 'up': p.K_i, 'down': p.K_k, 'jump': p.K_SPACE, 'attack': p.K_a, 'parry': p.K_s, 'dash': p.K_LSHIFT, 'heal': p.K_d, 'map': p.K_TAB, 'pause': p.K_ESCAPE}
KEY_LABELS = {'left': 'Izquierda', 'right': 'Derecha', 'up': 'Apuntar arriba', 'down': 'Apuntar abajo', 'jump': 'Saltar', 'attack': 'Atacar', 'parry': 'Escudo / parry', 'dash': 'Impulso', 'heal': 'Curar', 'map': 'Mapa', 'pause': 'Pausa'}

class Game:
    """Coordina la sesión, los recursos, la simulación y las pantallas."""

    def __init__(self):
        """Inicializa Pygame, carga las habitaciones y recupera las preferencias locales."""
        p.init()
        self.fullscreen = True
        self.window = p.display.set_mode((0, 0), p.FULLSCREEN)
        self.screen = p.Surface((W, H)).convert()
        p.display.set_caption('Ecos del Abismo')
        self.clock = p.time.Clock()
        self.font = p.font.Font(None, 25)
        self.big = p.font.Font(None, 62)
        self.cover = p.transform.smoothscale(p.image.load(str(ROOT / 'assets/portada.png')).convert(), (W, H))
        self.rooms = [json.loads((ROOT / f'niveles/{i}.json').read_text()) for i in range(20)]
        self.state = 'menu'
        self.sounds = {}
        self.records = self.read('records', []) or []
        self.elapsed = 0.0
        self.deaths = 0
        from .music import Music
        self.music = Music(ROOT / 'assets/music')
        settings = self.read('settings', {}) or {}
        self.volume = max(0, min(100, int(settings.get('volume', 80))))
        self.settings_return = 'menu'
        self.apply_volume()
        self.title_font = p.font.SysFont('Liberation Serif,Times New Roman,serif', 46, bold=True)
        self.menu_font = p.font.SysFont('Liberation Serif,Times New Roman,serif', 23)
        self.ui_font = p.font.SysFont('Liberation Serif,Times New Roman,serif', 18)
        self.menu_overlay = p.Surface((W, H), p.SRCALPHA)
        self.bindings = DEFAULT_KEYS.copy()
        self.rebind = None
        self.bind_notice = ''
        self.help_return = 'menu'
        self.slot = 1
        self.slot_mode = 'new'
        self.slot_return = 'menu'
        self.pending_slot = 1
        self.menu_index = 0
        self.nav_state = None
        self.map_return = 'play'
        legacy = self.read('save', None)
        if isinstance(legacy, dict) and 'room' in legacy and (not self.slot_data(1)):
            self.save('save_1', legacy)
        if not TEST_ALL_SKILLS:
            self.refresh_records()
        stored = settings.get('bindings', {})
        if isinstance(stored, dict):
            candidate = {a: stored.get(a, k) for a, k in DEFAULT_KEYS.items()}
            if all((isinstance(k, int) and k >= 0 for k in candidate.values())) and len(set(candidate.values())) == len(candidate):
                self.bindings = candidate

    def apply_volume(self):
        self.music.volume = self.volume / 100

    def change_volume(self, delta):
        self.volume = max(0, min(100, self.volume + delta))
        self.apply_volume()
        self.save_settings()

    def save_settings(self):
        self.save('settings', {'volume': self.volume, 'bindings': self.bindings})

    def control_rects(self):
        return [(a, p.Rect(76 + i // 6 * 246, 155 + i % 6 * 45, 230, 36)) for i, a in enumerate(DEFAULT_KEYS)]

    def read(self, n, default):
        """Lee un JSON local; devuelve el valor alternativo si no se puede leer o interpretar."""
        try:
            return json.loads((ROOT / f'data/{n}.json').read_text())
        except (OSError, ValueError):
            return default

    def save(self, n, d):
        """Escribe datos de sesión en JSON y comunica los errores de escritura."""
        try:
            atomic_save(ROOT / f'data/{n}.json', d)
            return True
        except OSError:
            self.notice = 'No se pudo guardar'
            self.notice_time = 180
            return False

    def refresh_records(self):
        """Reconcilia el historial con las victorias persistidas."""
        self.records = recover_records(self.records, (self.slot_data(n) for n in range(1, 4)))
        if self.read('records', None) != self.records:
            self.save('records', self.records)

    def sound(self, n):
        """Punto de llamada reservado para efectos sonoros; actualmente no reproduce audio."""
        # Sin efectos sonoros.
        pass

    def slot_data(self, n):
        d = self.read(f'save_{n}', None)
        return d if isinstance(d, dict) and isinstance(d.get('room'), int) and (0 <= d['room'] < len(self.rooms)) else None

    def has_save(self):
        return any((self.slot_data(n) is not None for n in range(1, 4)))

    def new(self, continued=False):
        """Inicia una partida o recupera el progreso de la ranura seleccionada."""
        d = self.read(f'save_{self.slot}', {}) if continued else {}
        self.hp = 6 if d.get('respawn') else max(1, min(6, d.get('hp', 6)))
        self.energy = d.get('energy', 0)
        self.deaths = d.get('deaths', 0)
        self.riposte = 0
        self.skills = set(d.get('skills', []))
        self.skills.update({'dash', 'double'} if TEST_ALL_SKILLS else ())
        self.dead = {tuple(x) for x in d.get('dead', [])}
        self.visited = set(d.get('visited', []))
        self.completed = bool(d.get('completed', False) or {(2, 0), (6, 0), (10, 0)}.issubset(self.dead))
        self.victory_record = d.get('victory_record', record(d.get('elapsed'), d.get('deaths')) if self.completed else None)
        self.dead.discard((10, 0))
        self.elapsed = d.get('elapsed', 0)
        self.checkpoint = d.get('room', 19)
        self.face = 1
        self.load(self.checkpoint, d.get('entry_x', 180 if self.checkpoint == 0 else 65), d.get('entry_y'))
        self.state = 'play'
        self.autosave()

    def load(self, i, x, y=None):
        """Carga geometría, enemigos, fondo y estado inicial de una habitación."""
        self.i = i
        self.room = self.rooms[i]
        self.z = self.room['zone']
        self.world_w = self.room.get('width', W)
        self.camera = max(0, min(self.world_w - W, x - W // 2))
        self.world_h = self.room.get('height', H)
        self.base = self.world_h - H
        self.camera_y = max(0, min(self.base, (y if y is not None else 420 + self.base) - H // 2))
        self.world = p.Surface((self.world_w, self.world_h), p.SRCALPHA)
        self.visited.add(i)
        self.bg = p.image.load(str(ROOT / f'assets/world_{i}.png')).convert()
        self.bg = fit_world_background(self.bg, self.world_w, self.world_h)
        if i in (0, 1, 3, 4, 5, 7, 8, 9, 11, 14, 15, 16, 17, 18):
            original = p.image.load(str(ROOT / f'assets/world_{i}.png')).convert()
            iw, ih = original.get_size()
            bw = max(W, round(iw * H / ih))
            self.fixed_bg = p.transform.smoothscale(original, (bw, H))
            self.camera_y = self.base
        self.living = Living(self.z, i, self.bg)
        self.platforms = [p.Rect(*r) for r in self.room['platforms']]
        self.player = p.Rect(x, 420 + self.base if y is None else y, 32, 46)
        self.safe_x = x
        self.safe_y = self.player.y
        self.aim = 'side'
        self.vx = self.vy = 0.0
        self.ground = False
        self.land = 0
        self.double_anim = 0
        self.jumps = 0
        self.coyote = self.buffer = self.dash = self.dashcool = self.attack = self.cool = self.inv = 0
        self.particles = []
        self.shots = []
        self.enemies = []
        self.notice = self.room['name']
        self.notice_time = 150
        self.shake = 0
        self.parry = self.parrycool = self.parryflash = 0
        self.parries = 0
        self.riposte = 0
        self.shield_anim = 0
        self.heal_anim = 0
        self.air_dash_used = False
        if i == 19:
            self.energy = 9
        self.tutorial_hurt = False
        if i == 19:
            from . import tutorial
            tutorial.reset(self)
        self.entry_x = self.player.x
        self.entry_y = self.player.y
        self.checkpoint = i
        for j, (kind, x, y) in enumerate(self.room['enemies']):
            if (i, j) in self.dead and i != 19:
                continue
            boss = kind == 'boss'
            hp = [20, 26, 32][self.z] if boss else 6 if kind == 'caster' else 2
            self.enemies.append(dict(id=j, kind=kind, r=p.Rect(x, y - 40 if boss else y + 10, 86 if boss else 24, 100 if boss else 22), hp=hp, maxhp=hp, home=x, y=y if boss else y + 10, t=0, dir=-1, style=2 if kind == 'fly' else (i + j) % 3))
        self.boss_intro = 3.0 if self.blocked() else 0.0
        self.boss_intro_started = None
        if i == 19:
            for e in self.enemies:
                if e['kind'] == 'fly':
                    c = e['r'].center
                    e['r'].size = (42, 34)
                    e['r'].center = c
                    e['y'] = e['r'].y

    def message(self, t):
        self.notice = t
        self.notice_time = 180

    def burst(self, x, y, c=None, n=18):
        for _ in range(n):
            self.particles.append([x, y, random.uniform(-4, 4), random.uniform(-4, 2), random.randint(12, 32), c or PALETTES[self.z]])

    def hurt(self, x, source=None, damage=1):
        """Resuelve parry, invulnerabilidad, daño y transición a reaparición."""
        if self.state != 'play':
            return
        if self.parry:
            self.parry = 0
            self.parryflash = 20
            self.inv = 28
            self.riposte = 0
            self.parries += 1
            self.burst(*self.player.center, (220, 250, 255), 35)
            self.sound('parry')
            if source is not None and source['kind'] != 'boss':
                beasts.knock(source, self.player.centerx, self.face, strong=True)
            if source is None or source['kind'] != 'boss':
                self.energy = min(self.energy_cap(), self.energy + 2)
            return True
        if self.inv or self.dash:
            return
        self.hp -= 2 if self.i == 10 and source is not None and (source['kind'] == 'boss') else damage
        self.inv = 75
        self.vx = 7 if x < self.player.centerx else -7
        self.vy = -5
        self.shake = 12
        self.sound('hurt')
        self.burst(*self.player.center, (255, 110, 120))
        if self.hp <= 0:
            self.sound('death')
            self.deaths += 1
            self.energy = 0
            self.state = 'respawn'
            self.autosave(True)

    def energy_cap(self):
        return 9

    def autosave(self, respawn=False):
        """Persiste el progreso y el punto de entrada de la habitación actual."""
        self.save(f'save_{self.slot}', dict(room=self.i, entry_x=self.entry_x, entry_y=self.entry_y, hp=self.hp, energy=self.energy, skills=list(self.skills), dead=list(self.dead), visited=list(self.visited), elapsed=self.elapsed, deaths=self.deaths, respawn=respawn, completed=self.completed, victory_record=self.victory_record))

    def shield_box(self):
        return self.player.inflate(24, 20) if self.parry else self.player

    def blocked(self):
        return any((e['kind'] == 'boss' for e in self.enemies))

    def update(self):
        """Actualiza entrada continua, física, combate, progresión y transiciones por fotograma."""
        if self.boss_intro > 0:
            now = p.time.get_ticks()
            if self.boss_intro_started is None:
                self.boss_intro_started = now
            self.boss_intro = max(0.0, 3.0 - (now - self.boss_intro_started) / 1000)
        was_ground = self.ground
        self.land = max(0, self.land - 1)
        self.elapsed += 1 / 60
        k = p.key.get_pressed()
        move_dir = int(k[self.bindings['right']]) - int(k[self.bindings['left']])
        self.notice_time = max(0, self.notice_time - 1)
        for a in ['heal_anim', 'shield_anim', 'double_anim', 'attack', 'cool', 'inv', 'dash', 'dashcool', 'buffer', 'coyote', 'shake', 'parry', 'parrycool', 'parryflash', 'riposte']:
            setattr(self, a, max(0, getattr(self, a) - 1))
        if self.ground:
            self.coyote = 7
            self.jumps = 0
            self.air_dash_used = False
        if self.buffer and (self.coyote or (('double' in self.skills or (self.i == 19 and self.player.centerx >= 2300)) and self.jumps < 2)):
            self.sound('jump' if self.coyote else 'double_jump')
            if not self.coyote:
                self.double_anim = 18
            if self.i == 19:
                from . import tutorial
                tutorial.jump(self, not self.coyote)
            self.vy = -12.8
            self.jumps = 1 if self.coyote else self.jumps + 1
            self.coyote = self.buffer = 0
            self.ground = False
            self.burst(*self.player.midbottom, n=9)
        if move_dir and (not self.dash):
            self.face = move_dir
        self.vx = self.face * (17 if self.i in (16, 19) else 10.5) if self.dash else max(-5.5, min(5.5, self.vx + move_dir * 0.85)) if move_dir else self.vx * 0.75
        oldx = self.player.x
        self.player.x += round(self.vx)
        gate = self.room.get('phase_gate')
        if gate and (not self.dash) and self.player.colliderect(p.Rect(*gate)):
            self.player.x = oldx
        for r in self.platforms:
            if r.height > 25 and overlap(self.player, r):
                if self.vx > 0:
                    self.player.right = r.left
                elif self.vx < 0:
                    self.player.left = r.right
        self.vy = 0 if self.dash else min(15, self.vy + 0.58)
        oldbottom = self.player.bottom
        self.player.y += round(self.vy)
        self.ground = False
        for r in self.platforms:
            if overlap(self.player, r) and (r.height > 25 or (self.vy >= 0 and oldbottom <= r.top)):
                if self.vy > 0:
                    self.player.bottom = r.top
                    self.ground = True
                    self.jumps = 0
                elif self.vy < 0:
                    self.player.top = r.bottom
                self.vy = 0
        if self.ground and (not was_ground):
            self.land = 8
        if self.ground and any((r.top == 470 + self.base and r.left + 20 <= self.player.centerx <= r.right - 20 for r in self.platforms)):
            self.safe_x = self.player.x
            self.safe_y = self.player.y
        if not self.ground and (not self.coyote) and (self.jumps == 0):
            self.jumps = 1
        if self.player.top > self.world_h + 20:
            self.parry = self.dash = self.inv = 0
            self.hurt(self.player.centerx)
            self.player.topleft = (self.safe_x, self.safe_y)
            self.vx = self.vy = 0
            self.jumps = 0
            self.dashcool = 0
            self.air_dash_used = False
        if self.i == 19 and self.player.centerx >= 4050 and (not getattr(self, 'tutorial_hurt', False)):
            self.hp = 3
            self.energy = 9
            self.tutorial_hurt = True
        if self.dash:
            self.burst(*self.player.center, n=2)
        hit = sword_hit(self.player, self.face, self.aim, self.attack)
        for idx, raw in enumerate(self.room.get('spikes', []) + self.room.get('pogo_air', [])):
            hazard = p.Rect(*raw)
            token = ('spike', idx)
            if attack_active(self.attack, self.aim) and self.aim == 'down' and (not self.ground) and (self.vy >= 0) and hit.colliderect(hazard) and (token not in self.struck):
                self.struck.add(token)
                if self.i == 19:
                    from . import tutorial
                    tutorial.pogo(self)
                self.air_dash_used = False
                self.air_dash_used = False
                self.vy = -12.8
                self.jumps = 1
                self.dashcool = 0
                self.dash = 0
                self.coyote = 0
                self.buffer = 0
                self.burst(*self.player.midbottom, n=16)
                self.sound('pogo')
            elif idx < len(self.room.get('spikes', [])) and self.player.colliderect(hazard):
                self.dash = 0
                self.parry = 0
                self.hurt(hazard.centerx)
                self.player.topleft = (self.safe_x, self.safe_y)
                self.vx = self.vy = 0
        if self.i == 19:
            from . import tutorial
            tutorial.update(self, hit, oldx)
        for e in self.enemies[:]:
            if self.boss_intro > 0 and e['kind'] == 'boss':
                continue
            r = e['r']
            e['t'] += 1
            t = e['t']
            kind = e['kind']
            dx = self.player.centerx - r.centerx
            sign = 1 if dx > 0 else -1
            if kind != 'boss' and e.get('stun', 0):
                e['stun'] -= 1
                stunned = True
            else:
                stunned = False
            if e.get('knock_ticks', 0) and kind != 'boss':
                beasts.knock_step(self, e)
                stunned = True
            elif stunned:
                pass
            elif self.i == 19:
                tutorial.enemy_step(self, e)
            elif kind == 'boss':
                bosses.step(self, e)
            else:
                beasts.step(self, e)
            body = bosses.body(e, self.z) if kind == 'boss' else r
            if attack_active(self.attack, self.aim) and overlap(hit, body) and (e['id'] not in self.struck) and (self.i != 19 or tutorial.valid_hit(self, e)):
                self.struck.add(e['id'])
                e['hp'] -= 1
                self.riposte = 0
                self.energy = min(self.energy_cap(), self.energy + 1)
                self.shake = 5
                self.burst(*r.center)
                self.sound('pogo' if self.aim == 'down' and (not self.ground) else 'enemy_hit')
                if kind != 'boss':
                    beasts.knock(e, self.player.centerx, self.face)
                if self.aim == 'down' and (not self.ground):
                    self.air_dash_used = False
                    self.vy = -12.8
                    self.jumps = 1
                    self.dashcool = 0
                    self.dash = 0
                    self.coyote = 0
                    self.buffer = 0
                    self.burst(*self.player.midbottom, n=16)
                if e['hp'] <= 0 and self.i == 19:
                    tutorial.enemy_dead(self, e)
                if e['hp'] <= 0:
                    self.sound('boss_death' if kind == 'boss' else 'enemy_death')
                    self.dead.add((self.i, e['id']))
                    self.enemies.remove(e)
                    continue
            if not stunned and overlap(self.shield_box(), body):
                self.hurt(r.centerx, e)
        for a in self.shots[:]:
            a[0] += a[2]
            a[1] += a[3]
            a[4] -= 1
            if self.i == 19 and any((q.colliderect(p.Rect(int(a[0]) - 7, int(a[1]) - 7, 14, 14)) for q in self.platforms)):
                self.shots.remove(a)
                continue
            if len(a) == 5 and overlap(self.shield_box(), p.Rect(int(a[0]) - 7, int(a[1]) - 7, 14, 14)):
                if self.hurt(a[0], damage=2 if self.i == 10 else 1):
                    if self.i == 19:
                        from . import tutorial
                        tutorial.parry(self)
                    a[2] *= -1
                    a[3] *= -1
                    a[4] = 360 if self.i == 19 else 45
                    a.append(True)
                else:
                    self.shots.remove(a)
            elif a[4] <= 0 or not 0 < a[0] < self.world_w:
                self.shots.remove(a)
            elif len(a) > 5:
                for e in self.enemies[:]:
                    if self.boss_intro > 0 and e['kind'] == 'boss':
                        continue
                    if self.i == 19 and e['kind'] != 'caster':
                        continue
                    if (bosses.body(e, self.z) if e['kind'] == 'boss' else e['r'].inflate(0, 30) if self.i == 19 and e['kind'] == 'caster' else e['r']).collidepoint(a[0], a[1]):
                        e['hp'] -= 2
                        if e['kind'] not in ('boss', 'caster'):
                            beasts.knock(e, self.player.centerx, self.face)
                        self.burst(*e['r'].center)
                        self.shots.remove(a)
                        if e['hp'] <= 0 and self.i == 19:
                            tutorial.enemy_dead(self, e)
                        if e['hp'] <= 0:
                            self.sound('boss_death' if e['kind'] == 'boss' else 'enemy_death')
                            self.dead.add((self.i, e['id']))
                            self.enemies.remove(e)
                        break
        if self.state != 'play':
            return
        for a in self.particles[:]:
            a[0] += a[2]
            a[1] += a[3]
            a[3] += 0.08
            a[4] -= 1
            if a[4] <= 0:
                self.particles.remove(a)
        for boss, skill in [(2, 'dash'), (6, 'double')]:
            if (boss, 0) in self.dead and skill not in self.skills:
                self.skills.add(skill)
                self.message('Habilidad obtenida: ' + ('Impulso (Shift)' if skill == 'dash' else 'Doble salto'))
                self.sound('unlock')
        if self.i == 10 and (10, 0) in self.dead and ((2, 0) in self.dead) and ((6, 0) in self.dead) and (self.state == 'play'):
            self.completed = True
            self.victory_record = record(self.elapsed, self.deaths) if not TEST_ALL_SKILLS else None
            self.autosave()
            self.state = 'win'
            if not TEST_ALL_SKILLS:
                self.records = merge_records(self.records, self.victory_record)
                self.save('records', self.records)
            return
        if self.state != 'play':
            return
        if self.room['secret'] and abs(self.player.centerx - 480) < 35 and (self.player.bottom > 380 + self.base):
            self.energy = self.energy_cap()
        if self.player.top < 0:
            self.player.top = 0
            self.vy = max(0, self.vy)
        for side in ('left', 'right'):
            if not (move_dir < 0 and self.player.centerx <= 58 if side == 'left' else move_dir > 0 and self.player.centerx >= self.world_w - 58):
                continue
            dest = None
            entry = None
            skill = None
            for door in self.room['doors']:
                if door['side'] == side and abs(self.player.bottom - door['y']) < 52:
                    dest = door['to']
                    skill = door['skill']
                    entry = next((q for q in self.rooms[dest]['doors'] if q['to'] == self.i), None)
                    break
            if dest is None and abs(self.player.bottom - (470 + self.base)) < 65:
                dest = self.room['exits'].get(side)
            if dest is not None:
                skill = skill or ('double' if max(self.z, self.rooms[dest]['zone']) >= 2 and min(self.z, self.rooms[dest]['zone']) <= 1 else 'dash' if max(self.z, self.rooms[dest]['zone']) >= 1 and min(self.z, self.rooms[dest]['zone']) == 0 else None)
                if self.i == 19 and self.enemies:
                    self.message(f'Puerta cerrada · Derrota a los enemigos restantes ({len(self.enemies)})')
                    self.player.right = min(self.world_w - 1, self.player.right)
                    self.vx = 0
                    continue
                if not self.blocked() and (not skill or skill in self.skills):
                    w = self.rooms[dest]['width']
                    x = 100 if (entry['side'] == 'left' if entry else side == 'right') else w - 132
                    if self.i == 19:
                        self.hp = 6
                        self.energy = 0
                    self.load(dest, x, entry['y'] - 46 if entry else 424 + self.rooms[dest]['height'] - 540)
                    self.autosave()
                    return
                if self.blocked():
                    self.message('El guardián custodia la salida')
            if side == 'left':
                self.player.left = max(0, self.player.left)
            else:
                self.player.right = min(self.world_w, self.player.right)

    def text(self, t, x, y, c=(224, 237, 245), big=False):
        self.screen.blit((self.big if big else self.font).render(t, True, c), (x, y))

    def draw(self):
        """Dibuja el mundo y recorta la región visible según la cámara."""
        c = PALETTES[self.z]
        t = self.elapsed
        target = max(0, min(self.world_w - W, self.player.centerx - W // 2))
        self.camera += (target - self.camera) * 0.16
        if abs(target - self.camera) < 1:
            self.camera = target
        target_y = self.base if self.i in (0, 1, 3, 4, 5, 7, 8, 9, 11, 14, 15, 16, 17, 18) else max(0, min(self.base, self.player.centery - H // 2))
        self.camera_y = target_y if self.i in (0, 1, 3, 4, 5, 7, 8, 9, 11, 14, 15, 16, 17, 18) else self.camera_y + (target_y - self.camera_y) * 0.16
        cam_y = round(self.camera_y)
        cam = round(self.camera)
        self.screen.blit(self.bg, (0, 0), p.Rect(cam, cam_y, W, H))
        s = self.world
        s.fill((0, 0, 0, 0))
        if self.i in (0, 1, 3, 4, 5, 7, 8, 9, 11, 14, 15, 16, 17, 18):
            bx = round((self.fixed_bg.get_width() - W) * cam / max(1, self.world_w - W))
            self.screen.blit(self.fixed_bg, (0, 0), p.Rect(bx, 0, W, H))
        for j in range(0):
            x = int((j * 137 + t * (7 + j % 9)) % W)
            y = int((j * 71 - t * (5 + j % 5)) % H)
            p.draw.circle(s, mix((35, 55, 75), c, 0.6), (x, y), 1 + j % 2)
        if self.i == 19:
            self.screen.blit(self.tutorial_bg, (0, 0))
        if self.i != 19:
            ambient(self.screen, self.z, t)
        else:
            from .tutorial import signs
            signs(self, s)
        if self.room.get('abyss'):
            fog = p.Surface((self.world_w, 110), p.SRCALPHA)
            for yy in range(110):
                p.draw.line(fog, (8, 7, 25, int(220 * (yy / 109) ** 1.8)), (0, yy), (self.world_w, yy))
            s.blit(fog, (0, self.world_h - 110))
        for r in self.platforms:
            if self.i == 19:
                from .tutorial import stone
                stone(s, r)
            elif r.top == 470 + self.base and r.width >= 145:
                masonry_floor(s, r, self.z)
            else:
                platform(s, r, c, self.z)
        for r in self.platforms:
            if self.i != 19 and r.width >= 180 and (r.top != 470 + self.base) and (r.x > 0) and (r.right < self.world_w):
                decor(s, r, self.z)
        for raw in self.room.get('spikes', []):
            q = p.Rect(*raw)
            p.draw.rect(s, (20, 15, 25), (q.x, q.y + 25, q.w, q.h - 25))
            for xx in range(q.x, q.right, 22):
                end = min(xx + 22, q.right)
                mid = (xx + end) // 2
                p.draw.polygon(s, (64, 48, 63), [(xx, q.y + 30), (mid, q.y), (end, q.y + 30)])
                p.draw.line(s, (225, 174, 132), (mid, q.y), (xx, q.y + 30), 2)
                p.draw.line(s, (110, 75, 82), (mid, q.y), (end, q.y + 30), 2)
        for raw in self.room.get('pogo_air', []):
            pogo_relic(s, p.Rect(*raw), t, self.z)
        for side, y, dest, skill in [(side, 470 + self.base, dest, None) for side, dest in self.room['exits'].items()] + [(q['side'], q['y'], q['to'], q['skill']) for q in self.room['doors']]:
            if self.i == 19:
                from .tutorial import door
                door(s, 0 if side == 'left' else self.world_w - 70, y)
            else:
                doorway(s, 0 if side == 'left' else self.world_w - 70, y, self.z, side)
        if self.room.get('phase_gate'):
            g = p.Rect(*self.room['phase_gate'])
            p.draw.rect(s, (18, 53, 77), g)
            p.draw.line(s, (100, 230, 255), g.midtop, g.midbottom, 3)
            for j in range(8):
                yy = g.y + int((j * 23 + t * 60) % g.height)
                p.draw.circle(s, (120, 225, 255), (g.centerx + int(math.sin(t * 5 + j) * 7), yy), 3)
        if False:
            p.draw.ellipse(s, (38, 60, 75), (75, 445 + self.base, 70, 12))
            p.draw.polygon(s, c, [(110, 385 + self.base), (128, 420 + self.base), (110, 445 + self.base), (92, 420 + self.base)])
            s.blit(self.font.render('E', True, c), (105, 365 + self.base))
        for e in self.enemies:
            if e['kind'] == 'boss':
                bosses.draw(s, e, self.z, t)
            elif e['kind'] == 'caster':
                from .tutorial import caster_draw
                caster_draw(s, e)
            elif self.i == 19:
                from .tutorial import enemy_draw
                enemy_draw(s, e)
            else:
                beasts.draw(s, e, t, c, self.z)
        for a in self.shots:
            if self.i == 19:
                from .tutorial import projectile
                projectile(s, a)
            else:
                bosses.projectile(s, a, self.z)
        for x, y, vx, vy, l, col in self.particles:
            p.draw.circle(s, col, (int(x), int(y)), max(1, l // 9))
        # External aura: behind the hero, with a larger open center.
        if self.shield_anim:
            im = pose('shield_activate', max(0, min(5, (24 - self.shield_anim) // 4)), 1, (148, 148))
            s.blit(im, (self.player.centerx - 74, self.player.bottom - 113))
        if self.heal_anim:
            heal_pose(s, self.player, self.face, self.heal_anim)
        if self.attack or not self.inv or self.inv % 8 < 5 or self.parryflash:
            combat_pose(s, self.player, t, self.face, self.attack, self.aim, self.parry, self.parryflash, self.vx, self.ground, self.vy, self.dash, self.land, self.inv, self.double_anim)
        self.screen.blit(s, (0, 0), p.Rect(cam, cam_y, W, H))
        s = self.screen
        # No screen-fixed vines: preserve the painted world and player visibility.
        if TEST_ALL_SKILLS:
            self.text('MODO PRUEBAS', 780, 42, (235, 216, 177))

    def map(self):
        from .cartography import draw
        draw(self)

    def menu_items(self):
        if self.state in ('credits', 'records'):
            return []
        if self.state == 'slots':
            return [(f'Partida {n}', f'slot_{n}') for n in range(1, 4)]
        if self.state == 'confirm_slot':
            return [('Sobrescribir partida', 'overwrite'), ('Cancelar', 'cancel_slot')]
        return {'menu': [('Nueva partida', 'new'), ('Continuar partida' if self.has_save() else 'Sin partida guardada', 'continue'), ('Controles', 'help'), ('Récords', 'records'), ('Créditos', 'credits'), ('Sonido', 'settings'), ('Salir', 'quit')], 'pause': [('Continuar', 'play'), ('Controles', 'help'), ('Sonido', 'settings'), ('Menú principal', 'menu')], 'lose': [('Volver al último guardado', 'continue'), ('Nueva partida', 'new'), ('Menú principal', 'menu')], 'win': [('Nueva partida', 'new'), ('Menú principal', 'menu'), ('Créditos', 'credits')], 'help': [('Restaurar controles', 'reset_keys')], 'settings': [('Silenciar' if self.volume else 'Activar sonido', 'mute')]}.get(self.state, [('Volver', 'back')])

    def menu_rects(self):
        if self.state == 'menu':
            return [p.Rect(65, 170 + i * 43, 320, 43) for i in range(len(self.menu_items()))]
        if self.state == 'pause':
            return [p.Rect(65, 184 + i * 32, 320, 32) for i in range(len(self.menu_items()))]
        if self.state == 'confirm_slot':
            return [p.Rect(70, 280 + i * 48, 310, 40) for i in range(2)]
        if self.state == 'settings':
            return [p.Rect(70, 325, 310, 40)]
        if self.state == 'records':
            return []
        if self.state == 'win':
            return [p.Rect(70, 280 + i * 45, 310, 43) for i in range(len(self.menu_items()))]
        if self.state == 'slots':
            return [p.Rect(70, 164 + i * 96, 310, 76) for i in range(3)]
        y = {'confirm_slot': 280, 'menu': 178, 'pause': 210, 'lose': 240, 'win': 270, 'settings': 275, 'help': 435, 'credits': 420, 'records': 440}.get(self.state, 360)
        return [p.Rect(190, 446, 248, 34)] if self.state == 'help' else [p.Rect(48, y + i * 40, 335, 36) for i in range(len(self.menu_items()))]

    def menu_action(self, action):
        """Procesa una acción de navegación y devuelve si debe continuar la aplicación."""
        if action == 'quit':
            return False
        if action == 'map':
            self.map_return = 'pause'
            self.state = 'map'
            return True
        if action in ('new', 'continue'):
            if action == 'continue' and self.state == 'lose':
                self.new(True)
            elif action == 'new' or self.has_save():
                self.slot_mode = action
                self.slot_return = self.state
                self.state = 'slots'
        elif action.startswith('slot_'):
            n = int(action[-1])
            d = self.slot_data(n)
            if self.slot_mode == 'continue':
                if d:
                    self.slot = n
                    self.new(True)
            elif d:
                self.pending_slot = n
                self.state = 'confirm_slot'
            else:
                self.slot = n
                self.new()
        elif action == 'overwrite':
            self.slot = self.pending_slot
            self.new()
        elif action == 'cancel_slot':
            self.state = 'slots'
        elif action == 'credits':
            self.credits_return = self.state
            self.state = 'credits'
        elif action == 'settings':
            self.settings_return = self.state
            self.state = 'settings'
        elif action == 'help':
            self.help_return = self.state
            self.state = 'help'
            self.rebind = None
            self.bind_notice = ''
        elif action == 'reset_keys':
            self.bindings = DEFAULT_KEYS.copy()
            self.rebind = None
            self.bind_notice = 'Controles originales restaurados'
            self.save_settings()
        elif action == 'back':
            self.rebind = None
            self.state = self.settings_return if self.state == 'settings' else self.help_return if self.state == 'help' else self.slot_return if self.state == 'slots' else getattr(self, 'credits_return', 'menu') if self.state == 'credits' else 'menu'
        elif action == 'volume':
            pass
        elif action == 'mute':
            if self.volume:
                self.previous_volume = self.volume
                self.change_volume(-self.volume)
            else:
                self.change_volume(getattr(self, 'previous_volume', 80))
        else:
            if self.state == 'pause' and action == 'menu':
                self.autosave()
            self.state = action
        return True

    def menu_mouse(self, pos):
        w, h = self.window.get_size()
        scale = min(w / W, h / H)
        return ((pos[0] - (w - W * scale) / 2) / scale, (pos[1] - (h - H * scale) / 2) / scale)

    def nav_items(self):
        controls = [('bind_' + a, r) for a, r in self.control_rects()] if self.state == 'help' else []
        return controls + [(a, r) for (_, a), r in zip(self.menu_items(), self.menu_rects()) if not (a == 'continue' and (not self.has_save())) and (not (self.state == 'slots' and a.startswith('slot_') and (self.slot_mode == 'continue') and (not self.slot_data(int(a[-1])))))]

    def nav_sync(self):
        if self.nav_state != self.state:
            self.nav_state = self.state
            self.menu_index = 1 if self.state == 'confirm_slot' else 0

    def selected(self, r):
        items = self.nav_items()
        return bool(items) and items[self.menu_index % len(items)][1] == r

    def focus_frame(self, r):
        if not hasattr(self, 'focus_art'):
            self.focus_art = p.image.load(str(ROOT / 'assets/focus101.png')).convert_alpha()
            self.focus_cache = {}
        size = (r.width + 14, r.height + 8)
        if size not in self.focus_cache:
            self.focus_cache[size] = p.transform.smoothscale(self.focus_art, size)
        self.screen.blit(self.focus_cache[size], self.focus_cache[size].get_rect(center=r.center))

    def nav_footer(self, y=493):
        s = self.screen
        gold = (237, 207, 149)
        f = self.ui_font
        o = p.Surface((W, 43), p.SRCALPHA)
        o.fill((8, 9, 20, 235))
        s.blit(o, (0, y - 5))
        p.draw.line(s, gold, (42, y - 5), (918, y - 5))
        p.draw.line(s, (125, 91, 55), (42, y + 32), (918, y + 32))
        groups = [(('up', 'down', 'left', 'right'), 'Navegar'), (('ENTER',), 'Asignar' if self.state == 'help' else 'Aceptar'), (('ESC',), 'Volver')]

        def kw(k):
            return max(23, f.size(k)[0] + 14) if len(k) > 1 and k.isupper() else 23
        widths = [sum((kw(k) + 5 for k in keys)) + f.size(label)[0] + 9 for keys, label in groups]
        x = (W - sum(widths) - 48) // 2
        for j, (keys, label) in enumerate(groups):
            for k in keys:
                r = p.Rect(x, y, kw(k), 25)
                pts = [(r.x + 4, r.y), (r.right - 4, r.y), (r.right, r.y + 4), (r.right, r.bottom - 4), (r.right - 4, r.bottom), (r.x + 4, r.bottom), (r.x, r.bottom - 4), (r.x, r.y + 4)]
                p.draw.polygon(s, (17, 14, 27), pts)
                p.draw.polygon(s, gold, pts, 1)
                if k in ('up', 'down', 'left', 'right'):
                    dx, dy = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}[k]
                    cx, cy = r.center
                    p.draw.line(s, gold, (cx - dx * 6, cy - dy * 6), (cx + dx * 6, cy + dy * 6), 2)
                    p.draw.lines(s, gold, False, [(cx + dx * 2 - dy * 4, cy + dy * 2 + dx * 4), (cx + dx * 6, cy + dy * 6), (cx + dx * 2 + dy * 4, cy + dy * 2 - dx * 4)], 2)
                else:
                    t = f.render(k, True, gold)
                    s.blit(t, t.get_rect(center=r.center))
                x += r.width + 5
            t = f.render(label, True, gold)
            s.blit(t, (x + 4, y + 3))
            x += t.get_width() + 9
            if j < 2:
                p.draw.line(s, gold, (x + 10, y + 3), (x + 10, y + 22))
                x += 24

    def navigate(self, k, items):
        if not items:
            return
        if self.state != 'help':
            self.menu_index = (self.menu_index + (-1 if k in (p.K_UP, p.K_LEFT) else 1)) % len(items)
            return
        r = items[self.menu_index % len(items)][1]
        dx, dy = {p.K_UP: (0, -1), p.K_DOWN: (0, 1), p.K_LEFT: (-1, 0), p.K_RIGHT: (1, 0)}[k]
        choices = []
        for i, (_, q) in enumerate(items):
            x, y = (q.centerx - r.centerx, q.centery - r.centery)
            forward = x * dx + y * dy
            cross = abs(x * dy - y * dx)
            if forward > 0:
                choices.append((cross * 4 + forward, i))
        if choices:
            self.menu_index = min(choices)[1]

    def pause_menu(self):
        # Share the main menu renderer, background and ambient animation.
        self.main_menu()
        self.pause_canvas = self.main_canvas

    def main_menu(self):
        """Dibuja la interfaz principal a la resolución de la ventana."""
        # Render the main menu independently of the 960x540 gameplay canvas.
        w, h = self.window.get_size()
        scale = min(w / W, h / H)
        size = (max(1, round(W * scale)), max(1, round(H * scale)))
        if getattr(self, 'main_size', None) != size:
            self.main_size = size
            self.main_canvas = p.Surface(size).convert()
            self.main_overlay = p.Surface(size, p.SRCALPHA)
            self.main_back = p.transform.smoothscale(p.image.load(str(ROOT / 'assets/main113.png')).convert(), size)
            self.main_focus = p.image.load(str(ROOT / 'assets/focus101.png')).convert_alpha()
            self.main_focus_cache = {}
            a = p.image.load(str(ROOT / 'assets/main_title113.png')).convert_alpha()
            f = min(270 * scale / a.get_width(), 88 * scale / a.get_height())
            self.main_title113 = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
            self.main_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (23, 19)]
        s = self.main_canvas
        if self.state in ('slots', 'help', 'settings', 'credits', 'records', 'win', 'pause', 'confirm_slot'):
            if getattr(self, 'slots_size', None) != size:
                self.slots_size = size
                self.slots_back = p.transform.smoothscale(p.image.load(str(ROOT / 'assets/slots106.png')).convert(), size)
            if self.state == 'help':
                if getattr(self, 'controls_back_size', None) != size:
                    self.controls_back_size = size
                    self.controls_back = p.transform.smoothscale(p.image.load(str(ROOT / 'assets/controls109.png')).convert(), size)
                s.blit(self.controls_back, (0, 0))
            else:
                s.blit(self.slots_back, (0, 0))
        else:
            s.blit(self.main_back, (0, 0))
        o = self.main_overlay
        o.fill((0, 0, 0, 0))
        t = p.time.get_ticks() / 1000

        def xy(x, y):
            return (round(x * scale), round(y * scale))
        # Keep particles away from the title, navigation and menu labels.
        for i in range(95):
            x = (i * 173 + math.sin(t * 0.7 + i) * 35 + t * (3 + i % 5)) % W
            y = 25 + (i * 97 - t * (12 + i % 23)) % 450
            if x < 390 and y < 430:
                continue
            c = (100, 210, 255) if x < 400 else (220, 145, 255) if x < 650 else (255, 160, 75)
            midpoint_circle(o, xy(x, y), max(1, round((0.7 + i % 2 * 0.6) * scale)), (*c, int(75 + 55 * math.sin(t * 2 + i))))
        for x, y, ww, hh, c in [(43, 145, 18, 110, (110, 220, 255)), (82, 420, 65, 45, (100, 210, 255)), (807, 142, 12, 70, (255, 140, 65)), (811, 205, 12, 68, (255, 120, 55))]:
            for j in range(13):
                xx = x + j * 7 % ww
                yy = y + (j * 29 + t * (55 + j % 4 * 12)) % hh
                p.draw.line(o, (*c, 40 + j % 4 * 12), xy(xx, yy), xy(xx, min(y + hh, yy + 12 + j % 8)), max(1, round(scale)))
        for x, y, c in [(750, 247, (40, 155, 255)), (520, 112, (255, 155, 55)), (850, 65, (255, 80, 45)), (895, 365, (255, 170, 70)), (930, 351, (255, 170, 70)), (840, 445, (255, 160, 60))]:
            for radius in range(38, 3, -4):
                p.draw.circle(o, (*c, int((39 - radius) * 0.8 * (1 + 0.45 * math.sin(t * 5 + x)))), xy(x, y), max(1, round(radius * scale)))
        s.blit(o, (0, 0))
        if self.state == 'confirm_slot':
            self.draw_confirm_native(s, scale, xy)
            return
        if self.state == 'win':
            self.draw_win_native(s, scale, xy)
            return
        if self.state == 'credits':
            self.draw_credits_native(s, scale, xy)
            return
        if self.state == 'records':
            self.draw_records_native(s, scale, xy)
            return
        if self.state == 'settings':
            self.draw_sound_native(s, scale, xy)
            return
        if self.state == 'slots':
            self.draw_slots_native(s, scale, xy)
            return
        if self.state == 'help':
            self.draw_controls_native(s, scale, xy)
            return
        if self.state == 'pause':
            if getattr(self, 'pause_title_scale', None) != scale:
                self.pause_title_scale = scale
                a = p.image.load(str(ROOT / 'assets/pause131_title.png')).convert_alpha()
                f = min(235 * scale / a.get_width(), 43 * scale / a.get_height())
                self.pause_title_native = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
            s.blit(self.pause_title_native, self.pause_title_native.get_rect(center=xy(220, 78)))
            p.draw.line(s, (237, 207, 149), xy(85, 130), xy(355, 130), max(1, round(scale)))
            p.draw.polygon(s, (237, 207, 149), [xy(220, 125), xy(225, 130), xy(220, 135), xy(215, 130)])
        else:
            s.blit(self.main_title113, self.main_title113.get_rect(center=xy(220, 78)))
        for (txt, action), r in zip(self.menu_items(), self.menu_rects()):
            disabled = action == 'continue' and (not self.has_save())
            active = self.selected(r) and (not disabled)
            f = self.main_fonts[0] if self.main_fonts[0].size(txt)[0] <= 228 * scale else self.main_fonts[1]
            if active:
                width, height = xy(310, 43)
                key = (width, height)
                if key not in self.main_focus_cache:
                    self.main_focus_cache[key] = p.transform.smoothscale(self.main_focus, (width, height))
                frame = self.main_focus_cache[key]
                s.blit(frame, frame.get_rect(midleft=xy(70, r.centery)))
            else:
                p.draw.line(s, (70, 66, 77), xy(120, r.bottom - 1), xy(326, r.bottom - 1), max(1, round(scale)))
            col = (130, 130, 140) if disabled else (255, 248, 235)
            a = f.render(txt, True, col)
            shadow = f.render(txt, True, (5, 6, 12))
            q = a.get_rect(midleft=xy(126, r.centery))
            s.blit(shadow, q.move(1, 1))
            s.blit(a, q)

    def draw_confirm_native(self, s, scale, xy):
        gold = (242, 210, 148)
        white = (255, 248, 235)
        if getattr(self, 'confirm_scale', None) != scale:
            self.confirm_scale = scale
            self.confirm_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (23, 18, 16)]
            a = p.image.load(str(ROOT / 'assets/overwrite133_title.png')).convert_alpha()
            f = min(330 * scale / a.get_width(), 43 * scale / a.get_height())
            self.confirm_title = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
        normal, detail, small = self.confirm_fonts

        def text(txt, y, font, col=white):
            a = font.render(txt, True, col)
            r = a.get_rect(center=xy(225, y))
            s.blit(font.render(txt, True, (5, 6, 12)), r.move(1, 2))
            s.blit(a, r)
        s.blit(self.confirm_title, self.confirm_title.get_rect(center=xy(225, 65)))
        text('Confirma tu decisión', 112, small, gold)
        p.draw.line(s, gold, xy(85, 132), xy(365, 132), max(1, round(scale)))
        p.draw.polygon(s, gold, [xy(225, 127), xy(230, 132), xy(225, 137), xy(220, 132)])
        text(f'La partida {self.pending_slot} perderá su progreso.', 190, detail)
        text('Esta acción no se puede deshacer.', 218, small, gold)
        for (txt, action), r in zip(self.menu_items(), self.menu_rects()):
            if self.selected(r):
                key = xy(310, 43)
                if key not in self.main_focus_cache:
                    self.main_focus_cache[key] = p.transform.smoothscale(self.main_focus, key)
                a = self.main_focus_cache[key]
                s.blit(a, a.get_rect(center=xy(*r.center)))
            else:
                p.draw.line(s, (135, 112, 79), xy(120, r.bottom), xy(330, r.bottom), max(1, round(scale)))
            text(txt, r.centery, normal)

    def draw_win_native(self, s, scale, xy):
        gold = (242, 210, 148)
        white = (255, 248, 235)
        if getattr(self, 'win_scale', None) != scale:
            self.win_scale = scale
            self.win_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (23, 19, 15)]
            a = p.image.load(str(ROOT / 'assets/win_title115.png')).convert_alpha()
            f = min(350 * scale / a.get_width(), 48 * scale / a.get_height())
            self.win_title = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
        normal, detail, small = self.win_fonts

        def text(txt, y, font, col=white):
            a = font.render(txt, True, col)
            r = a.get_rect(center=xy(225, y))
            s.blit(font.render(txt, True, (5, 6, 12)), r.move(1, 2))
            s.blit(a, r)

        def rule(y):
            p.draw.line(s, gold, xy(85, y), xy(365, y), max(1, round(scale)))
            p.draw.polygon(s, gold, [xy(225, y - 4), xy(229, y), xy(225, y + 4), xy(221, y)])
        s.blit(self.win_title, self.win_title.get_rect(center=xy(225, 65)))
        text('Aventura completada', 119, detail, gold)
        rule(141)
        sec = int(self.elapsed)
        text('Tiempo de partida', 178, small, gold)
        text(f'{sec // 60} min {sec % 60:02d} s', 204, normal)
        text(f'Muertes: {self.deaths}', 244, normal)
        rule(269)
        for (txt, action), r in zip(self.menu_items(), self.menu_rects()):
            if self.selected(r):
                key = xy(310, 43)
                if key not in self.main_focus_cache:
                    self.main_focus_cache[key] = p.transform.smoothscale(self.main_focus, key)
                a = self.main_focus_cache[key]
                s.blit(a, a.get_rect(center=xy(*r.center)))
            else:
                p.draw.line(s, (135, 112, 79), xy(125, r.bottom), xy(325, r.bottom), max(1, round(scale)))
            text(txt, r.centery, normal)
        text('Gracias por jugar', 451, detail, gold)

    def draw_credits_native(self, s, scale, xy):
        gold = (242, 210, 148)
        white = (255, 248, 235)
        if getattr(self, 'credits_scale', None) != scale:
            self.credits_scale = scale
            self.credits_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (28, 19, 16, 14)]
            a = p.image.load(str(ROOT / 'assets/credits_title.png')).convert_alpha()
            f = min(260 * scale / a.get_width(), 48 * scale / a.get_height())
            self.credits_title = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
        name, normal, detail, small = self.credits_fonts

        def text(txt, y, font, col=white):
            a = font.render(txt, True, col)
            r = a.get_rect(center=xy(225, y))
            s.blit(font.render(txt, True, (5, 6, 12)), r.move(1, 2))
            s.blit(a, r)

        def rule(y):
            p.draw.line(s, gold, xy(85, y), xy(365, y), max(1, round(scale)))
            p.draw.polygon(s, gold, [xy(225, y - 4), xy(229, y), xy(225, y + 4), xy(221, y)])
        s.blit(self.credits_title, self.credits_title.get_rect(center=xy(225, 65)))
        text('Ecos del Abismo', 112, normal, gold)
        rule(132)
        text('CREACIÓN Y DESARROLLO', 168, detail, gold)
        text('Sebastián Amador', 201, name)
        text('Programación · Diseño · Dirección artística', 234, small)
        rule(258)
        text('Proyecto académico de videojuego', 283, detail)
        text('Python · Pygame CE', 311, normal)
        text('Rasterización Bresenham · Colisiones AABB', 338, small)
        rule(365)
        text('Gracias por jugar', 402, normal, gold)

    def draw_records_native(self, s, scale, xy):
        """Dibuja la clasificación de tiempos y muertes con separadores rasterizados manualmente."""
        gold = (242, 210, 148)
        white = (255, 248, 235)
        muted = (185, 181, 190)
        if getattr(self, 'records_scale', None) != scale:
            self.records_scale = scale
            self.records_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (22, 17, 15)]
            a = p.image.load(str(ROOT / 'assets/records_title.png')).convert_alpha()
            f = min(260 * scale / a.get_width(), 48 * scale / a.get_height())
            self.records_title = p.transform.smoothscale(a, (max(1, round(a.get_width() * f)), max(1, round(a.get_height() * f))))
        normal, detail, small = self.records_fonts

        def text(txt, x, y, font, col=white):
            a = font.render(txt, True, col)
            r = a.get_rect(center=xy(x, y))
            s.blit(font.render(txt, True, (5, 6, 12)), r.move(1, 2))
            s.blit(a, r)
        s.blit(self.records_title, self.records_title.get_rect(center=xy(225, 65)))
        text('Mejores partidas completadas', 225, 112, detail, gold)
        raster_rule(s, xy(85, 132), xy(365, 132), gold, max(1, round(scale)))
        text('Puesto', 100, 151, small, gold)
        text('Tiempo', 225, 151, small, gold)
        text('Muertes', 350, 151, small, gold)
        if not self.records:
            text('Todavía no hay récords', 225, 240, normal)
            text('Completa el juego para registrar tu tiempo.', 225, 272, small, muted)
        for i, a in enumerate(self.records[:10]):
            y = 176 + i * 23
            seconds = int(a['time'])
            col = white
            text(f'{i + 1:02d}', 100, y, detail, col)
            text(f'{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}', 225, y, detail, col)
            text(str(a.get('deaths', '—')), 350, y, detail, col)
            raster_rule(s, xy(85, y + 11), xy(365, y + 11), (70, 66, 77), max(1, round(scale)), dda_line)

    def draw_sound_native(self, s, scale, xy):
        gold = (242, 210, 148)
        white = (255, 248, 235)
        if getattr(self, 'sound_scale', None) != scale:
            self.sound_scale = scale
            self.sound_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (24, 18, 15)]
            a = p.image.load(str(ROOT / 'assets/sound_title.png')).convert_alpha()
            f = min(245 * scale / a.get_width(), 48 * scale / a.get_height())
            self.sound_title = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
        normal, detail, small = self.sound_fonts

        def text(txt, x, y, font, col=white):
            a = font.render(txt, True, col)
            r = a.get_rect(center=xy(x, y))
            s.blit(font.render(txt, True, (5, 6, 12)), r.move(1, 2))
            s.blit(a, r)

        def frame(x, y, w, h):
            key = xy(w, h)
            if key not in self.main_focus_cache:
                self.main_focus_cache[key] = p.transform.smoothscale(self.main_focus, key)
            a = self.main_focus_cache[key]
            s.blit(a, a.get_rect(center=xy(x, y)))
        s.blit(self.sound_title, self.sound_title.get_rect(center=xy(225, 65)))
        text('Ajusta la música del abismo', 225, 112, detail, gold)
        p.draw.line(s, gold, xy(85, 132), xy(365, 132), max(1, round(scale)))
        p.draw.polygon(s, gold, [xy(225, 127), xy(230, 132), xy(225, 137), xy(220, 132)])
        text('Volumen de música', 225, 190, normal)
        text(f'{self.volume} %', 225, 233, normal, gold)
        r = p.Rect(*xy(112, 258), *xy(226, 15))
        p.draw.rect(s, (20, 13, 34), r, border_radius=max(1, round(5 * scale)))
        if self.volume:
            fill = r.inflate(-4 * scale, -4 * scale)
            fill.width = max(1, round(fill.width * self.volume / 100))
            p.draw.rect(s, gold, fill, border_radius=max(1, round(3 * scale)))
        p.draw.rect(s, gold, r, max(1, round(scale)), border_radius=max(1, round(5 * scale)))
        text('‹', 94, 265, normal, gold)
        text('›', 356, 265, normal, gold)
        for x, d in [(126, -1), (158, 1)]:
            k = p.Rect(*xy(x - 12, 286), *xy(24, 24))
            p.draw.rect(s, (18, 12, 31), k, border_radius=max(1, round(3 * scale)))
            p.draw.rect(s, gold, k, max(1, round(scale)), border_radius=max(1, round(3 * scale)))
            p.draw.line(s, white, xy(x - 6, 298), xy(x + 6, 298), max(2, round(2 * scale)))
            p.draw.lines(s, white, False, [xy(x + d * 1, 293), xy(x + d * 6, 298), xy(x + d * 1, 303)], max(2, round(2 * scale)))
        text('Ajustar volumen', 251, 298, detail, white)
        if self.menu_index == 0:
            frame(225, 345, 310, 43)
        text('Silenciar' if self.volume else 'Activar sonido', 225, 345, normal)

    def draw_slots_native(self, s, scale, xy):
        gold = (242, 210, 148)
        white = (255, 248, 235)
        muted = (185, 181, 190)

        def font(n):
            return p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale)))
        if getattr(self, 'slots_font_size', None) != scale:
            self.slots_font_size = scale
            self.slots_fonts = [font(n) for n in (37, 23, 16, 13)]
        title, normal, detail, small = self.slots_fonts

        def label(txt, x, y, f, col, center=False):
            a = f.render(txt, True, col)
            q = a.get_rect()
            q.midtop = xy(x, y) if center else (0, 0)
            if not center:
                q.topleft = xy(x, y)
            s.blit(f.render(txt, True, (5, 6, 12)), q.move(1, 2))
            s.blit(a, q)
        mode = 'new' if self.slot_mode == 'new' else 'continue'
        if not hasattr(self, 'slot_title_art'):
            self.slot_title_art = {}
        key = (mode, scale)
        if key not in self.slot_title_art:
            art = p.image.load(str(ROOT / f'assets/slots_title_{mode}.png')).convert_alpha()
            factor = min(290 * scale / art.get_width(), 43 * scale / art.get_height())
            self.slot_title_art[key] = p.transform.smoothscale(art, (max(1, round(art.get_width() * factor)), max(1, round(art.get_height() * factor))))
        art = self.slot_title_art[key]
        s.blit(art, art.get_rect(center=xy(225, 65)))
        label('Elige una ranura de guardado', 225, 103, detail, white, True)
        p.draw.line(s, gold, xy(85, 130), xy(365, 130), max(1, round(scale)))
        p.draw.polygon(s, gold, [xy(225, 125), xy(230, 130), xy(225, 135), xy(220, 130)])
        for (txt, action), r in zip(self.menu_items(), self.menu_rects()):
            d = self.slot_data(int(action[-1])) if action.startswith('slot_') else None
            disabled = action.startswith('slot_') and self.slot_mode == 'continue' and (not d)
            active = self.selected(r) and (not disabled)
            cy = r.y + 19 if action.startswith('slot_') else r.centery
            if active:
                key = xy(310, 43)
                if key not in self.main_focus_cache:
                    self.main_focus_cache[key] = p.transform.smoothscale(self.main_focus, key)
                frame = self.main_focus_cache[key]
                s.blit(frame, frame.get_rect(midleft=xy(70, cy)))
            label(txt, 225, cy - 13, normal, muted if disabled else white, True)
            if action.startswith('slot_'):
                if d:
                    sec = int(d.get('elapsed', 0))
                    completed = bool(d.get('completed', False) or {(2, 0), (6, 0), (10, 0)}.issubset({tuple(x) for x in d.get('dead', [])}))
                    if completed:
                        label('✦ Partida completada ✦', 225, r.y + 35, detail, gold, True)
                        label(self.rooms[d['room']].get('name', 'Sala'), 225, r.y + 53, small, gold, True)
                    else:
                        label(self.rooms[d['room']].get('name', 'Sala'), 225, r.y + 40, detail, gold, True)
                    label(f"{sec // 60} min {sec % 60:02d} s  ·  Muertes: {d.get('deaths', 0)}", 225, r.y + (68 if completed else 58), small, white, True)
                else:
                    label('Ranura vacía', 225, r.y + 43, detail, muted, True)
                if not active:
                    p.draw.line(s, (135, 112, 79), xy(125, r.y + 35), xy(325, r.y + 35), max(1, round(scale)))

    def draw_controls_native(self, s, scale, xy):
        gold = (235, 203, 143)
        white = (255, 248, 235)
        if getattr(self, 'controls_scale', None) != scale:
            self.controls_scale = scale
            self.controls_fonts = [p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * scale))) for n in (19, 15, 13)]
            a = p.image.load(str(ROOT / 'assets/controls_title.png')).convert_alpha()
            f = min(270 * scale / a.get_width(), 43 * scale / a.get_height())
            self.controls_title = p.transform.smoothscale(a, (round(a.get_width() * f), round(a.get_height() * f)))
        normal, small, tiny = self.controls_fonts

        def text(txt, x, y, font, col=white, center=False):
            a = font.render(txt, True, col)
            r = a.get_rect(center=xy(x, y)) if center else a.get_rect(midleft=xy(x, y))
            s.blit(font.render(txt, True, (5, 6, 12)), r.move(1, 2))
            s.blit(a, r)

        def rect(r):
            return p.Rect(*xy(r.x, r.y), *xy(r.w, r.h))

        def shape(r, fill, edge, width=1):
            x, y, w, h = r
            d = 5
            pts = [xy(x + d, y), xy(x + w - d, y), xy(x + w, y + d), xy(x + w, y + h - d), xy(x + w - d, y + h), xy(x + d, y + h), xy(x, y + h - d), xy(x, y + d)]
            p.draw.polygon(s, fill, pts)
            p.draw.polygon(s, edge, pts, max(1, round(width * scale)))
        s.blit(self.controls_title, self.controls_title.get_rect(center=xy(314, 70)))
        text('Personaliza tu forma de jugar', 314, 107, small, gold, True)
        p.draw.line(s, gold, xy(76, 125), xy(552, 125), max(1, round(scale)))
        for action, r in self.control_rects():
            active = self.selected(r)
            editing = self.rebind == action
            shape(r, (20, 15, 38) if active else (13, 16, 29), (221, 163, 255) if active else (145, 115, 76), 2 if active else 1)
            text(KEY_LABELS[action], r.x + 10, r.centery, normal)
            key = '...' if editing else p.key.name(self.bindings[action]).upper()
            key = {'SPACE': 'ESPACIO', 'LEFT SHIFT': 'SHIFT', 'ESCAPE': 'ESC', 'RIGHT SHIFT': 'SHIFT DER.'}.get(key, key)
            kr = p.Rect(r.right - 81, r.y + 6, 72, 24)
            shape(kr, (10, 12, 24), gold)
            kf = small if small.size(key)[0] < 64 * scale else tiny
            if kf.size(key)[0] > 64 * scale:
                a = kf.render(key, True, gold)
                a = p.transform.smoothscale(a, (round(64 * scale), a.get_height()))
                s.blit(a, a.get_rect(center=xy(*kr.center)))
            else:
                text(key, *kr.center, kf, gold, True)
        msg = 'Pulsa la nueva tecla · ESC cancela' if self.rebind else self.bind_notice or 'Selecciona una acción y pulsa ENTER para asignar.'
        text(msg, 314, 432, small, gold, True)
        r = self.menu_rects()[0]
        if self.selected(r):
            key = xy(260, 39)
            if key not in self.main_focus_cache:
                self.main_focus_cache[key] = p.transform.smoothscale(self.main_focus, key)
            a = self.main_focus_cache[key]
            s.blit(a, a.get_rect(center=xy(*r.center)))
        text('Restaurar controles', *r.center, normal, white, True)

    def menu(self):
        self.nav_sync()
        if self.state in ('menu', 'slots', 'help', 'settings', 'credits', 'records', 'win', 'confirm_slot'):
            self.main_menu()
            return
        if self.state == 'pause':
            self.pause_menu()
            return
        t = p.time.get_ticks() / 1000
        s = self.screen
        o = self.menu_overlay
        s.blit(self.cover, (0, 0))
        o.fill((0, 0, 0, 0))
        # Flowing waterfall highlights, drifting embers and flickering local lights.
        for i in range(110):
            x = (i * 173 + math.sin(t * 0.7 + i) * 35 + t * (3 + i % 5)) % W
            y = (i * 97 - t * (12 + i % 23)) % H
            c = (100, 210, 255) if x < 360 else (220, 145, 255) if x < 650 else (255, 160, 75)
            a = int(90 + 65 * math.sin(t * 2 + i))
            p.draw.circle(o, (*c, a), (int(x), int(y)), 1 + i % 2)
        for x, y, w, h, c in [(88, 160, 25, 135, (110, 220, 255)), (145, 305, 30, 120, (100, 210, 255)), (820, 132, 18, 110, (255, 140, 65)), (839, 192, 16, 85, (255, 120, 55))]:
            for j in range(13):
                xx = x + j * 7 % w
                yy = y + int((j * 29 + t * (55 + j % 4 * 12)) % h)
                p.draw.line(o, (*c, 45 + j % 4 * 12), (xx, yy), (xx, min(y + h, yy + 12 + j % 8)), 1)
        for x, y, c in [(765, 258, (40, 155, 255)), (495, 112, (255, 155, 55)), (851, 65, (255, 80, 45)), (890, 365, (255, 170, 70)), (927, 351, (255, 170, 70)), (840, 445, (255, 160, 60))]:
            for radius in range(42, 3, -4):
                p.draw.circle(o, (*c, int((43 - radius) * 0.9 * (1 + 0.45 * math.sin(t * 5 + x)))), (x, y), radius)
        s.blit(o, (0, 0))
        o.fill((0, 0, 0, 0))
        # Feathered shading rather than a panel.
        for x in range(0, 450, 3):
            p.draw.rect(o, (5, 7, 18, int(145 * (1 - x / 450) ** 1.6)), (x, 0, 3, H))
        s.blit(o, (0, 0))
        gold = (237, 207, 149)
        muted = (170, 139, 92)

        def label(txt, x, y, font, col):
            shadow = font.render(txt, True, (8, 8, 15))
            s.blit(shadow, (x + 2, y + 2))
            s.blit(font.render(txt, True, col), (x, y))
        if self.state == 'menu':
            self.screen.blit(self.brand_art, (75, 36)) if hasattr(self, 'brand_art') else None
            if not hasattr(self, 'brand_art'):
                self.brand_art = p.image.load(str(ROOT / 'assets/brand101.png')).convert_alpha()
                self.screen.blit(self.brand_art, (75, 36))
        else:
            title = {'slots': 'Nueva partida' if self.slot_mode == 'new' else 'Continuar partida', 'confirm_slot': 'Sobrescribir partida', 'pause': 'Pausa', 'settings': 'Sonido', 'help': 'Controles', 'records': 'Récords', 'credits': 'Créditos', 'lose': 'El espíritu ha caído', 'win': 'El abismo liberado'}[self.state]
            label(title, 48, 52, self.title_font, gold)
        p.draw.line(s, muted, (48, 166), (370, 166))
        p.draw.polygon(s, gold, [(48, 166), (53, 162), (58, 166), (53, 170)])
        info = {'help': ['J / L · Movimiento     ESPACIO · Salto', 'A · Ataque     I / K + A · Ataque vertical', 'S · Parry     SHIFT · Dash     D · Curar', 'TAB · Mapa     ESC · Pausa', 'Guardado automático por sala'], 'credits': ['Proyecto académico · Python y Pygame CE', 'Arte ilustrado y animaciones por estados', 'Rasterización Bresenham · Colisiones AABB'], 'records': [f"{i + 1}. {int(a['time']) // 60} min {int(a['time']) % 60:02d} s · Muertes: {a.get('deaths', '—')}" for i, a in enumerate(self.records[:7])] or ['Todavía no hay récords'], 'win': [f'Tiempo: {int(self.elapsed) // 60} min {int(self.elapsed) % 60:02d} s', f'Muertes: {self.deaths}'], 'lose': ['Tu espíritu puede regresar al último guardado.']}
        if self.state == 'help':
            for action, r in self.control_rects():
                active = self.rebind == action
                hover = self.selected(r)
                o.fill((0, 0, 0, 0))
                p.draw.rect(o, (12, 13, 26, 190), r, border_radius=4)
                s.blit(o, (0, 0))
                p.draw.rect(s, muted, r, 1, border_radius=4)
                if active or hover:
                    self.focus_frame(r)
                label(KEY_LABELS[action], r.x + 19, r.y + 8, self.ui_font, (230, 224, 215))
                key = '...' if active else p.key.name(self.bindings[action]).upper()
                key = {'SPACE': 'ESPACIO', 'LEFT SHIFT': 'SHIFT', 'ESCAPE': 'ESC'}.get(key, key)
                img = self.ui_font.render(key, True, gold)
                s.blit(img, (r.right - img.get_width() - 19, r.y + 8))
            label('Pulsa una tecla nueva' if self.rebind else self.bind_notice or 'Selecciona una acción para cambiar su tecla.', 48, 416, self.font, gold)
        # Footer occupies the bottom strip.
        elif self.state == 'credits':
            label('ECOS DEL ABISMO', 48, 185, self.menu_font, gold)
            label('Proyecto académico de videojuego', 48, 216, self.font, (230, 224, 215))
            label('DESARROLLO Y TECNOLOGÍA', 48, 252, self.font, gold)
            label('Python · Pygame CE', 48, 276, self.menu_font, (230, 224, 215))
            label('ARTE Y DISEÑO', 48, 313, self.font, gold)
            label('Ilustraciones y animaciones por estados', 48, 337, self.font, (230, 224, 215))
            label('Bresenham · Colisiones AABB', 48, 363, self.font, (230, 224, 215))
        elif self.state == 'confirm_slot':
            label(f'La partida {self.pending_slot} perderá su progreso.', 48, 190, self.font, gold)
            label('Esta acción no se puede deshacer.', 48, 220, self.font, (230, 224, 215))
        else:
            for i, txt in enumerate(info.get(self.state, [])):
                y = 182 + i * 30
                r = p.Rect(48, y - 3, 390, 27)
                o.fill((0, 0, 0, 0))
                p.draw.rect(o, (10, 12, 23, 155), r, border_radius=4)
                s.blit(o, (0, 0))
                label(txt, 56, y, self.font, (230, 224, 215))
        if self.state == 'settings':
            label(f'Volumen de música · {self.volume}%', 50, 190, self.menu_font, gold)
            p.draw.rect(s, (35, 30, 45), (50, 230, 310, 12), border_radius=5)
            p.draw.rect(s, gold, (50, 230, round(310 * self.volume / 100), 12), border_radius=5)
        for i, ((txt, action), r) in enumerate(zip(self.menu_items(), self.menu_rects())):
            disabled = self.state == 'menu' and action == 'continue' and (not self.has_save()) or (self.state == 'slots' and action.startswith('slot_') and (self.slot_mode == 'continue') and (not self.slot_data(int(action[-1]))))
            hover = self.selected(r) and (not disabled)
            col = (135, 135, 145) if disabled else gold if hover else (232, 225, 214)
            if self.state == 'slots' and action.startswith('slot_'):
                d = self.slot_data(int(action[-1]))
                o.fill((0, 0, 0, 0))
                p.draw.rect(o, (10, 12, 23, 170), r, border_radius=5)
                s.blit(o, (0, 0))
                p.draw.line(s, muted, r.bottomleft, r.bottomright)
                if hover:
                    self.focus_frame(r)
                label(txt, r.x + 12, r.y + 5, self.menu_font, col)
                if d:
                    sec = int(d.get('elapsed', 0))
                    detail = f"{self.rooms[d['room']].get('name', 'Sala')} · {sec // 60}m {sec % 60:02d}s · Muertes: {d.get('deaths', 0)}"
                else:
                    detail = 'Ranura vacía'
                label(detail, r.x + 12, r.y + 35, self.font, col)
                continue
            if hover:
                self.focus_frame(r)
            if self.state == 'menu':
                if not hover:
                    p.draw.line(s, (90, 75, 69), (r.x + 45, r.bottom - 1), (r.right - 40, r.bottom - 1))
                label(txt, r.x + 60, r.y + 3, self.menu_font, col)
            else:
                label(txt, r.x + 25, r.y + 6, self.menu_font, col)
        if self.state in ('menu', 'help', 'settings', 'slots', 'credits', 'records', 'confirm_slot'):
            self.nav_footer()

    def present(self):
        """Presenta la superficie correspondiente al estado actual en la ventana."""
        w, h = self.window.get_size()
        scale = min(w / W, h / H)
        size = (max(1, round(W * scale)), max(1, round(H * scale)))
        self.window.fill((0, 0, 0))
        image = self.map_canvas if self.state == 'map' else self.pause_canvas if self.state == 'pause' else self.main_canvas if self.state in ('menu', 'slots', 'help', 'settings', 'credits', 'records', 'win', 'confirm_slot') else self.screen if size == (W, H) else p.transform.smoothscale(self.screen, size)
        if self.state == 'play':
            from .hud import HUD
            if getattr(self, '_hud_scale', None) != scale:
                self._hud_scale = scale
                self._hud = HUD(scale)
            image = image.copy()
            self._hud.draw(image, self)
        self.window.blit(image, ((w - size[0]) // 2, (h - size[1]) // 2))
        p.display.flip()

    def run(self):
        """Ejecuta el ciclo de eventos, actualización, dibujo, audio y presentación a 60 FPS objetivo."""
        running = True
        p.mouse.set_visible(False)
        while running:
            for e in p.event.get():
                if e.type == p.QUIT:
                    if self.state in ('play', 'pause', 'map') or (self.state == 'settings' and self.settings_return == 'pause'):
                        self.autosave()
                    running = False
                if e.type != p.KEYDOWN:
                    continue
                k = e.key
                if self.state == 'help' and self.rebind:
                    if k == p.K_ESCAPE:
                        self.rebind = None
                        continue
                    if k in self.bindings.values() and k != self.bindings[self.rebind]:
                        self.bind_notice = 'Tecla ocupada; elige otra'
                        self.rebind = None
                    else:
                        self.bindings[self.rebind] = k
                        self.rebind = None
                        self.bind_notice = 'Control actualizado'
                        self.save_settings()
                    continue
                if self.state not in ('play', 'map'):
                    self.nav_sync()
                    items = self.nav_items()
                    if k == p.K_ESCAPE:
                        if self.state == 'pause':
                            self.state = 'play'
                        elif self.state == 'confirm_slot':
                            self.state = 'slots'
                        elif self.state != 'menu':
                            self.menu_action('back')
                    elif self.state == 'settings' and k in (p.K_LEFT, p.K_RIGHT):
                        self.menu_index = 0
                        self.change_volume(-5 if k == p.K_LEFT else 5)
                    elif k in (p.K_UP, p.K_DOWN, p.K_LEFT, p.K_RIGHT) and items:
                        previous = self.menu_index
                        self.navigate(k, items)
                        if previous != self.menu_index:
                            self.sound('menu_move')
                    elif k in (p.K_RETURN, p.K_KP_ENTER) and items:
                        self.sound('menu_confirm')
                        a = items[self.menu_index % len(items)][0]
                        if a.startswith('bind_'):
                            self.rebind = a[5:]
                            self.bind_notice = ''
                        else:
                            running = self.menu_action(a)
                    elif self.state == 'help':
                        for idx, (a, r) in enumerate(items):
                            if a.startswith('bind_') and self.bindings[a[5:]] == k:
                                self.menu_index = idx
                                break
                    continue
                if self.state == 'play':
                    if self.boss_intro > 0 and k not in (self.bindings['jump'], self.bindings['dash']):
                        continue
                    if k in (p.K_ESCAPE, self.bindings['pause']):
                        self.state = 'pause'
                    elif k == self.bindings['map']:
                        self.map_return = 'play'
                        self.state = 'map'
                    elif k == self.bindings['jump']:
                        self.buffer = 8
                    elif k == self.bindings['parry'] and (not self.dash):
                        self.parry = 18
                        self.parrycool = 0
                        self.attack = 0
                        self.shield_anim = 24
                        self.sound('shield')
                    elif k == self.bindings['attack'] and (not self.cool) and (not self.parry):
                        keys = p.key.get_pressed()
                        self.aim = 'up' if keys[self.bindings['up']] else 'down' if keys[self.bindings['down']] and (not self.ground) else 'side'
                        self.attack = 18
                        self.cool = 22
                        self.struck = set()
                        self.sound('attack')
                    elif k == self.bindings['dash'] and ('dash' in self.skills or (self.i == 19 and self.player.centerx >= 1350)) and (not self.dashcool) and (self.i not in (16, 19) or not self.air_dash_used):
                        self.dash = 12
                        self.dashcool = 21
                        self.air_dash_used = True
                        self.sound('dash')
                    elif k == self.bindings['heal'] and self.energy >= 3 and (self.hp < 6) and (self.i != 19 or self.tutorial_hurt):
                        self.energy -= 3
                        self.hp += 1
                        self.heal_anim = 48
                        self.sound('heal')
                        self.burst(*self.player.center, (120, 220, 255))
                        if self.i == 19:
                            from . import tutorial
                            tutorial.heal(self)
                elif self.state == 'map' and k in (p.K_ESCAPE, self.bindings['map'], self.bindings['pause']):
                    self.state = self.map_return
            if self.state == 'play':
                self.update()
                if self.state == 'respawn':
                    self.new(True)
                    self.inv = 75
                self.draw()
            elif self.state == 'map':
                self.map()
            else:
                self.menu()
            self.music.update(self)
            self.present()
            self.clock.tick(60)
        p.quit()
