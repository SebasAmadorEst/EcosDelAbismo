"""Comportamiento, dibujo y retroceso de los enemigos comunes. Las capas de comportamiento anteriores se conservan cuando son referenciadas por alias."""
import math
import pygame as p
from .art import pose, enemy
NAMES = ('Larva abisal', 'Carapaz carmesí', 'Nómada espectral')

def step(g, e):
    r = e['r']
    z = g.z
    kind = e['kind']
    dx = g.player.centerx - r.centerx
    dy = g.player.centery - r.centery
    style = e['style']
    flying = kind == 'fly'
    state = e.setdefault('state', 'walk')
    tick = e.setdefault('clock', 0)
    e['clock'] += 1
    if state == 'walk':
        if abs(dx) < (280 if flying or style == 2 else 210) and abs(dy) < (220 if flying else 65):
            e.update(state='idle', clock=0, dir=1 if dx > 0 else -1, connected=False)
            return
        speed = 2 if style == 1 else 1
    elif state == 'idle':
        if tick >= (32 if style == 2 else 22):
            e.update(state='attack', clock=0)
            return
        speed = 0
    elif state == 'attack':
        speed = (4.5 if style == 1 else 4) if style != 2 else 0
        if tick == 4 and (flying or style == 2):
            a = math.atan2(dy, dx)
            g.shots.append([r.centerx, r.centery, math.cos(a) * 4.5, math.sin(a) * 4.5, 120])
        if 5 <= tick <= 17 and (not flying) and (style != 2):
            box = p.Rect(r.right - 5 if e['dir'] > 0 else r.left - 24, r.top - 8, 29, r.height + 8)
            if not e['connected'] and box.colliderect(g.player):
                e['connected'] = True
                g.hurt(r.centerx, e)
        if tick >= 30:
            e.update(state='recover', clock=0)
            return
    else:
        speed = 0
        if tick >= 36:
            e.update(state='walk', clock=0)
            return
    old = r.copy()
    if flying:
        r.x += e['dir'] * speed
        r.y = e['y'] + int(math.sin(e['t'] * 0.045) * 25)
        if abs(r.x - e['home']) > 95 or any((r.colliderect(q) for q in g.platforms)):
            r.topleft = old.topleft
            e['dir'] *= -1
    else:
        r.x += e['dir'] * (round(speed) if speed != 4.5 else 4 + tick % 2)
        if any((r.colliderect(q) for q in g.platforms)) or not any((q.collidepoint(r.centerx, r.bottom + 3) for q in g.platforms)) or (state != 'attack' and abs(r.x - e['home']) > 85):
            r.x = old.x
            e['dir'] *= -1
            if state == 'attack':
                e.update(state='recover', clock=0)
        e['vy'] = min(12, e.get('vy', 0) + 0.6)
        r.y += round(e['vy'])
        for q in g.platforms:
            if r.colliderect(q) and old.bottom <= q.top:
                r.bottom = q.top
                e['vy'] = 0

def draw(s, e, t, c, z):
    r = e['r']
    style = e['style']
    name = ('larva', 'carapaz', 'nomad')[z]
    state = e.get('state', 'walk')
    tick = e.get('clock', 0)
    if e['kind'] == 'fly' and z != 2 or (style == 1 and z == 2):
        enemy(s, e, t, c)
    else:
        if state == 'recover':
            state = 'idle'
        n = 8 if state == 'walk' or (state == 'attack' and name == 'carapaz') else 6
        frame = min(n - 1, tick * n // 24) if state == 'attack' else tick // 5 % n
        img = pose('beast_' + name + '_' + state, frame, e['dir'], (86, 69))
        s.blit(img, (r.centerx - 43, r.bottom - 66))
    if e.get('state') == 'idle' and e['kind'] == 'fly':
        p.draw.circle(s, c, (r.centerx, r.top - 12), 4 + tick // 8, 1)
    if e.get('state') == 'attack' and style != 2 and (e['kind'] != 'fly') and (5 <= tick <= 17):
        from .bosses import crescent
        crescent(s, (r.centerx, r.centery), 0 if e['dir'] > 0 else math.pi, 43, c, tick / 24)
# Regional sprites and deliberate, locked-target aerial dives.
_old_step = step

def step(g, e):
    if e['kind'] != 'fly':
        # Ground enemies never fire; use melee variants.
        e['style'] = e['id'] % 2
        r = e['r']
        e['home'] = max(r.x - 70, min(r.x + 70, e['home']))
        if r.left <= 0:
            e['dir'] = 1
        elif r.right >= g.world_w:
            e['dir'] = -1
        _old_step(g, e)
        r.clamp_ip(p.Rect(0, 0, g.world_w, g.world_h))
        return
    r = e['r']
    e['state'] = 'walk'
    e['clock'] = e.get('clock', 0) + 1
    # Patrol until the player enters the detection radius; hysteresis prevents flicker.
    old = r.copy()
    dx = g.player.centerx - r.centerx
    dy = g.player.centery - r.centery
    distance = math.hypot(dx, dy)
    e['alert'] = distance <= (270 if e.get('alert', False) else 190)
    if e['alert']:
        if abs(dx) > 12:
            e['dir'] = 1 if dx > 0 else -1
            r.x += e['dir'] * 2
        if abs(dy) > 20:
            r.y += 1 if dy > 0 else -1
    else:
        if abs(r.x - e['home']) > 70:
            e['dir'] = 1 if r.x < e['home'] else -1
        r.x += e['dir']
        target_y = e['y'] + round(math.sin(e['t'] * 0.045) * 15)
        r.y += max(-1, min(1, target_y - r.y))
    if r.left < 0 or r.right > g.world_w or any((r.colliderect(q) for q in g.platforms)):
        r.x = old.x
        e['dir'] *= -1
    if any((r.colliderect(q) for q in g.platforms)):
        r.y = old.y
    r.clamp_ip(p.Rect(0, 0, g.world_w, g.world_h))

def draw(s, e, t, c, z):
    r = e['r']
    state = e.get('state', 'walk')
    tick = e.get('clock', 0)
    row = (0, 4, 2)[z] + (e['kind'] == 'fly')
    frame = {'walk': 0, 'idle': 1, 'attack': 2, 'recover': 3}.get(state, 0)
    if state == 'walk' and e['kind'] == 'fly':
        frame = 0 if tick // 8 % 2 == 0 else 3
    if e['kind'] != 'fly':
        frame = tick // (2 if state == 'attack' else 4) % 8 if state in ('walk', 'attack') else 0
        img = pose('walk60_' + str(row), frame, e['dir'], (58, 41))
        s.blit(img, (r.centerx - 29, r.bottom - 40))
    else:
        frame = e['t'] // 4 % 4
        img = pose('wing65_' + str(z), frame, e['dir'], (76, 76))
        s.blit(img, (r.centerx - 38, r.centery - 44))

# No circular attack warning for ground enemies.
def knock(e, x, face, strong=False):
    """Aplica retroceso al enemigo tras un impacto."""
    direction = 1 if e['r'].centerx > x else -1 if e['r'].centerx < x else face
    e.update(knock_ticks=18 if strong else 10, knock_v=direction * (19 if strong else 7), state='recover', clock=0)

def knock_step(g, e):
    """Actualiza el desplazamiento de retroceso."""
    r = e['r']
    old = r.copy()
    r.x += round(e['knock_v'])
    e['knock_v'] *= 0.88
    e['knock_ticks'] -= 1
    if any((r.colliderect(q) for q in g.platforms)) or (e['kind'] != 'fly' and (not any((q.collidepoint(r.centerx, r.bottom + 3) for q in g.platforms)))):
        r.x = old.x
    r.clamp_ip(p.Rect(0, 0, g.world_w, g.world_h))
    if e['knock_ticks'] == 0 and e['kind'] != 'fly':
        e['home'] = r.x
        for q in g.platforms:
            if q.top - 3 <= r.bottom <= q.top + 3 and q.left <= r.centerx <= q.right:
                e['dir'] = 1 if r.centerx < q.centerx else -1
                break
        e.update(state='walk', clock=0)
