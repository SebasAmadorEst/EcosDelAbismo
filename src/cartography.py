"""Representación del mapa, recorrido de habitaciones, posición actual y porcentaje explorado."""
import pygame as p
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def draw(g):
    """Escala el mapa ilustrado, marca la habitación actual y calcula el progreso de exploración."""
    w, h = g.window.get_size()
    scale = min(w / 960, h / 540)
    size = (max(1, round(960 * scale)), max(1, round(540 * scale)))
    if getattr(g, 'map_canvas', None) is None or g.map_canvas.get_size() != size:
        g.map_canvas = p.Surface(size).convert()
    s = g.map_canvas
    W, H = s.get_size()
    sx = W / 1647
    sy = H / 928
    if getattr(g, 'map138_size', None) != (W, H):
        g.map138_size = (W, H)
        g.map138_bg = p.transform.smoothscale(p.image.load(str(ROOT / 'assets/map138.png')).convert(), (W, H))
        g.map142_boss_marker = p.image.load(str(ROOT / 'assets/map142_boss_marker.png')).convert_alpha()
        g.map140_marker = p.image.load(str(ROOT / 'assets/map140_marker.png')).convert_alpha()
        g.map138_fonts = [p.font.SysFont('serif', max(12, round(n * sy)), bold=b) for n, b in [(37, True), (27, False)]]
    s.blit(g.map138_bg, (0, 0))

    def pos(x, y):
        return (round(x * sx), round(y * sy))

    def rect(x, y, w, h):
        return p.Rect(*pos(x, y), max(1, round(w * sx)), max(1, round(h * sy)))

    def label(t, x, y, font, maxw):
        a = font.render(t, True, (255, 235, 180))
        limit = round(maxw * sx)
        if a.get_width() > limit:
            a = p.transform.smoothscale(a, (limit, max(1, round(a.get_height() * limit / a.get_width()))))
        s.blit(a, a.get_rect(center=pos(x, y)))
    rooms = {r['id']: r for r in g.rooms}
    order = []
    i = 19
    while i in rooms and i not in order:
        order.append(i)
        i = rooms[i]['exits'].get('right')
    n = len(order)
    xs = [107, 182, 258, 333, 408, 483, 558, 634, 709, 785, 861, 936, 1013, 1089, 1165, 1241, 1317, 1393, 1469, 1545]
    for j, i in enumerate(order[:20]):
        x = xs[j]
        big = j in (6, 11, 19)
        w = 62 if big else 52
        h = 62 if big else 36
        if i not in g.visited and i != g.i:
            r = rect(x - w / 2, 578 - h / 2, w, h)
            shade = p.Surface(r.size, p.SRCALPHA)
            if big:
                a, b = r.size
                p.draw.polygon(shade, (8, 10, 23, 145), [(a // 2, 0), (a - 1, b // 2), (a // 2, b - 1), (0, b // 2)])
            else:
                shade.fill((8, 10, 23, 145))
            s.blit(shade, r)
        if i == g.i:
            marker = p.transform.smoothscale(g.map142_boss_marker if big else g.map140_marker, (max(1, round((76 if big else 56) * sx)), max(1, round((43 if big else 28) * sy))))
            s.blit(marker, marker.get_rect(midbottom=pos(x, 578 - h / 2 - (-8 if big else 3))))
    count = sum((i in g.visited for i in order))
    ratio = count / max(1, n)
    label('Tutorial' if g.i == 19 else g.room['name'], 552, 770, g.map138_fonts[0], 440)
    label(f'{count} / {n}  ({round(100 * ratio)} %)', 1149, 758, g.map138_fonts[1], 330)
    p.draw.rect(s, (63, 57, 68), rect(992, 783, 315, 11), border_radius=max(1, round(5 * sy)))
    if count:
        p.draw.rect(s, (241, 193, 90), rect(992, 783, 315 * ratio, 11), border_radius=max(1, round(5 * sy)))
