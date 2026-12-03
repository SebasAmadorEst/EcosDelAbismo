"""Reglas, señales y enemigos específicos de la habitación de aprendizaje."""
import pygame as p
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
_cache = {}
# Each gate requires a real action in its own station. Gates extend to the ceiling.
GATES = []

def reset(g):
    """Inicializa los datos específicos del tutorial."""
    g.tutorial_done = set()
    g.tutorial_bg = p.transform.smoothscale(p.image.load(str(ROOT / 'assets/world_19.png')).convert(), (960, 540))
    g.tutorial_tick = 0

def mark(g, k):
    if k not in g.tutorial_done:
        g.tutorial_done.add(k)
        g.burst(*g.player.center, (190, 180, 150), 12)

def jump(g, double):
    x = g.player.centerx
    if not double and 550 < x < 950:
        mark(g, 'jump')
    if double and 2300 < x < 2910:
        mark(g, 'double')

def pogo(g):
    if 950 < g.player.centerx < 1320:
        mark(g, 'pogo')

def parry(g):
    pass

def heal(g):
    if 3800 < g.player.centerx < 4350:
        mark(g, 'heal')

def targets():
    return []

def enemy_dead(g, e):
    k = {0: 'up', 1: 'up', 2: 'parry'}.get(e['id'])
    if k and (not any((q is not e and {0: 'up', 1: 'up', 2: 'parry'}.get(q['id']) == k for q in g.enemies))):
        mark(g, k)

def valid_hit(g, e):
    return e['kind'] != 'caster'

def update(g, hit, oldx):
    """Comprueba las reglas de avance de las estaciones del tutorial."""
    from .art import attack_active
    x = g.player.centerx
    g.tutorial_tick += 1
    if x > 300:
        mark(g, 'move')
    if 1800 < x < 2300 and g.dash:
        mark(g, 'dash')
    for k, r in targets():
        if g.aim == k and attack_active(g.attack, g.aim) and hit.colliderect(r):
            mark(g, k)
    for gx, k in GATES:
        if k not in g.tutorial_done and g.player.right > gx and (oldx + g.player.width <= gx):
            g.player.right = gx
            g.vx = 0

def stone(s, r):
    # Draw complete masonry courses, not stretched pieces of a floor illustration.
    p.draw.rect(s, (102, 102, 102), r)
    for y in range(r.y + 13, r.bottom, 23):
        for x in range(r.x - (y - r.y) // 23 % 2 * 20, r.right, 40):
            q = p.Rect(x, y, 39, 22).clip(r)
            if q.width and q.height:
                v = 112 + (x * 13 + y * 7) % 25
                p.draw.rect(s, (v, v, v), q)
                p.draw.rect(s, (75, 75, 75), q, 1)
    for x in range(r.x, r.right, 38):
        q = p.Rect(x, r.y, min(38, r.right - x), 13)
        p.draw.rect(s, (185, 185, 185), q, border_radius=3)
        p.draw.rect(s, (65, 65, 65), q, 1, border_radius=3)

def signs(g, s):
    if 'title' not in _cache:
        _cache['title'] = p.font.SysFont('serif', 30, bold=True)
        _cache['body'] = p.font.SysFont('serif', 21)
        for i in (0, 8, 1, 2, 4, 6, 7):
            _cache[i] = p.image.load(str(ROOT / f'assets/ink_lesson_{i}.png')).convert_alpha()
            _cache['move'] = p.image.load(str(ROOT / 'assets/ink_lesson_move.png')).convert_alpha()

    def key(a):
        name = p.key.name(g.bindings[a]).upper()
        return {'SPACE': 'ESPACIO', 'LEFT SHIFT': 'MAYÚS IZQ.', 'RIGHT SHIFT': 'MAYÚS DER.', 'RETURN': 'INTRO', 'ENTER': 'INTRO', 'ESCAPE': 'ESC', 'UP': 'ARRIBA', 'DOWN': 'ABAJO', 'LEFT': 'IZQUIERDA', 'RIGHT': 'DERECHA', 'BACKSPACE': 'RETROCESO', 'DELETE': 'SUPR', 'TAB': 'TAB', 'LEFT CTRL': 'CTRL IZQ.', 'RIGHT CTRL': 'CTRL DER.', 'LEFT ALT': 'ALT IZQ.', 'RIGHT ALT': 'ALT DER.'}.get(name, name)
    cards = [(215, 'MOVIMIENTO', key('left') + ' / ' + key('right'), 'move'), (680, 'SALTO', key('jump'), 0), (1050, 'POGO / ATAQUE ABAJO', key('down') + ' + ' + key('attack') + ' (en el aire)', 8), (1880, 'IMPULSO', key('dash'), 1), (2480, 'DOBLE SALTO', key('jump') + ' dos veces', 2), (3190, 'ATAQUE ARRIBA', key('up') + ' + ' + key('attack'), 4), (3750, 'DESVÍO / ESCUDO', key('parry') + ' · Devuelve proyectiles', 6), (4190, 'CURAR', key('heal'), 7)]
    for x, title, body, i in cards:
        for text, y, font in [(title, 100, _cache['title']), (body, 140, _cache['body'])]:
            im = font.render(text, True, (48, 42, 47))
            s.blit(im, (x - im.get_width() // 2, y))
        if i is not None:
            im = _cache[i]
            s.blit(im, (x - im.get_width() // 2, 184))
        p.draw.line(s, (100, 95, 90), (x - 105, 174), (x + 105, 174), 1)
    for k, r in targets():
        if k not in g.tutorial_done:
            p.draw.rect(s, (83, 71, 83), r, border_radius=5)
            p.draw.rect(s, (199, 181, 150), r, 3, border_radius=5)
            p.draw.circle(s, (210, 193, 160), r.center, 7, 2)
    for x, k in GATES:
        if k not in g.tutorial_done:
            p.draw.line(s, (94, 81, 94), (x, 0), (x, 470), 5)
            for y in range(20, 470, 35):
                p.draw.polygon(s, (157, 139, 142), [(x, y - 7), (x + 5, y), (x, y + 7), (x - 5, y)], 1)

def enemy_step(g, e):
    import math
    r = e['r']
    e['clock'] = e.get('clock', 0) + 1
    e['state'] = 'walk'
    if e['kind'] == 'caster':
        e['dir'] = -1 if g.player.centerx < r.centerx else 1
        if abs(g.player.centerx - r.centerx) < 520 and e['clock'] % 150 == 100:
            g.shots.append([r.centerx, r.bottom - 33, 2.5 * e['dir'], 0, 360])
        return
    if e['kind'] == 'fly':
        dx = g.player.centerx - r.centerx
        dy = g.player.centery - r.centery
        if abs(dx) < 125 and abs(dy) < 135:
            e['alert'] = True
        if e.get('alert'):
            e['dir'] = 1 if dx > 0 else -1
            old = r.copy()
            if e['clock'] % 2 == 0:
                r.x += max(-1, min(1, dx))
                r.y += max(-1, min(1, dy))
            if any((r.colliderect(q) for q in g.platforms)):
                r.topleft = old.topleft
        else:
            r.y = e['y'] + round(math.sin(e['t'] * 0.06) * 8)
        return
    span = 35 if e['id'] == 4 else 55
    if e['kind'] == 'ground' and abs(g.player.centerx - r.centerx) < 85:
        e['dir'] = 1 if g.player.centerx > r.centerx else -1
    if abs(r.x - e['home']) >= span:
        e['dir'] = 1 if r.x < e['home'] else -1
    old = r.copy()
    r.x += e['dir']
    if e['kind'] == 'fly':
        r.y = e['y'] + round(math.sin(e['t'] * 0.06) * 12)
    if any((r.colliderect(q) for q in g.platforms)) or (e['kind'] == 'ground' and (not any((q.collidepoint(r.centerx, r.bottom + 3) for q in g.platforms)))):
        r.topleft = old.topleft
        e['dir'] *= -1

def caster_draw(s, e):
    from .art import pose
    r = e['r']
    t = e.get('clock', 0) % 150
    f = min(7, max(0, (t - 65) // 5)) if 65 <= t <= 105 else t // 15 % 3
    im = pose('tutorial_caster', f, e['dir'], (90, 90))
    s.blit(im, (r.centerx - 45, r.bottom - 90))

def enemy_draw(s, e):
    from .art import pose
    r = e['r']
    size = 82 if e['kind'] == 'fly' else 58
    im = pose('tutorial_' + e['kind'], e.get('clock', 0) // 8 % 8, e['dir'], (size, size))
    s.blit(im, (r.centerx - size // 2, r.centery - size // 2 if e['kind'] == 'fly' else r.bottom - 50))

def door(s, x, y):
    if 'door' not in _cache:
        im = p.image.load(str(ROOT / 'assets/tutorial_door.png')).convert_alpha()
        _cache['door'] = p.transform.smoothscale(im.subsurface(im.get_bounding_rect()).copy(), (100, 110))
    s.blit(_cache['door'], (x - 15, y - 108))

def projectile(s, a):
    x, y = map(int, a[:2])
    p.draw.circle(s, (55, 55, 55), (x, y), 9)
    p.draw.circle(s, (165, 165, 165), (x, y), 7)
    p.draw.circle(s, (235, 235, 235), (x, y), 4)
