"""Boss state machines, attack telegraphs and collision geometry at 60 Hz."""
import math
import pygame as p
NAMES = ['El Vigía de las Ruinas', 'La Matriarca de Cristal', 'El Rey Vacío']
COLORS = [(85, 210, 255), (195, 125, 255), (255, 65, 100)]

def body(e, z):
    """Calcula la caja física del jefe independientemente del sprite."""
    r = e['r']
    w, h = [(100, 126), (86, 120), (76, 145)][z]
    return p.Rect(r.centerx - w // 2, r.bottom - h, w, h)

def strike(g, e, box):
    """Registra la zona de peligro y procesa el contacto con el jugador."""
    e['hazard'] = box
    if not e.get('connected') and box.colliderect(g.shield_box()):
        e['connected'] = True
        g.hurt(box.centerx, e)

def step(g, e):
    r = e['r']
    z = g.z
    fast = e['hp'] * 2 <= e['maxhp']
    e['hazard'] = None
    if 'phase' not in e:
        e.update(phase=0, mode=0, base=470, connected=False, target=g.player.centerx)
        r.bottom = 470
    t = e['phase']
    mode = e['mode']
    direction = e['dir']
    target = e['target']
    warn = ([42, 38, 48, 36, 48, 40] if z == 0 else [42, 45, 40, 48, 36, 45] if z == 1 else [60, 60, 60, 60, 60, 60])[mode]
    active = ([20, 44, 48, 32, 45, 36] if z == 0 else [30, 40, 35, 48, 42, 36] if z == 1 else [42, 42, 38, 36, 48, 40])[mode]
    e['warning'] = t < warn
    e['active'] = warn <= t < warn + active
    if t == 0:
        if z == 2 and mode == 4:
            e['cross_dir'] = -e.get('cross_dir', -1)
        e['target'] = g.player.centerx
        e['dir'] = 1 if g.player.centerx > r.centerx else -1
        e['connected'] = False
        target = e['target']
        direction = e['dir']
    a = t - warn

    def shot(x, y, vx, vy):
        g.shots.append([x, y, vx, vy, 150])

    def fan(count, speed):
        angle = math.atan2(g.player.centery - r.centery, g.player.centerx - r.centerx)
        for j in range(count):
            b = angle + (j - (count - 1) / 2) * 0.23
            shot(r.centerx, r.centery, math.cos(b) * speed, math.sin(b) * speed)
    if e['active'] and mode >= 3:
        if z == 0:
            # double sword sweep
            if mode == 3:
                if a in (0, 16):
                    e['connected'] = False
                    g.shake = 7
                if a < 8 or 16 <= a < 24:
                    strike(g, e, p.Rect(r.centerx - 125, r.bottom - 105, 250, 105))
            # advancing leap
            elif mode == 4:
                r.bottom = 470 - int(170 * math.sin(math.pi * a / (active - 1)))
                r.centerx += direction * 8
                if a > active - 9:
                    strike(g, e, p.Rect(r.centerx - 115, r.bottom - 90, 230, 100))
            elif a in (0, 12, 24):
                g.shake = 9
                for d in (-1, 1):
                    shot(r.centerx, 450, d * 7, 0)
        elif z == 1:
            # sweeping aerial barrage
            if mode == 3:
                r.centerx += direction * 5
                if a % 8 == 0:
                    shot(r.centerx, r.bottom, 0, 6)
            elif mode == 4:
                if a in (0, 20):
                    for j in range(10):
                        shot(r.centerx, r.centery, math.cos(j * math.tau / 10 + a * 0.04) * 5, math.sin(j * math.tau / 10 + a * 0.04) * 5)
            elif a in (0, 12, 24):
                fan(3, 7)
        # teleport and cleave
        elif mode == 3:
            if a == 0:
                r.centerx = max(100, min(860, target - direction * 125))
                g.burst(*r.center, COLORS[z], 35)
            if 12 <= a < 25:
                strike(g, e, p.Rect(r.centerx - 135, r.bottom - 145, 270, 145))
        # crossing blades
        elif mode == 4:
            if a in (0, 16, 32):
                d = e.get('cross_dir', 1)
                shot(30 if d > 0 else 930, 400 - a // 16 * 70, d * 9, 0)
        elif a in (0, 20):
            for j in range(12):
                shot(r.centerx, r.centery, math.cos(j * math.tau / 12 + a * 0.03) * 6, math.sin(j * math.tau / 12 + a * 0.03) * 6)
    elif e['active']:
        if z == 0:
            if mode == 0:
                if a == 0:
                    g.shake = 7
                strike(g, e, p.Rect(r.centerx if direction > 0 else r.centerx - 145, r.bottom - 105, 145, 105))
            else:
                u = a / (active - 1)
                r.bottom = 470 - round(math.sin(math.pi * u) * (145 if mode == 1 else 205))
                r.centerx += max(-7, min(7, target - r.centerx))
                if mode == 2 and a >= active - 10:
                    strike(g, e, p.Rect(r.centerx - 95, r.bottom - 40, 190, 50))
                if a == active - 1:
                    g.shake = 15
                    g.burst(r.centerx, 465, n=40)
                    for d in (-1, 1):
                        shot(r.centerx, 450, d * (8 if fast else 6), 0)
        elif z == 1:
            if mode == 0:
                if a in (0, 18):
                    fan(5 if fast else 3, 5)
            elif mode == 1:
                r.centerx += max(-9, min(9, target - r.centerx))
                r.bottom = min(470, r.bottom + 10)
                strike(g, e, body(e, z).inflate(30, 10))
            elif a in (0, 17):
                for j in range(8):
                    shot(r.centerx, r.centery, math.cos(j * math.tau / 8) * 4, math.sin(j * math.tau / 8) * 4)
        elif mode == 0:
            if a == 0:
                g.burst(*r.center, COLORS[z], 40)
                g.shake = 12
            r.x += direction * (17 if fast else 15)
            strike(g, e, body(e, z).inflate(64, 0))
        elif mode == 1 and a in (0, 14, 28):
            fan(5 if fast else 3, 6)
        elif mode == 2 and a == 0:
            for x in range(90, 900, 130):
                shot(x, 20, 0, 6)
    if z == 1 and (not (mode == 1 and e['active'])):
        goal = 330 + int(math.sin(t * 0.08) * 22)
        r.bottom += max(-4, min(4, goal - r.bottom))
    if z != 1 and t >= warn + active:
        r.bottom = 470
    r.x = max(45, min(915 - r.width, r.x))
    e['phase'] += 1
    if e['phase'] >= warn + active + (30 if fast else 48):
        e['phase'] = 0
        e['mode'] = (mode + 1) % 6

def crescent(s, center, angle, radius, color, progress=0):
    fx = p.Surface((radius * 2 + 12, radius * 2 + 12), p.SRCALPHA)
    c = radius + 6
    for j in range(3):
        rr = radius - j * 7
        start = angle - 1.15 + progress * 0.5
        pts = []
        for k in range(25):
            u = k / 24
            a = start + 2.1 * u
            pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
        for k in range(24, -1, -1):
            u = k / 24
            a = start + 2.1 * u
            v = rr - 18 * math.sin(math.pi * u)
            pts.append((c + math.cos(a) * v, c + math.sin(a) * v))
        p.draw.polygon(fx, (*color, 85 + 65 * j) if j < 2 else (255, 225, 240, 245), pts)
    s.blit(fx, (int(center[0]) - c, int(center[1]) - c))

def projectile(s, a, z):
    x, y, vx, vy, l, *ref = a
    color = (100, 235, 255) if ref else COLORS[z]
    angle = math.atan2(vy, vx)
    dx, dy = (math.cos(angle), math.sin(angle))
    nx, ny = (-dy, dx)
    for length, width, col in [(44, 11, tuple((v // 3 for v in color))), (30, 7, color), (18, 3, (255, 235, 245))]:
        pts = [(x + dx * 12, y + dy * 12), (x + nx * width, y + ny * width), (x - dx * length, y - dy * length), (x - nx * width, y - ny * width)]
        p.draw.polygon(s, col, pts)

def draw(s, e, z, t):
    from .art import asset, _cache
    r = e['r']
    key = ('unique_boss', z, e['dir'])
    color = COLORS[z]
    mode = e.get('mode', 0)
    phase = e.get('phase', 0)
    if key not in _cache:
        img = asset(f'boss_unique_{z}.png')
        w, h = img.get_size()
        scale = [190, 205, 205][z] / h
        img = p.transform.smoothscale(img, (round(w * scale), round(h * scale)))
        _cache[key] = p.transform.flip(img, e['dir'] > 0, False)
    img = _cache[key]
    active = e.get('active')
    warning = e.get('warning')
    tilt = 0
    if active:
        tilt = e['dir'] * (-12 if mode == 0 else 8) * math.sin(phase * 0.2)
    if warning:
        tilt = e['dir'] * 4 * math.sin(phase * 0.15)
    if active or warning:
        # Illustrated body frames, with independent effects; simulation untouched.
        frame = phase // 4 % 6 if active else min(1, phase // 12)
        key2 = ('boss_motion', z, frame, e['dir'])
        if key2 not in _cache:
            a = asset(f'boss_motion_{z}_{frame}.png')
            _cache[key2] = p.transform.flip(a, e['dir'] > 0, False)
        img = _cache[key2]
        pos = (r.centerx - img.get_width() // 2, r.bottom - 260)
    else:
        img = p.transform.rotozoom(img, tilt, 1 + 0.018 * math.sin(t * 6))
        pos = (r.centerx - img.get_width() // 2, r.bottom - img.get_height())
    if z == 2 and active and (mode == 0):
        for j in range(5, 0, -1):
            ghost = img.copy()
            ghost.set_alpha(20 + j * 8)
            s.blit(ghost, (pos[0] - e['dir'] * j * 20, pos[1]))
    s.blit(img, pos)
    if active:
        angle = 0 if e['dir'] > 0 else math.pi
        if mode in (0, 3, 4):
            crescent(s, (r.centerx, r.bottom - 75), angle, 105, color, phase % 24 / 24)
        else:
            fx = p.Surface((220, 220), p.SRCALPHA)
            for j in range(3):
                rad = 36 + (phase * 3 + j * 22) % 65
                p.draw.arc(fx, (*color, 160), (110 - rad, 110 - rad, rad * 2, rad * 2), phase * 0.14 + j, phase * 0.14 + j + 2.2, 3)
            s.blit(fx, (r.centerx - 110, r.centery - 110))
    if warning:
        if z == 2 and mode == 0:
            end = 950 if e['dir'] > 0 else 10
            p.draw.line(s, (120, 30, 50), (r.centerx, r.bottom - 18), (end, r.bottom - 18), 3)
            p.draw.line(s, color, (r.centerx, r.bottom - 18), (end, r.bottom - 18), 1)
        elif z == 2 and mode == 2:
            for x in range(90, 900, 130):
                p.draw.line(s, (180, 65, 75), (x, 0), (x, 470), 2)
        else:
            p.draw.ellipse(s, color, (r.centerx - 55, r.bottom - 12, 110, 18), 2)
        for j in range(8):
            a = t * 5 + j * math.tau / 8
            p.draw.circle(s, color, (int(r.centerx + math.cos(a) * 55), int(r.centery + math.sin(a) * 55)), 2)
    if active and (z == 0 and mode == 0 or (z == 2 and mode == 0)):
        crescent(s, (r.centerx, r.bottom - 65), 0 if e['dir'] > 0 else math.pi, 145 if z == 0 else 115, color, phase % 20 / 20)
    if warning and mode >= 3:
        if z == 2 and mode == 3:
            p.draw.circle(s, color, (int(e.get('target', r.centerx)), 420), 45, 2)
        elif z == 1 and mode == 3:
            p.draw.line(s, color, (r.centerx, r.bottom), (r.centerx, 470), 2)
        else:
            p.draw.ellipse(s, color, (r.centerx - 125, r.bottom - 24, 250, 24), 2)
    if active and mode >= 3:
        if z == 0 or (z == 2 and mode == 3):
            crescent(s, (r.centerx, r.bottom - 65), 0 if e['dir'] > 0 else math.pi, 135, color, phase % 20 / 20)
        else:
            for j in range(4):
                rad = 35 + j * 17
                p.draw.arc(s, color, (r.centerx - rad, r.centery - rad, rad * 2, rad * 2), t * 5 + j, t * 5 + j + 2, 3)
    if active and z == 2 and (mode != 0):
        for j in range(3):
            rad = 40 + j * 15
            p.draw.arc(s, color, (r.centerx - rad, r.centery - rad, rad * 2, rad * 2), t * 4 + j, t * 4 + j + 1.7, 2)
# Phase transitions and additional patterns. Original six patterns remain intact.
_original_step = step
_original_draw = draw

def step(g, e):
    r = e['r']
    z = g.z
    stage = 1 if e['hp'] * 3 > e['maxhp'] * 2 else 2 if e['hp'] * 3 > e['maxhp'] else 3
    if stage != e.get('stage', 1):
        e.update(stage=stage, transition=48, phase=0, mode=6, extra=0, connected=False)
        g.shots.clear()
        g.shake = 18
        g.burst(*r.center, COLORS[z], 65)
        g.message('FASE ' + str(stage) + ' — ' + ['Furia', 'Ascensión', 'Despertar'][z])
    e['stage'] = stage
    if e.get('transition', 0):
        e['transition'] -= 1
        return
    if e.get('mode', 0) < 6:
        old = e.get('mode', 0)
        _original_step(g, e)
        if old == 5 and e.get('mode') == 0 and (stage >= 2):
            e.update(mode=6, extra=0)
        return
    t = e.get('extra', 0)
    mode = e['mode']
    warn = 36 if stage == 2 else 27
    e['warning'] = t < warn
    e['active'] = warn <= t < warn + 42
    if t == 0:
        e.update(target=g.player.centerx, dir=1 if g.player.centerx > r.centerx else -1, connected=False)
    a = t - warn
    if e['active']:
        if mode == 6:
            if z == 0:
                r.bottom = 470 - int(125 * math.sin(math.pi * a / 41))
                r.centerx += e['dir'] * 5
                if a > 30:
                    strike(g, e, p.Rect(r.centerx - 100, r.bottom - 65, 200, 70))
            elif z == 1:
                if a % 7 == 0:
                    g.shots.append([r.centerx, r.centery, (-1) ** (a // 7) * 5, 5, 140])
            else:
                if a == 0:
                    r.centerx = max(100, min(850, e['target'] - e['dir'] * 100))
                if a in (8, 24):
                    e['connected'] = False
                if 8 <= a < 16 or 24 <= a < 32:
                    strike(g, e, p.Rect(r.centerx - 125, r.bottom - 140, 250, 140))
        elif mode == 7:
            if a in (0, 14, 28):
                for j in range(5 + stage):
                    angle = math.pi * 2 * j / (5 + stage) + a * 0.06
                    g.shots.append([r.centerx, r.centery, math.cos(angle) * 6, math.sin(angle) * 6, 150])
        elif a in (0, 14, 28):
            for x in range(100, 900, 160):
                g.shots.append([x, 15, 0, 7, 120])
    r.x = max(45, min(915 - r.width, r.x))
    e['extra'] = t + 1
    e['phase'] = t
    if t >= warn + 42 + 28:
        e.update(mode=mode + 1 if mode < (8 if stage == 3 else 7) else 0, phase=0, extra=0)
        r.bottom = 470

def draw(s, e, z, t):
    _original_draw(s, e, z, t)
    stage = e.get('stage', 1)
    r = e['r']
    if stage > 1:
        color = COLORS[z]
        fx = p.Surface((240, 240), p.SRCALPHA)
        for j in range(stage):
            rad = 70 + j * 17
            p.draw.arc(fx, (*color, 140), (120 - rad, 120 - rad, rad * 2, rad * 2), t * 3 + j, t * 3 + j + 2.5, 3)
        s.blit(fx, (r.centerx - 120, r.centery - 120))
    if e.get('transition', 0):
        p.draw.circle(s, (245, 230, 255), r.center, 55 + e['transition'], 3)

# No bullet barrages: all patterns are physical, telegraphed and finite.
def step(g, e):
    r = e['r']
    z = g.z
    stage = 1 if e['hp'] * 3 > e['maxhp'] * 2 else 2 if e['hp'] * 3 > e['maxhp'] else 3
    if stage != e.get('stage', 1):
        e.update(stage=stage, transition=48, phase=0, mode=0, active=False, warning=False)
        g.shake = 18
        g.burst(*r.center, COLORS[z], 65)
    e['stage'] = stage
    if e.get('transition', 0):
        e['transition'] -= 1
        return
    t = e.get('phase', 0)
    m = e.get('mode', 0)
    warn = 38 - stage * 3
    active = 36
    if t == 0:
        e.update(dir=1 if g.player.centerx > r.centerx else -1, target=g.player.centerx, connected=False)
    d = e['dir']
    a = t - warn
    e['warning'] = t < warn
    e['active'] = 0 <= a < active
    if e['active']:
        if m in (0, 3, 6):
            if m == 3:
                r.x += d * (5 + stage)
            if m == 6 and a == 0:
                r.centerx = max(110, min(850, e['target'] - d * 100))
            if a in (0, 18) and m == 6:
                e['connected'] = False
            if 5 <= a < 19 or (m == 6 and 23 <= a < 31):
                strike(g, e, p.Rect(r.centerx if d > 0 else r.centerx - 135, r.bottom - 120, 135, 120))
        elif m in (1, 4, 7):
            r.bottom = 470 - round((150 + stage * 15) * math.sin(math.pi * a / 35))
            r.x += max(-8, min(8, e['target'] - r.centerx))
            if a >= 28:
                strike(g, e, p.Rect(r.centerx - 105, r.bottom - 65, 210, 65))
                g.shake = 5
        elif m in (2, 5):
            r.x += d * (10 + stage * 2)
            strike(g, e, body(e, z).inflate(35, 0))
        elif a >= 10:
            radius = 35 + (a - 10) * 6
            strike(g, e, p.Rect(r.centerx - radius, 440, radius * 2, 30))
    elif t >= warn + active:
        r.bottom = 470
    elif z == 1:
        r.bottom = max(330, r.bottom - 3)
    r.x = max(45, min(915 - r.width, r.x))
    e['phase'] = t + 1
    if t >= warn + active + 48:
        e.update(phase=0, mode=(m + 1) % (5 + 2 * (stage - 1)), active=False, warning=False)
        r.bottom = 470
# Restore the Vigía's distinctive original sword and leap patterns.
_physical_step = step

def step(g, e):
    if g.z != 0:
        e['stage'] = 1 if e['hp'] * 3 > e['maxhp'] * 2 else 2 if e['hp'] * 3 > e['maxhp'] else 3
        return _original_step(g, e)
    r = e['r']
    stage = 1 if e['hp'] * 3 > e['maxhp'] * 2 else 2 if e['hp'] * 3 > e['maxhp'] else 3
    if stage != e.get('stage', 1):
        e.update(stage=stage, transition=40, phase=0, mode=0, active=False, warning=False, connected=False)
        r.bottom = 470
        g.shake = 12
        g.burst(*r.center, COLORS[0], 40)
    e['stage'] = stage
    if e.get('transition', 0):
        e['transition'] -= 1
        return
    # Original modes 0–4: sword, two jumps, double sweep, advancing leap.
    # Mode 5 was a projectile barrage and is deliberately omitted.
    _original_step(g, e)
    if e.get('mode', 0) >= (3 if stage == 1 else 4 if stage == 2 else 5):
        e['mode'] = 0

# Keep at most the original pair of landing shockwaves, never a barrage.
# Illustrated attack poses, independent from the simulation and hitboxes.
def draw(s, e, z, t):
    from .art import asset, _cache
    r = e['r']
    mode = e.get('mode', 0)
    phase = e.get('phase', 0)
    d = e['dir']
    warning = e.get('warning')
    active = e.get('active')
    frame = 1 if warning else (3 if z == 0 and mode in (1, 2, 4) or (z == 1 and mode in (2, 4)) or (z == 2 and mode in (2, 5)) else 2) if active else 0
    key = ('boss_new', z, frame, d)
    if key not in _cache:
        a = asset(f'boss_new_{z}_{frame}.png')
        scale = [0.68, 0.67, 0.65][z]
        a = p.transform.smoothscale(a, (round(a.get_width() * scale), round(a.get_height() * scale)))
        _cache[key] = p.transform.flip(a, d < 0, False)
    img = _cache[key]
    pos = (r.centerx - img.get_width() // 2, r.bottom - img.get_height())
    if active and z == 2 and (mode == 0):
        for j in range(3, 0, -1):
            ghost = img.copy()
            ghost.set_alpha(25 + j * 12)
            s.blit(ghost, (pos[0] - d * j * 24, pos[1]))
    s.blit(img, pos)
    color = COLORS[z]
    if warning:
        p.draw.ellipse(s, color, (r.centerx - 55, r.bottom - 12, 110, 18), 2)
        if z == 2 and mode == 0:
            p.draw.line(s, color, (r.centerx, r.bottom - 18), (950 if d > 0 else 10, r.bottom - 18), 2)
        if z == 2 and mode == 2:
            for x in range(90, 900, 130):
                p.draw.line(s, color, (x, 0), (x, 470), 2)
    if e.get('transition', 0):
        p.draw.circle(s, color, r.center, 55 + e['transition'], 3)
_draw49 = draw
_projectile49 = projectile

def draw(s, e, z, t):
    if z == 1:
        return _draw49(s, e, z, t)
    r = e['r']
    m = e.get('mode', 0)
    phase = e.get('phase', 0)
    d = e['dir']
    if z == 0:
        from .art import asset, _cache
        warn = [42, 38, 48, 36, 48, 40][m]
        dur = [20, 44, 48, 32, 45, 36][m]
        a = max(0, phase - warn - 1)
        if e.get('warning'):
            f = 1 if phase < warn // 2 else 2 if m in (0, 3) else 6
        elif e.get('active'):
            if m in (1, 2, 4):
                f = 7 if a < dur - 8 else 8
            else:
                f = [3, 4, 5, 6][min(3, (a % 16 if m == 3 else a) * 4 // (16 if m == 3 else dur))]
        else:
            f = 0
        key = ('vigia50', f, d)
        if key not in _cache:
            im = p.transform.smoothscale(asset(f'vigia50_{f}.png'), (300, 200))
            _cache[key] = p.transform.flip(im, d < 0, False)
        im = _cache[key]
        s.blit(im, (r.centerx - 150, r.bottom - [185, 185, 185, 173, 173, 173, 176, 125, 178][f] + 2))
        return
    if e.get('warning'):
        warn = [60, 60, 60, 60, 60, 60][m]
        u = min(1, phase / warn)
        fx = p.Surface(s.get_size(), p.SRCALPHA)
        col = (255, 45, 105, int(45 + 100 * u))
        rad = int(65 + 18 * math.sin(phase * 0.22))
        p.draw.circle(fx, col, r.center, rad, 4)
        if m == 0:
            p.draw.rect(fx, col, (r.centerx if d > 0 else 0, r.bottom - 105, max(1, 950 - r.centerx if d > 0 else r.centerx), 105), 3)
        elif m == 2:
            for x in range(90, 900, 130):
                p.draw.rect(fx, col, (x - 9, 0, 18, 470))
        elif m == 3:
            p.draw.ellipse(fx, col, (int(e.get('target', r.centerx)) - 135, 435, 270, 30), 4)
        elif m == 4:
            for y in (400, 330, 260):
                p.draw.line(fx, col, (30, y), (930, y), 3)
        s.blit(fx, (0, 0))
    _draw49(s, e, z, t)

def projectile(s, a, z):
    if z != 2 or len(a) > 5:
        return _projectile49(s, a, z)
    x, y, vx, vy, l = a
    angle = math.atan2(vy, vx)
    dx, dy = (math.cos(angle), math.sin(angle))
    nx, ny = (-dy, dx)
    fx = p.Surface((100, 100), p.SRCALPHA)
    for length, width, col in [(43, 13, (125, 8, 55, 80)), (32, 9, (230, 22, 80, 170)), (21, 6, (255, 80, 120, 245)), (12, 3, (255, 235, 225, 255))]:
        pts = [(50 + dx * 9, 50 + dy * 9), (50 + nx * width, 50 + ny * width), (50 - dx * length, 50 - dy * length), (50 - nx * width, 50 - ny * width)]
        p.draw.polygon(fx, col, pts)
    for j in (-1, 1):
        pts = [(50 - dx * 5 + nx * j * 5, 50 - dy * 5 + ny * j * 5), (50 - dx * 19 + nx * j * 12, 50 - dy * 19 + ny * j * 12), (50 - dx * 31 + nx * j * 7, 50 - dy * 31 + ny * j * 7)]
        p.draw.polygon(fx, (255, 90, 125, 180), pts)
    s.blit(fx, (int(x) - 50, int(y) - 50))
_draw50 = draw
_projectile50 = projectile

def draw(s, e, z, t):
    if z != 2:
        return _draw50(s, e, z, t)
    from .art import asset, _cache
    r = e['r']
    m = e.get('mode', 0)
    phase = e.get('phase', 0)
    d = e['dir']
    warning = e.get('warning')
    active = e.get('active')
    durations = (42, 42, 38, 36, 48, 40)
    # One-way pose progression, no cycling back into the preparation pose.
    q = max(0, phase - 61)
    f = (0 if phase < 20 else 1 if phase < 40 else 2) if warning else (2 if q < 5 else 3 if q < durations[m] - 8 else 1) if active else 0
    key = ('rey62', f, d)
    if key not in _cache:
        a = asset(f'rey51_{f}.png')
        scale = 190 / 310
        a = p.transform.smoothscale(a, (round(a.get_width() * scale), round(a.get_height() * scale)))
        _cache[key] = p.transform.flip(a, d < 0, False)
    a = _cache[key]
    s.blit(a, (r.centerx - a.get_width() // 2, r.bottom - a.get_height()))
    if warning:

        def seal(x, y, size):
            frame = min(3, max(0, (phase - 1) // 15))
            key = ('sigil62', frame, size)
            if key not in _cache:
                _cache[key] = p.transform.smoothscale(asset(f'sigil51_{frame}.png'), (size, size))
            s.blit(_cache[key], (int(x) - size // 2, int(y) - size // 2))
        if m == 0:
            for x in range(r.centerx + d * 145, 950 if d > 0 else 10, d * 115):
                seal(x, r.bottom - 35, 65)
        elif m == 1:
            for j in (-1, 0, 1):
                seal(r.centerx + d * 125, r.centery + j * 48, 42)
        elif m == 2:
            for x in range(90, 900, 130):
                seal(x, 32, 64)
                seal(x, 448, 50)
        elif m == 3:
            seal(e.get('target', r.centerx), 435, 100)
        elif m == 4:
            for y in (400, 330, 260):
                seal(32 if e.get('cross_dir', 1) > 0 else 928, y, 72)
        else:
            for j in range(8):
                angle = j * math.tau / 8
                seal(r.centerx + math.cos(angle) * 145, r.centery + math.sin(angle) * 145, 38)

def projectile(s, a, z):
    if z != 2 or len(a) > 5:
        return _projectile50(s, a, z)
    from .art import asset, _cache
    x, y, vx, vy, l = a
    f = 3
    key = ('bolt51', f)
    if key not in _cache:
        im = asset(f'bolt51_{f}.png')
        _cache[key] = im
    im = _cache[key]
    angle = math.atan2(vy, vx)
    rot = p.transform.rotozoom(im, -math.degrees(angle), (76 + 2 * math.sin(l * 0.22)) / im.get_width())
    cx = x - math.cos(angle) * 12
    cy = y - math.sin(angle) * 12
    s.blit(rot, rot.get_rect(center=(round(cx), round(cy))))
