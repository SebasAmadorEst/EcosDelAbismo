"""Recursos visuales, caché, transformaciones, animaciones y geometría de ataques. Las redefiniciones históricas y sus alias se conservan en orden: algunas son utilizadas como alternativas por las versiones posteriores."""
import pygame as p, math, random
W, H = (960, 540)
PALETTES = [(55, 190, 222), (175, 115, 235), (239, 100, 107)]

def mix(a, b, t):
    return tuple((int(x + (y - x) * t) for x, y in zip(a, b)))

def background(z, seed=0):
    r = random.Random(seed + z * 300)
    c = PALETTES[z]
    s = p.Surface((W, H))
    for y in range(H):
        p.draw.line(s, mix((5, 9, 17), mix((15, 23, 36), c, 0.2), math.sin(y / H * math.pi / 2)), (0, y), (W, y))
    for x, y, rad in [(200, 240, 240), (740, 310, 210)]:
        for a in range(rad, 0, -5):
            p.draw.circle(s, mix((12, 20, 30), c, 0.12 * (1 - a / rad)), (x, y), a)
    for layer in range(3):
        col = mix((7, 12, 21), c, 0.15 - layer * 0.045)
        for x in range(-80, W + 100, 145 - layer * 25):
            y = r.randrange(70, 230)
            w = r.randrange(45, 95)
            p.draw.polygon(s, col, [(x, H), (x, y + 80), (x + w // 2, y), (x + w, y + 80), (x + w, H)])
            p.draw.polygon(s, (8, 13, 23), [(x + 12, H), (x + 12, y + 90), (x + w // 2, y + 28), (x + w - 12, y + 90), (x + w - 12, H)])
            for j in range(y + 100, H, 35):
                p.draw.line(s, col, (x, j), (x + 12, j + 3), 2)
        pts = [(0, H)] + [(x, r.randrange(360 - layer * 12, 490)) for x in range(0, W + 60, 60)] + [(W, H)]
        p.draw.polygon(s, col, pts)
    for i in range(130):
        x = r.randrange(W)
        y = r.randrange(H)
        p.draw.circle(s, mix((12, 20, 30), c, r.uniform(0.1, 0.45)), (x, y), r.choice([1, 1, 2]))
    for x in range(0, W, 55):
        h = r.randrange(12, 100)
        p.draw.polygon(s, (5, 10, 17), [(x, 0), (x + 55, 0), (x + 20, h)])
    return s

def platform(s, r, c):
    p.draw.rect(s, (12, 19, 29), r)
    p.draw.rect(s, (38, 52, 65), r, 2)
    for y in range(r.top + 8, r.bottom, 22):
        for x in range(r.left - 20 + y % 3 * 8, r.right, 48):
            q = p.Rect(x, y, 46, 20).clip(r)
            if q.width > 2:
                p.draw.rect(s, mix((18, 27, 38), c, 0.035 * ((x + y) % 4)), q)
                p.draw.line(s, (44, 54, 65), q.topleft, q.topright)
    p.draw.line(s, mix((45, 63, 75), c, 0.45), r.topleft, r.topright, 3)
    for x in range(r.left + 12, r.right - 8, 37):
        h = 5 + x * 17 % 18
        p.draw.polygon(s, mix((24, 45, 55), c, 0.5), [(x, r.top), (x + 4, r.top - h), (x + 9, r.top - 2)])
        p.draw.line(s, c, (x + 4, r.top - h), (x + 5, r.top - 3))

def spirit(s, x, y, t, facing, attack, hurt):
    x = int(x)
    y = int(y)
    f = facing
    bob = int(math.sin(t * 8) * 2)
    y += bob
    glow = p.Surface((120, 120), p.SRCALPHA)
    for rad in range(50, 4, -3):
        p.draw.circle(glow, (15, 100, 170, 5), (60, 50), rad)
    s.blit(glow, (x - 60, y - 50), special_flags=p.BLEND_RGBA_ADD)
    for j in range(4):
        tail = int(math.sin(t * 12 + j) * 5)
        p.draw.polygon(s, (18 + j * 7, 25 + j * 8, 38 + j * 9), [(x - 12, y + 5), (x + 12, y + 8), (x - f * (25 + j * 4), y + 28 + tail), (x - f * 8, y + 22)])
    for j in range(3):
        k = int(math.sin(t * 10 + j) * 6)
        p.draw.polygon(s, [(19, 124, 224), (62, 205, 255), (185, 249, 255)][j], [(x - 20 + j * 5, y + 4), (x - 22 + j * 8, y - 14), (x - f * (12 + j * 3) + k, y - 40 + j * 6), (x + 9, y - 23), (x + 21 - j * 3, y - 5), (x + 15, y + 10)])
    p.draw.ellipse(s, (5, 13, 24), (x - 16, y - 12, 32, 27))
    p.draw.ellipse(s, (49, 105, 134), (x - 16, y - 12, 32, 27), 2)
    for dx in [-6, 6]:
        p.draw.ellipse(s, (224, 255, 255), (x + dx + f * 3 - 3, y - 4, 6, 9))
    if attack:
        a = p.Rect(x - 75 if f < 0 else x - 5, y - 38, 80, 82)
        p.draw.arc(s, (39, 148, 219), a, 1.6 if f < 0 else -1.5, 4.7 if f < 0 else 1.5, 13)
        p.draw.arc(s, (218, 255, 255), a, 1.6 if f < 0 else -1.5, 4.7 if f < 0 else 1.5, 4)

def enemy(s, e, t, c):
    r = e['r']
    x, y = r.center
    boss = e['kind'] == 'boss'
    fly = e['kind'] == 'fly'
    col = (40, 25, 43) if not boss else (54, 42, 57)
    for j in range(4):
        dx = (j - 1.5) * r.width / 4
        dy = int(math.sin(t * 12 + j) * 5)
        p.draw.line(s, (71, 53, 74), (x + dx, y), (x + dx * 1.6, r.bottom + dy), 4 if not boss else 8)
    if fly:
        for f in [-1, 1]:
            p.draw.polygon(s, (69, 64, 100), [(x, y), (x + f * 32, y - 15 + int(math.sin(t * 20) * 10)), (x + f * 19, y + 9)])
    p.draw.ellipse(s, col, r)
    p.draw.ellipse(s, mix(col, c, 0.45), r, 2)
    for j in [-1, 1]:
        p.draw.circle(s, (255, 124, 112), (int(x + j * r.width * 0.17), y - 4), 5 if boss else 3)
    if boss:
        for j in range(5):
            p.draw.polygon(s, (87, 74, 91), [(r.left + j * r.width // 5, r.top + 12), (r.left + j * r.width // 5 + 8, r.top - 20), (r.left + (j + 1) * r.width // 5, r.top + 12)])
        p.draw.circle(s, c, (x, y + 15), 12)
        p.draw.circle(s, (255, 225, 220), (x, y + 15), 5)
# Illustrated assets are cached once, not loaded on every frame.
from pathlib import Path
ASSETS = Path(__file__).resolve().parents[1] / 'assets'
_cache = {}

def asset(name):
    """Carga y almacena recursos gráficos en caché."""
    if name not in _cache:
        _cache[name] = p.image.load(str(ASSETS / name)).convert_alpha()
    return _cache[name]

def background(z, seed=0):
    image = asset(f'background_{z}.png')
    h = H
    w = round(image.get_width() * h / image.get_height())
    image = p.transform.smoothscale(image, (w, h))
    s = p.Surface((W, H))
    offset = round((w - W) * (seed % 4 / 3))
    s.blit(image, (-offset, 0))
    shade = p.Surface((W, H), p.SRCALPHA)
    shade.fill((3, 8, 18, 55))
    s.blit(shade, (0, 0))
    return s

def platform(s, r, c):
    tile = asset('stone.png')
    old = s.get_clip()
    s.set_clip(r.clip(old))
    for y in range(r.top, r.bottom, 128):
        for x in range(r.left, r.right, 256):
            s.blit(tile, (x, y))
    s.set_clip(old)
    p.draw.line(s, (7, 13, 22), r.topleft, r.topright, 5)
    p.draw.line(s, mix((80, 103, 125), c, 0.35), (r.left, r.top + 2), (r.right, r.top + 2), 2)
    for x in range(r.left + 9, r.right - 8, 29):
        h = 4 + x * 13 % 12
        p.draw.polygon(s, mix((28, 48, 65), c, 0.55), [(x - 3, r.top), (x + 2, r.top - h), (x + 6, r.top)])

def spirit(s, x, y, t, facing, attack, hurt, aim='side', moving=False):
    frame = int(t * 18) % 24
    key = (frame, facing)
    name = f'spirit_{frame:02}.png'
    if key not in _cache:
        img = p.transform.smoothscale(asset(name), (39, 91))
        _cache[key] = p.transform.flip(img, facing < 0, False)
    img = _cache[key]
    bob = round(math.sin(t * 8) * (2 if moving else 1))
    s.blit(img, (int(x) - 19, int(y) + 31 - 91 + bob))
    if attack:
        angle = 0 if facing > 0 else math.pi
        if aim == 'up':
            angle = math.pi / 2
        elif aim == 'down':
            angle = -math.pi / 2
        r = p.Rect(int(x) - 53, int(y) - 43, 106, 96)
        p.draw.arc(s, (40, 150, 220), r, angle - 1.15, angle + 1.15, 11)
        p.draw.arc(s, (221, 255, 255), r, angle - 1.15, angle + 1.15, 3)
# State-based illustrated animation. All poses share a foot anchor.
COUNTS = {'idle': 6, 'run': 6, 'jump': 3, 'fall': 2, 'attack': 6, 'land': 2}

def pose(name, frame, facing, size):
    """Selecciona, escala y orienta un fotograma del personaje."""
    key = (name, frame, facing, size)
    if key not in _cache:
        img = asset(f'{name}_{frame}.png')
        img = p.transform.smoothscale(img, size)
        _cache[key] = p.transform.flip(img, facing < 0, False)
    return _cache[key]

def spirit(s, x, y, t, facing, attack, hurt, aim='side', moving=False, ground=True, vy=0, dash=0, land=0):
    state = 'idle' if attack else 'run' if dash else 'jump' if not ground and vy < 0 else 'fall' if not ground else 'land' if land else 'run' if moving else 'idle'
    n = COUNTS[state]
    frame = min(n - 1, int((12 - attack) * n / 12)) if attack else min(n - 1, int((8 - land) * n / 8)) if state == 'land' else 0 if state == 'jump' else 1 if state == 'fall' else int(t * (14 if moving else 8)) % n
    size = (92, 92) if state == 'attack' else (92, 92)
    img = pose('hero_' + state, frame, facing, size)
    feet = int(y) + 31
    # additive afterimages during dash, then the solid sprite
    if dash:
        for j in range(3, 0, -1):
            trail = img.copy()
            trail.set_alpha(35 + 10 * (3 - j))
            s.blit(trail, (int(x) - size[0] // 2 - facing * j * 16, feet - size[1] + 5))
    s.blit(img, (int(x) - size[0] // 2, feet - size[1] + 5))
    # animated flame motes, independent of pose changes
    for j in range(6):
        q = (t * 1.8 + j / 6) % 1
        px = x - facing * (8 + q * (22 if moving else 8)) + math.sin(t * 9 + j) * 4
        py = feet - 67 - q * 24
        p.draw.circle(s, (65, 190, 245), (int(px), int(py)), max(1, int(3 * (1 - q))))
    if False:
        progress = (12 - attack) / 12
        angle = (0 if facing > 0 else math.pi) if aim == 'side' else math.pi / 2 if aim == 'up' else -math.pi / 2
        fx = p.Surface((180, 180), p.SRCALPHA)
        cx = cy = 90
        # tapered crescent with a moving leading edge
        start = angle - 1.35 + progress * 0.7
        end = start + 1.9
        for j in range(3):
            rad = 65 - j * 5
            pts = []
            for k in range(33):
                u = k / 32
                a = start + (end - start) * u
                pts.append((cx + math.cos(a) * rad, cy - math.sin(a) * rad))
            for k in range(32, -1, -1):
                u = k / 32
                a = start + (end - start) * u
                rr = rad - (15 - j * 5) * math.sin(math.pi * u)
                pts.append((cx + math.cos(a) * rr, cy - math.sin(a) * rr))
            p.draw.polygon(fx, [(25, 125, 245, 100), (65, 210, 255, 180), (225, 255, 255, 245)][j], pts)
        s.blit(fx, (int(x) - 90, int(y) - 90))

def enemy(s, e, t, c):
    r = e['r']
    kind = e['kind']
    kind = kind if kind in ('fly', 'hunter', 'boss') else 'walk'
    n = 6 if kind == 'hunter' else 4
    frame = int(e['t'] / (5 if kind == 'fly' else 8)) % n
    facing = e.get('dir', 1)
    size = (160, 160) if kind == 'boss' else (80, 80) if kind == 'fly' else (78, 78)
    img = pose('enemy_' + kind, frame, facing, size)
    s.blit(img, (r.centerx - size[0] // 2, r.bottom - size[1] + 4))

# Painted terrain, cached by dimensions. Collision geometry remains unchanged.
def platform(s, r, c, z=0):
    key = ('terrain', z, r.width, r.height)
    if key not in _cache:
        if r.height >= 45:
            img = p.transform.smoothscale(asset(f'wall_{z}.png'), (r.width, r.height))
            offset = 0
        else:
            img = p.transform.smoothscale(asset(f'ledge_{z}.png'), (r.width, max(45, min(100, r.width // 3))))
            offset = round(img.get_height() * [0.36, 0.24, 0.14][z])
        _cache[key] = (img, offset)
    img, offset = _cache[key]
    s.blit(img, (r.x, r.y - offset))

def ambient(s, z, t):
    c = PALETTES[z]
    layer = p.Surface((W, H), p.SRCALPHA)
    for j in range(22):
        x = (j * 151 + math.sin(t * 0.28 + j) * 35 + t * (5 if z == 1 else 2)) % W
        y = (j * 83 - t * (12 if z == 2 else 4)) % H
        a = int(35 + 30 * (1 + math.sin(t * 2 + j)))
        p.draw.circle(layer, (*c, a // 4), (int(x), int(y)), 8 + j % 5)
        p.draw.circle(layer, (*c, a), (int(x), int(y)), 2 + j % 2)
        if z == 2:
            p.draw.line(layer, (*c, a), (x, y), (x - 4, y + 9), 2)
    if z == 0:
        for j in range(4):
            x = 110 + j * 237
            for k in range(7):
                y = (k * 67 + t * 100 + j * 17) % H
                p.draw.line(layer, (100, 190, 235, 35), (x, y), (x + 1, y + 23), 2)
    for j in range(3):
        x = int((t * 9 + j * 380) % (W + 400)) - 200
        y = 350 + j * 45
        p.draw.ellipse(layer, (*c, 9), (x, y, 400, 65))
    s.blit(layer, (0, 0))

def parry_fx(s, center, active, flash):
    fx = p.Surface((180, 180), p.SRCALPHA)
    r = 35 + int((20 - flash) * 2) if flash else 40
    p.draw.circle(fx, (65, 210, 255, 90), (90, 90), r, 8)
    p.draw.circle(fx, (225, 255, 255, 220), (90, 90), r, 2)
    if flash:
        for j in range(8):
            a = j * math.pi / 4
            p.draw.line(fx, (220, 250, 255, 180), (90 + math.cos(a) * r, 90 + math.sin(a) * r), (90 + math.cos(a) * (r + 12), 90 + math.sin(a) * (r + 12)), 2)
    s.blit(fx, (center[0] - 90, center[1] - 90))

# Preserve texture proportions: repeat masonry instead of stretching across rooms.
def platform(s, r, c, z=0):
    key = ('masonry11', z, r.width, r.height)
    if key not in _cache:
        img = p.Surface(r.size, p.SRCALPHA)
        img.fill((15, 20, 29))
        tile = asset(f'wall_{z}.png')
        tw = max(32, round(tile.get_width() * 72 / tile.get_height()))
        tile = p.transform.smoothscale(tile, (tw, 72))
        for yy in range(0, r.height, 72):
            for xx in range(0, r.width, tw):
                img.blit(tile, (xx, yy))
        p.draw.line(img, mix((65, 73, 83), c, 0.22), (0, 1), (r.width, 1), 3)
        p.draw.line(img, (8, 12, 20), (0, r.height - 1), (r.width, r.height - 1), 2)
        _cache[key] = img
    s.blit(_cache[key], r.topleft)

# Illustrated modular architecture. Walkable lip stays aligned with collision top.
def platform(s, r, c, z=0):
    key = ('gothic14', z, r.width, r.height)
    if key not in _cache:
        variant = 0 if r.width >= 260 else 1 if r.width >= 145 else 2
        source = asset(f'gothic_{z}_{variant}.png')
        # preserve aspect ratio and repeat large bridge spans rather than stretch stonework
        tw = min(r.width, 340)
        th = max(24, round(tw * source.get_height() / source.get_width()))
        tile = p.transform.smoothscale(source, (tw, th))
        offset = min(12, th // 8)
        img = p.Surface((r.width, max(r.height + offset, th)), p.SRCALPHA)
        for xx in range(0, r.width, tw):
            img.blit(tile, (xx, 0))
        _cache[key] = (img, offset)
    img, offset = _cache[key]
    s.blit(img, (r.x, r.y - offset))

def gothic_hud(s, hp, energy, c, opacity=230):
    gold = (174, 139, 86)
    pale = (239, 216, 171)
    panel = p.Surface((300, 91), p.SRCALPHA)
    p.draw.rect(panel, (9, 12, 23, 218), (5, 8, 285, 75), border_radius=12)
    p.draw.rect(panel, gold, (5, 8, 285, 75), 2, border_radius=12)
    for x in (8, 286):
        p.draw.polygon(panel, pale, [(x, 38), (x + 5, 45), (x, 52), (x - 5, 45)])
    portrait = p.transform.smoothscale(asset('hud_portrait.png'), (72, 72))
    panel.blit(portrait, (9, 10))
    for j in range(6):
        x = 94 + j * 31
        col = (224, 235, 249) if j < hp else (55, 58, 75)
        p.draw.polygon(panel, col, [(x, 18), (x + 10, 22), (x + 12, 33), (x, 44), (x - 12, 33), (x - 10, 22)])
        for d in (-4, 4):
            p.draw.ellipse(panel, (15, 22, 37), (x + d - 2, 27, 4, 7))
    p.draw.rect(panel, gold, (86, 53, 192, 15), 2, border_radius=5)
    p.draw.rect(panel, (18, 29, 45), (89, 56, 186, 9), border_radius=3)
    n = max(0, min(186, int(186 * energy / 9)))
    if n:
        p.draw.rect(panel, c, (89, 56, n, 9), border_radius=3)
        p.draw.line(panel, (200, 245, 255), (90, 57), (88 + n, 57), 2)
    panel = p.transform.smoothscale(panel, (190, 57))
    panel.set_alpha(opacity)
    s.blit(panel, (5, 3))

# Decorative masonry is a separate world-space layer, never a collision surface.
def decor(s, r, z):
    key = ('ornament16', z)
    if key not in _cache:
        source = asset(f'ornament_{z}.png')
        _cache[key] = p.transform.smoothscale(source, (48, 76))
    s.blit(_cache[key], (r.centerx - 24, r.y + 8))

# Shared sword geometry: the luminous blade and damage use the same rectangle.
def sword_hit(r, face, aim):
    """Calcula la geometría de impacto del ataque según orientación."""
    if aim == 'up':
        return p.Rect(r.centerx - 10, r.top - 56, 20, 62)
    if aim == 'down':
        return p.Rect(r.centerx - 10, r.bottom - 6, 20, 62)
    return p.Rect(r.right - 5 if face > 0 else r.left - 57, r.centery - 10, 62, 20)

def sword_draw(s, r, face, aim, attack):
    q = sword_hit(r, face, aim)
    fx = p.Surface(q.size, p.SRCALPHA)
    w, h = q.size
    pts = [(0, h // 2), (w - 1, 0), (w - 1, h - 1)] if face < 0 else [(0, 0), (w - 1, h // 2), (0, h - 1)]
    if aim == 'up':
        pts = [(0, h - 1), (w // 2, 0), (w - 1, h - 1)]
    if aim == 'down':
        pts = [(0, 0), (w // 2, h - 1), (w - 1, 0)]
    p.draw.polygon(fx, (38, 151, 235, 125), pts)
    p.draw.polygon(fx, (170, 235, 255), pts, 2)
    if aim == 'side':
        p.draw.line(fx, (245, 252, 255), (2, h // 2), (w - 3, h // 2), 3)
    else:
        p.draw.line(fx, (245, 252, 255), (w // 2, 2), (w // 2, h - 3), 3)
    s.blit(fx, q.topleft)

def shield(s, r, face, flash):
    x = r.centerx + face * 21
    y = r.centery
    pts = [(x - 13, y - 24), (x + 13, y - 24), (x + 16, y - 7), (x + 9, y + 15), (x, y + 25), (x - 9, y + 15), (x - 16, y - 7)]
    p.draw.polygon(s, (24, 38, 65), pts)
    p.draw.polygon(s, (220, 185, 115), pts, 3)
    p.draw.polygon(s, (74, 124, 166), [(x, y - 17), (x + 8, y), (x, y + 17), (x - 8, y)], 2)
    p.draw.circle(s, (225, 248, 255) if flash else (92, 202, 245), (x, y), 5)
    if flash:
        for j in range(7):
            a = j * math.pi / 3.5
            d = 30 + (20 - flash)
            p.draw.line(s, (245, 220, 155), (x + math.cos(a) * d, y + math.sin(a) * d), (x + math.cos(a) * (d + 8), y + math.sin(a) * (d + 8)), 2)

def doorway(s, x, y, z, side):
    key = ('door17', z, side)
    if key not in _cache:
        im = p.Surface((70, 90), p.SRCALPHA)
        p.draw.polygon(im, (8, 10, 20), [(5, 90), (5, 32), (35, 3), (65, 32), (65, 90)])
        p.draw.lines(im, (185, 145, 83), False, [(5, 90), (5, 32), (35, 3), (65, 32), (65, 90)], 3)
        for xx in (4, 59):
            p.draw.rect(im, (48, 46, 57), (xx, 32, 7, 58))
            p.draw.rect(im, (143, 112, 72), (xx, 32, 7, 58), 1)
        p.draw.polygon(im, PALETTES[z], [(35, 13), (40, 22), (35, 31), (30, 22)], 1)
        _cache[key] = im
    s.blit(_cache[key], (x, y - 90))

# XVIII: illustrated combat poses, with independent blade effect confined to damage area.
def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv):
    state = None
    frame = 0
    if parry or flash:
        state = 'parry'
        frame = max(2, min(4, 2 + (20 - flash) // 7)) if flash else max(0, min(1, (18 - parry) // 9))
    elif attack:
        state = aim
        frame = min(3, (12 - attack) // 3) if aim != 'side' else min(3, (12 - attack) // 3)
    elif dash:
        state = 'dash'
        frame = min(3, (10 - dash) // 3)
    elif inv > 60:
        state = 'hurt'
        frame = min(2, (75 - inv) // 5)
    elif ground and 0.8 < abs(vx) < 3.5:
        state = 'walk'
        frame = int(t * 10) % 5
    if state is None:
        spirit(s, r.centerx, r.y + 15, t, face, 0, inv, aim, abs(vx) > 1, ground, vy, dash, land)
        return
    key = ('combat18', state, frame, face)
    if key not in _cache:
        source = asset(f'combat_{state}_{frame}.png')
        h = 79
        w = round(source.get_width() * h / source.get_height())
        img = p.transform.smoothscale(source, (w, h))
        _cache[key] = p.transform.flip(img, face < 0, False)
    img = _cache[key]
    s.blit(img, (r.centerx - img.get_width() // 2, r.bottom - img.get_height() + 3))

def sword_draw(s, r, face, aim, attack):
    q = sword_hit(r, face, aim)
    frame = min(3, (12 - attack) // 3)
    key = ('blade18', frame, aim, face, q.size)
    if key not in _cache:
        img = asset(f'combat_fx_{frame}.png')
        if aim == 'up':
            img = p.transform.rotate(img, 90)
        elif aim == 'down':
            img = p.transform.rotate(img, -90)
        elif face < 0:
            img = p.transform.flip(img, True, False)
        _cache[key] = p.transform.smoothscale(img, q.size)
    s.blit(_cache[key], q.topleft)
# XIX: use the illustrated swing itself, not a second flattened effect.
ATTACK_DURATION = 18

def sword_hit(r, face, aim):
    """Calcula la geometría de impacto del ataque según orientación."""
    if aim == 'up':
        return p.Rect(r.centerx - 29, r.top - 59, 58, 65)
    if aim == 'down':
        return p.Rect(r.centerx - 25, r.bottom - 8, 50, 65)
    return p.Rect(r.right - 12 if face > 0 else r.left - 66, r.centery - 32, 78, 64)

def attack_active(attack, aim):
    """Determina si el ataque se encuentra en su intervalo activo."""
    return 3 <= attack <= (15 if aim == 'down' else 12)

def sword_draw(s, r, face, aim, attack):
    # sword and trail are baked into the animated pose
    pass

def doorway(s, x, y, z, side):
    key = ('door19', z)
    if key not in _cache:
        im = asset(f'door_{z}.png')
        _cache[key] = p.transform.smoothscale(im, (100, 110))
    s.blit(_cache[key], (x - 15, y - 110))
_old_combat_pose = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv):
    if not (attack or dash):
        return _old_combat_pose(s, r, t, face, 0, aim, parry, flash, vx, ground, vy, 0, land, inv)
    if attack:
        state = aim
        seq = [0, 1, 2, 3, 4, 5, 6, 7, 8] if aim == 'side' else [0, 1, 2, 3, 4]
        frame = seq[min(len(seq) - 1, (18 - attack) * len(seq) // 18)]
    else:
        state = 'dash'
        frame = min(3, (10 - dash) * 4 // 10)
    key = ('pose19', state, frame, face)
    if key not in _cache:
        src = asset(f'combat_{state}_{frame}.png')
        scale = 0.78
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        # anchor the body, not the full sword trail or dash afterimage
        anchor = round(im.get_width() * (0.32 if state == 'side' and 3 <= frame <= 7 else 0.72 if state == 'dash' and frame in (1, 2) else 0.58))
        if face < 0:
            im = p.transform.flip(im, True, False)
            anchor = im.get_width() - anchor
        _cache[key] = (im, anchor)
    im, anchor = _cache[key]
    bottom = r.bottom + 3
    if state == 'down' and frame in (1, 2, 3, 4):
        bottom += 35
    s.blit(im, (r.centerx - anchor, bottom - im.get_height()))
# XX: align visible masonry lip to the physics surface, not the foliage.
_LIPS = ((32, 31, 0), (21, 4, 2), (36, 34, 0))

def platform(s, r, c, z=0):
    key = ('gothic20', z, r.width, r.height)
    if key not in _cache:
        variant = 0 if r.width >= 260 else 1 if r.width >= 145 else 2
        source = asset(f'gothic_{z}_{variant}.png')
        tw = min(r.width, 340)
        th = max(24, round(tw * source.get_height() / source.get_width()))
        tile = p.transform.smoothscale(source, (tw, th))
        offset = round(_LIPS[z][variant] * th / source.get_height())
        img = p.Surface((r.width, max(r.height + offset, th)), p.SRCALPHA)
        for xx in range(0, r.width, tw):
            img.blit(tile, (xx, 0))
        _cache[key] = (img, offset)
    img, offset = _cache[key]
    s.blit(img, (r.x, r.y - offset))

def doorway(s, x, y, z, side):
    key = ('door20', z)
    if key not in _cache:
        src = asset(f'door_{z}.png')
        bounds = src.get_bounding_rect(min_alpha=180)
        src = src.subsurface(bounds).copy()
        _cache[key] = p.transform.smoothscale(src, (100, 110))
    s.blit(_cache[key], (x - 15, y - 108))
_pose19 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv):
    if not attack:
        _pose19(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv)
        return
    # Use a single downward thrust and recovery; impact art belongs to contact only.
    elapsed = max(0, 18 - attack)
    if aim == 'down':
        frame = 0 if elapsed < 3 else 1 if elapsed < 6 else 2 if elapsed < 13 else 1 if elapsed < 16 else 0
        # Hand-tuned body anchors in source pixels, independent of blade length.
        ax, ay = [(48, 78), (48, 76), (49, 76)][frame]
    elif aim == 'side':
        frame = min(8, elapsed // 2)
        ax, ay = [(58, 112), (59, 96), (61, 98), (59, 94), (62, 91), (62, 113), (60, 114), (62, 117), (56, 90)][frame]
    else:
        frame = min(4, elapsed * 5 // 18)
        ax = ay = None
    key = ('pose20', aim, frame, face)
    if key not in _cache:
        src = asset(f'combat_{aim}_{frame}.png')
        scale = 0.78
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        if ax is None:
            ax, ay = (src.get_width() * 0.55, src.get_height() - 3)
        x, y = (round(ax * scale), round(ay * scale))
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))

# XXI: opaque chroma-keyed body, one animated blade sweep in each direction.
def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv):
    if not attack:
        _pose19(s, r, t, face, 0, aim, parry, flash, vx, ground, vy, dash, land, inv)
        return
    elapsed = 18 - attack
    frame = 0 if elapsed < 4 else 1 if elapsed < 9 else 2 if elapsed < 14 else 0
    # use opaque green-screen character poses, without the baked horizontal trail
    key = ('opaque21', frame, face)
    if key not in _cache:
        src = asset(f'hero_idle_{frame}.png')
        im = p.transform.smoothscale(src, (92, 92))
        _cache[key] = p.transform.flip(im, face < 0, False)
    s.blit(_cache[key], (r.centerx - 46, r.bottom - 90))
    if attack_active(attack, aim):
        sword_draw(s, r, face, aim, attack)

def attack_active(attack, aim):
    """Determina si el ataque se encuentra en su intervalo activo."""
    return 4 <= attack <= 14

def sword_hit(r, face, aim):
    """Calcula la geometría de impacto del ataque según orientación."""
    if aim == 'up':
        return p.Rect(r.centerx - 35, r.top - 45, 70, 56)
    if aim == 'down':
        return p.Rect(r.centerx - 35, r.bottom - 10, 70, 56)
    return p.Rect(r.right - 12 if face > 0 else r.left - 66, r.centery - 32, 78, 64)

def sword_draw(s, r, face, aim, attack):
    if not attack_active(attack, aim):
        return
    q = sword_hit(r, face, aim)
    w, h = q.size
    fx = p.Surface(q.size, p.SRCALPHA)
    u = (14 - attack) / 10
    a = -1.1 + u * 2.2
    start = max(-1.2, a - 1.05)
    end = min(1.2, a + 0.18)
    # single curved luminous sweep, clipped to the damage rectangle
    for j, col in enumerate(((28, 110, 235, 100), (55, 195, 255, 210), (220, 252, 255, 255))):
        pts = []
        for k in range(25):
            v = k / 24
            ang = start + (end - start) * v
            pts.append((int((w - 2) * math.cos(ang)), int(h / 2 + math.sin(ang) * (h / 2 - 2))))
        for k in range(24, -1, -1):
            v = k / 24
            ang = start + (end - start) * v
            rad = w - 2 - (18 - j * 7) * math.sin(math.pi * v)
            pts.append((int(rad * math.cos(ang)), int(h / 2 + math.sin(ang) * (h / 2 - 2))))
        p.draw.polygon(fx, col, pts)
    if aim != 'side':
        fx = p.transform.smoothscale(p.transform.rotate(fx, 90 if aim == 'up' else -90), q.size)
    elif face < 0:
        fx = p.transform.flip(fx, True, False)
    s.blit(fx, q.topleft)

def pogo_relic(s, q, t, z):
    c = PALETTES[z]
    x, y = q.center
    p.draw.polygon(s, (25, 28, 45), [(q.left, y), (x, q.top), (q.right, y), (x, q.bottom)])
    p.draw.polygon(s, (211, 170, 98), [(q.left, y), (x, q.top), (q.right, y), (x, q.bottom)], 2)
    p.draw.polygon(s, c, [(x - 8, y), (x, y - 9), (x + 8, y), (x, y + 9)])
    for dx in (-15, 15):
        p.draw.line(s, (218, 231, 245), (x + dx, y - 5), (x + dx, y - 14), 2)
# XXII: original illustrated combat sequences, no detached slash overlay.
_pose21 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv):
    if not (attack or dash):
        return _pose21(s, r, t, face, 0, aim, parry, flash, vx, ground, vy, 0, land, inv)
    state = aim if attack else 'dash'
    seq = {'side': [0, 1, 2, 3, 4, 5, 1, 0], 'up': [0, 1, 2, 3, 4, 5, 1, 0], 'down': [0, 1, 2, 2, 3, 2, 1, 0], 'dash': [0, 1, 2, 3, 4, 5]}[state]
    frame = seq[min(len(seq) - 1, (18 - attack if attack else 10 - dash) * len(seq) // (18 if attack else 10))]
    key = ('pose22', state, frame, face)
    if key not in _cache:
        src = asset(f'new22_{state}_{frame}.png')
        im = p.transform.smoothscale(src, (112, 112))
        # anchors measured relative to the body, not the blade or trail
        anchors = {'side': [(0.52, 0.94), (0.52, 0.94), (0.5, 0.94), (0.5, 0.94), (0.5, 0.94), (0.5, 0.94)], 'up': [(0.52, 0.94), (0.52, 0.94), (0.51, 0.94), (0.51, 0.94), (0.51, 0.94), (0.52, 0.94)], 'down': [(0.52, 0.94), (0.52, 0.83), (0.53, 0.7), (0.53, 0.7), (0.53, 0.7), (0.53, 0.7)], 'dash': [(0.53, 0.86), (0.53, 0.86), (0.6, 0.85), (0.65, 0.85), (0.65, 0.85), (0.6, 0.85)]}
        ax, ay = anchors[state][frame]
        x = round(ax * 112)
        y = round(ay * 112)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = 112 - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))

def pogo_relic(s, q, t, z):
    key = ('relic22', z)
    if key not in _cache:
        src = asset(f'new22_relic_{z * 2}.png')
        src = src.subsurface(src.get_bounding_rect(min_alpha=180)).copy()
        _cache[key] = p.transform.smoothscale(src, (42, 58))
    im = _cache[key]
    s.blit(im, im.get_rect(center=q.center))
# XXIII: illustrated attacks and second jump, with fixed body anchors.
_pose22 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if not (attack or dash or double) or parry or flash:
        return _pose22(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv)
    state = aim if attack else 'dash' if dash else 'double'
    seq = {'side': [0, 1, 2, 3, 4, 4, 5, 6], 'up': [0, 1, 2, 3, 4, 4, 5], 'down': [0, 1, 2, 2, 3, 4, 5], 'dash': [0, 1, 2, 3, 4, 5], 'double': [0, 1, 2, 3, 4]}[state]
    duration = 18 if attack or state == 'double' else 10
    remaining = attack if attack else dash if dash else double
    frame = seq[min(len(seq) - 1, max(0, (duration - remaining) * len(seq) // duration))]
    key = ('pose23', state, frame, face)
    if key not in _cache:
        src = asset(f'new23_{state}_{frame}.png')
        scale = 0.52
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        anchors = {'side': [(0.55, 0.95), (0.55, 0.95), (0.55, 0.95), (0.65, 0.95), (0.4, 0.95), (0.55, 0.95), (0.55, 0.95)], 'up': [(0.55, 0.95), (0.55, 0.95), (0.55, 0.95), (0.55, 0.95), (0.55, 0.95), (0.55, 0.95)], 'down': [(0.55, 0.85), (0.55, 0.75), (0.4, 0.68), (0.45, 0.68), (0.55, 0.9), (0.55, 0.9)], 'dash': [(0.55, 0.95), (0.65, 0.95), (0.65, 0.95), (0.7, 0.95), (0.55, 0.95), (0.55, 0.95)], 'double': [(0.5, 0.92), (0.5, 0.9), (0.5, 0.65), (0.5, 0.65), (0.5, 0.9)]}
        ax, ay = anchors[state][frame]
        x = round(ax * im.get_width())
        y = round(ay * im.get_height())
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXV: chroma-keyed full-colour sprites, fixed cell scale and body anchors.
_pose24 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if parry or flash or dash or (not (attack or double)):
        return _pose24(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    state = aim if attack else 'double'
    remaining = attack if attack else double
    frame = min(5, max(0, (18 - remaining) // 3))
    key = ('pose25', state, frame, face)
    if key not in _cache:
        src = asset(f'new25_{state}_{frame}.png')
        # Keep identical scale across directions; anchor the torso rather than the arc.
        anchors = {'side': [(145, 216), (146, 216), (147, 216), (143, 216), (143, 216), (145, 216)], 'up': [(145, 218), (145, 218), (145, 220), (145, 220), (145, 220), (145, 222)], 'down': [(140, 214), (145, 210), (145, 175), (145, 175), (145, 175), (145, 185)], 'double': [(145, 222), (145, 222), (145, 220), (145, 220), (145, 220), (145, 220)]}
        ax, ay = anchors[state][frame]
        scale = 0.43
        im = p.transform.smoothscale(src, (110, 110))
        x = round(ax * scale)
        y = round(ay * scale)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = 110 - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXVI: luminous illustrated attacks and dash; double jump unchanged.
_pose25 = combat_pose
_ANCHOR26 = {'side': [(82, 179), (103, 179), (103, 179), (118, 179), (118, 179), (82, 179)], 'up': [(77, 192), (72, 192), (72, 192), (67, 192), (62, 192), (82, 192)], 'down': [(70, 144), (72, 128), (82, 110), (92, 144), (67, 144), (67, 144)], 'dash': [(67, 141), (87, 141), (92, 141), (159, 141), (82, 141), (82, 141)]}

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if parry or flash or (not (attack or dash)):
        return _pose25(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    state = aim if attack else 'dash'
    duration = 18 if attack else 10
    remaining = attack if attack else dash
    frame = min(5, max(0, (duration - remaining) * 6 // duration))
    key = ('pose26', state, frame, face)
    if key not in _cache:
        src = asset(f'new26_{state}_{frame}.png')
        scale = 0.58 if state == 'dash' else 0.57
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        ax, ay = _ANCHOR26[state][frame]
        x = round(ax * scale)
        y = round(ay * scale)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXVII: icy illustrated combat; retain the original double jump.
_pose26 = combat_pose
_ANCHOR27 = {'side': [(90, 158), (103, 158), (105, 158), (100, 158), (112, 158), (101, 158)], 'up': [(92, 162), (82, 162), (82, 162), (77, 162), (92, 162), (82, 162)], 'down': [(82, 138), (83, 130), (72, 111), (85, 140), (81, 138), (84, 138)], 'dash': [(83, 134), (124, 133), (134, 132), (157, 130), (103, 136), (98, 136)]}

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if parry or flash or (not (attack or dash)):
        return _pose26(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    state = aim if attack else 'dash'
    duration = 18 if attack else 10
    remaining = attack if attack else dash
    frame = min(5, max(0, (duration - remaining) * 6 // duration))
    key = ('pose27', state, frame, face)
    if key not in _cache:
        src = asset(f'new27_{state}_{frame}.png')
        scale = 0.56
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        ax, ay = _ANCHOR27[state][frame]
        x = round(ax * scale)
        y = round(ay * scale)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXVIII: unified white crescent attacks; preserve dash and double jump.
_pose27 = combat_pose
_ANCHOR28 = {'side': [(170, 242), (175, 242), (175, 242), (170, 242), (170, 242), (170, 242)], 'up': [(170, 242), (170, 242), (170, 242), (170, 242), (170, 242), (170, 242)], 'down': [(170, 225), (170, 210), (170, 190), (170, 190), (170, 190), (170, 190)]}

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if not attack or parry or flash:
        return _pose27(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    frame = min(5, max(0, (18 - attack) // 3))
    key = ('pose28', aim, frame, face)
    if key not in _cache:
        src = asset(f'new28_{aim}_{frame}.png')
        scale = 0.4
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        ax, ay = _ANCHOR28[aim][frame]
        x = round(ax * scale)
        y = round(ay * scale)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXIX: polished illustrated combat; original double jump retained.
_pose28 = combat_pose
_ANCHOR29 = {'side': [(146, 158), (175, 158), (164, 158), (164, 158), (154, 158), (133, 158)], 'up': [(146, 157), (164, 157), (164, 157), (154, 157), (139, 157), (133, 157)], 'down': [(146, 144), (164, 123), (164, 113), (154, 108), (139, 108), (133, 144)], 'dash': [(82, 144), (103, 144), (103, 144), (103, 144), (108, 144), (77, 144)]}

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if parry or flash or (not (attack or dash)):
        return _pose28(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    state = aim if attack else 'dash'
    duration = 18 if attack else 10
    frame = min(5, max(0, (duration - (attack if attack else dash)) * 6 // duration))
    key = ('pose30', state, frame, face)
    if key not in _cache:
        src = asset(f'new30_{state}_{frame}.png')
        scale = 0.49 if state != 'dash' else 0.62
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        ax, ay = [(87, 107), (154, 107), (183, 107), (167, 107), (194, 107), (197, 107)][frame] if state == 'dash' else _ANCHOR29[state][frame]
        x = round(ax * scale)
        y = round(ay * scale)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXXI: directional aerial arcs, padded transparent sprites.
_pose30 = combat_pose
_ANCHOR31 = {'up': [(111, 165), (137, 165), (127, 163), (132, 163), (168, 161), (127, 165)], 'down': [(111, 161), (137, 161), (127, 128), (132, 140), (168, 140), (127, 161)]}

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if not attack or aim not in ('up', 'down') or parry or flash:
        return _pose30(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    frame = min(5, max(0, (18 - attack) // 3))
    key = ('pose31', aim, frame, face)
    if key not in _cache:
        src = asset(f'new31_{aim}_{frame}.png')
        scale = 0.58
        im = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        ax, ay = _ANCHOR31[aim][frame]
        x = round(ax * scale)
        y = round(ay * scale)
        if face < 0:
            im = p.transform.flip(im, True, False)
            x = im.get_width() - x
        _cache[key] = (im, x, y)
    im, x, y = _cache[key]
    s.blit(im, (r.centerx - x, r.bottom - y + 2))
# XXXII: separate vertical energy layer, independent of body bounds.
_pose31 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if not attack or aim not in ('up', 'down') or parry or flash:
        return _pose31(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    frame = min(5, max(0, (18 - attack) // 3))
    key = ('pose32', aim, frame, face)
    if key not in _cache:
        src = asset(f'new32_{aim}_{frame}.png')
        scale = 0.64
        body = p.transform.smoothscale(src, (round(src.get_width() * scale), round(src.get_height() * scale)))
        if face < 0:
            body = p.transform.flip(body, True, False)
        fx = asset(f'new32_fx_{aim}_{frame}.png')
        fx = p.transform.smoothscale(fx, (92, 68))
        if face < 0:
            fx = p.transform.flip(fx, True, False)
        fx.set_alpha([0, 0, 95, 220, 255, 0][frame])
        _cache[key] = (body, fx)
    body, fx = _cache[key]
    # Center the crescent on the vertical axis; never clip to the collision rectangle.
    if frame in (2, 3, 4):
        s.blit(fx, (r.centerx - fx.get_width() // 2, r.top - fx.get_height() + 10 if aim == 'up' else r.bottom - 8))
    s.blit(body, (r.centerx - body.get_width() // 2 + face * 7, r.bottom - body.get_height() + 2))
# XXXIII: complete illustrated vertical strikes; one layer, fixed body anchor.
_pose33_previous = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if not attack or aim not in ('up', 'down') or parry or flash:
        return _pose33_previous(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    frame = min(5, max(0, (18 - attack) // 3))
    key = ('pose33', aim, frame, face)
    if key not in _cache:
        src = asset(f'new33_{aim}_{frame}.png')
        im = p.transform.smoothscale(src, (260, 234))
        if face < 0:
            im = p.transform.flip(im, True, False)
        _cache[key] = im
    s.blit(_cache[key], (r.centerx - 130, r.bottom - 143 + 2))
# XXXIV: unlabelled source, generous transparent canvas, no clipping to hitbox.
_pose34_previous = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if not attack or aim not in ('up', 'down') or parry or flash:
        return _pose34_previous(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
    frame = min(5, max(0, (18 - attack) // 3))
    key = ('pose34', aim, frame, face)
    if key not in _cache:
        im = p.transform.smoothscale(asset(f'new34_{aim}_{frame}.png'), (260, 260))
        if face < 0:
            im = p.transform.flip(im, True, False)
        _cache[key] = im
    s.blit(_cache[key], (r.centerx - 130, r.bottom - 140 + 2))
_sword_hit34_previous = sword_hit

def sword_hit(r, face, aim):
    """Calcula la geometría de impacto del ataque según orientación."""
    if aim == 'up':
        return p.Rect(r.centerx - 43, r.top - 62, 86, 73)
    if aim == 'down':
        return p.Rect(r.centerx - 43, r.bottom - 10, 86, 72)
    return _sword_hit34_previous(r, face, aim)
_pose49 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if dash and (not (attack or parry or flash)):
        f = max(0, min(5, (12 - dash) // 2))
        fx = pose('dash_wings50', f, face, (120, 90))
        s.blit(fx, (r.centerx - 105 if face > 0 else r.centerx - 15, r.centery - 45))
        return _pose49(s, r, t, face, 0, aim, 0, 0, vx, ground, vy, max(1, min(10, round(dash * 10 / 12))), land, inv, 0)
    return _pose49(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)

# LVI: continuous masonry lip for the starting hall; no repeated leafy end caps.
def umbral_floor(s, r, z=0):
    key = ('umbral_floor58', z, r.width, r.height)
    if key not in _cache:
        source = asset(f'gothic_{z}_0.png')
        tile = p.transform.smoothscale(source, (340, 128))
        middle = tile.subsurface(p.Rect(104, 0, 188, 128)).copy()
        img = p.Surface((r.width, 128), p.SRCALPHA)
        img.blit(tile, (0, 0))
        for x in range(104, r.width, 188):
            img.blit(middle, (x, 0))
        # Fill the continuous top masonry course from an opaque interior sample.
        lip = tile.subsurface(p.Rect(110, 23, 180, 12)).copy()
        for x in range(104, r.width, 180):
            img.blit(lip, (x, 23))
        _cache[key] = img
    s.blit(_cache[key], (r.x, r.y - 21))

# LIX: continuous stone course, using the same bridge artwork for every ground span.
def masonry_floor(s, r, z):
    key = ('masonry59', z, r.width, r.height)
    if key not in _cache:
        src = asset(f'gothic_{z}_0.png')
        # Crop the transparent end caps out of the repeatable architectural module.
        sw, sh = src.get_size()
        left = round(sw * 0.38)
        right = round(sw * 0.85)
        lip = (33, 21, 39)[z]
        module = src.subsurface(p.Rect(left, lip, right - left, sh - lip)).copy()
        scale = 0.85
        mw = max(1, round(module.get_width() * scale))
        mh = round(module.get_height() * scale)
        tile = p.transform.smoothscale(module, (mw, mh))
        img = p.Surface((r.width, max(mh, r.height)), p.SRCALPHA)
        for x in range(0, r.width, mw):
            img.blit(tile, (x, 0))
        # Preserve decorative foliage above the stone, but never interrupt its lip.
        cap = p.transform.smoothscale(src, (round(sw * scale), round(sh * scale)))
        off = round(lip * scale)
        if off:
            top = p.Surface((r.width, off), p.SRCALPHA)
            for x in range(0, r.width, max(1, cap.get_width())):
                top.blit(cap.subsurface(p.Rect(0, 0, cap.get_width(), off)), (x, 0))
            combined = p.Surface((r.width, img.get_height() + off), p.SRCALPHA)
            combined.blit(top, (0, 0))
            combined.blit(img, (0, off))
            img = combined
        _cache[key] = (img, off)
    img, off = _cache[key]
    s.blit(img, (r.x, r.y - off))
# LXI: bounds measured from the visible vertical attack frames.
_hit60 = sword_hit

def sword_hit(r, face, aim, attack=9):
    """Calcula la geometría de impacto del ataque según orientación."""
    if aim not in ('up', 'down'):
        return _hit60(r, face, aim)
    f = min(5, max(0, (18 - attack) // 3))
    bounds = {'up': [(72, 64, 184, 143), (72, 64, 177, 143), (63, 49, 185, 144), (58, 36, 196, 146), (52, 19, 218, 149), (55, 22, 200, 157)], 'down': [(72, 69, 175, 152), (73, 72, 178, 151), (65, 82, 186, 185), (55, 67, 197, 180), (59, 69, 207, 189), (67, 69, 162, 185)]}
    x, y, X, Y = bounds[aim][f]
    if face < 0:
        x, X = (260 - X, 260 - x)
    if aim == 'up':
        Y = min(Y, 92)
    else:
        y = max(y, 138)
    return p.Rect(r.centerx - 130 + x, r.bottom - 138 + y, X - x, max(1, Y - y))

# LXXIX: independent VFX, fixed source canvas, no body cutout.
def heal_pose(s, r, face, ticks):
    frame = min(7, max(0, (48 - ticks) * 8 // 48))
    fx = pose('heal79_fx', frame, 1, (120, 120))
    s.blit(fx, (r.centerx - 60 + 8, r.bottom - 93))
_pose76 = combat_pose

def combat_pose(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double=0):
    if dash:
        frame = min(7, max(0, (12 - dash) * 8 // 12))
        fx = pose('dash79_fx', frame, face, (210, 155))
        anchor = round(210 * 0.8) if face > 0 else round(210 * 0.2)
        s.blit(fx, (r.centerx - anchor, r.bottom - 110))
        return _pose76(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, 0, land, inv, 0)
    return _pose76(s, r, t, face, attack, aim, parry, flash, vx, ground, vy, dash, land, inv, double)
