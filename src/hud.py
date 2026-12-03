"""Native-resolution illustrated charcoal, gold and silver HUD."""
import pygame as p
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LIGHT = (255, 239, 207)

class HUD:
    """Gestiona recursos, fuentes y dibujo de indicadores."""

    def __init__(self, scale):
        self.k = scale
        self.fonts = {}
        self.cache = {}
        self.assets = {n: p.image.load(str(ROOT / ('assets/hud117_bar.png' if n == 'bossbar' else f'assets/hud119_{n}.png'))).convert_alpha() for n in ('player', 'life', 'empty', 'energy', 'room', 'map', 'notice', 'bossbar')}

    def xy(self, x, y):
        return (round(x * self.k), round(y * self.k))

    def font(self, n):
        if n not in self.fonts:
            self.fonts[n] = p.font.SysFont('Liberation Serif,Times New Roman,serif', max(1, round(n * self.k)))
        return self.fonts[n]

    def text(self, s, t, x, y, n=16, c=LIGHT):
        a = self.font(n).render(t, True, c)
        q = a.get_rect(center=self.xy(x, y))
        s.blit(self.font(n).render(t, True, (5, 5, 8)), q.move(1, 1))
        s.blit(a, q)

    def sprite(self, n, w, h):
        key = (n, w, h)
        if key not in self.cache:
            self.cache[key] = p.transform.smoothscale(self.assets[n], self.xy(w, h))
        return self.cache[key]

    def draw(self, s, g):
        """Representa el estado del jugador en la interfaz."""
        x, y, w, h = (7, 4, 220, 112)
        s.blit(self.sprite('player', w, h), self.xy(x, y))
        for j in range(6):
            s.blit(self.sprite('life' if j < g.hp else 'empty', 15, 21), self.xy(x + 90 + j * 17.2, y + 24))
        energy = self.sprite('energy', 110, 7)
        width = round(energy.get_width() * max(0, min(1, g.energy / 9)))
        if width:
            s.blit(energy, self.xy(x + 87, y + 55), (0, 0, width, energy.get_height()))
        name = 'Tutorial' if g.i == 19 else g.room['name']
        w = max(150, round(self.font(16).size(name)[0] / self.k / 0.59) + 8)
        s.blit(self.sprite('room', w, 68), self.xy((960 - w) / 2, 3))
        self.text(s, name, 480, 35, 16)
        key = p.key.name(g.bindings['map']).upper()
        mw = max(126, round(self.font(13).size(key)[0] / self.k / 0.25) + 12)
        x = 952 - mw
        s.blit(self.sprite('map', mw, 68), self.xy(x, 3))
        self.text(s, key, x + mw * 0.3, 35, 13)
        self.text(s, 'Mapa', x + mw * 0.73, 35, 15)
        if g.notice_time and g.notice not in (g.room['name'], name):
            msg = g.notice
            if msg.startswith('Puerta cerrada'):
                detail = msg.partition('·')[2].strip() or 'Derrota a los enemigos restantes'
                w = max(300, round(self.font(15).size(detail)[0] / self.k / 0.65) + 10)
                s.blit(self.sprite('notice', w, 105), self.xy((960 - w) / 2, 76))
                self.text(s, 'Puerta cerrada', 480, 123, 18)
                self.text(s, detail, 480, 145, 15)
            else:
                w = max(150, round(self.font(15).size(msg)[0] / self.k / 0.59) + 8)
                s.blit(self.sprite('room', w, 68), self.xy((960 - w) / 2, 75))
                self.text(s, msg, 480, 107, 15)
        boss = next((e for e in g.enemies if e['kind'] == 'boss'), None)
        if boss is not None:
            from .bosses import NAMES
            self.boss_display(s, g, boss, NAMES[g.z])

    def boss_display(self, s, g, boss, name):
        """Representa la salud y el nombre del jefe."""
        z = g.z
        # Illustrated layers share the same dimensions; only the energy is clipped.
        for kind in ('base', 'fill', 'intro'):
            key = f'boss153_{kind}_{z}'
            if key not in self.assets:
                self.assets[key] = p.image.load(str(ROOT / f'assets/{key}.png')).convert_alpha()
        if g.boss_intro <= 0:
            key = f'boss153_base_{z}'
            original = self.assets[key]
            w = 470
            h = round(w * original.get_height() / original.get_width())
            base = self.sprite(key, w, h)
            fill = self.sprite(f'boss153_fill_{z}', w, h)
            x = round((s.get_width() - base.get_width()) / 2)
            y = s.get_height() - base.get_bounding_rect(min_alpha=24).bottom
            s.blit(base, (x, y))
            bounds = fill.get_bounding_rect()
            ratio = max(0, min(1, boss['hp'] / boss['maxhp']))
            width = round(bounds.width * ratio)
            if width:
                s.blit(fill, (x + bounds.x, y + bounds.y), (bounds.x, bounds.y, width, bounds.height))
            return
        t = 3 - g.boss_intro
        alpha = round(255 * min(1, t / 0.38, g.boss_intro / 0.55))
        layer = p.Surface(s.get_size(), p.SRCALPHA)
        layer.fill((5, 3, 12, 65))
        key = f'boss153_intro_{z}'
        original = self.assets[key]
        w = 560
        h = round(w * original.get_height() / original.get_width())
        layer.blit(self.sprite(key, w, h), self.xy((960 - w) / 2, (540 - h) / 2))
        layer.set_alpha(alpha)
        s.blit(layer, (0, 0))
