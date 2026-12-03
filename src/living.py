"""Layered atmosphere, independent of physics and collision geometry."""
import math, random
import pygame as p
from .art import W, H, PALETTES

class Living:
    """Agrupa recursos y efectos atmosféricos de una habitación."""

    def __init__(self, z, room, bg):
        self.z = z
        self.c = PALETTES[z]
        self.bg = bg
        rng = random.Random(room * 731 + 5)
        self.motes = [(rng.randrange(W), rng.randrange(H), rng.uniform(0.5, 1.8), rng.random() * 6.28) for _ in range(65)]
        self.fog = p.Surface((360, 90), p.SRCALPHA)
        for i in range(18, 0, -1):
            p.draw.ellipse(self.fog, (*self.c, 3), (i * 5, i * 2, 360 - i * 10, 90 - i * 4))
        self.glow = p.Surface((160, 160), p.SRCALPHA)
        for r in range(78, 0, -4):
            p.draw.circle(self.glow, (*self.c, int(28 * (1 - r / 80) ** 2)), (80, 80), r)
        self.vines = [(rng.randrange(W), rng.randrange(45, 125), rng.random() * 6) for _ in range(8)]

    def back(self, s, t, x):
        """Dibuja el fondo y las capas ambientales."""
        s.blit(self.bg, (0, 0))
        layer = p.Surface((W, H), p.SRCALPHA)
        for j in range(3):
            a = int((j * 370 + t * (10 + j * 4)) % (W + 360)) - 360
            s.blit(self.fog, (a, 285 + j * 52))
        for j in range(4):
            x0 = 100 + j * 250
            y = 100 + int(math.sin(t * 0.7 + j) * 30)
            self.glow.set_alpha(int(110 + 70 * math.sin(t * 1.3 + j)))
            s.blit(self.glow, (x0 - 80, y - 80))
        for x0, y0, v, phase in self.motes:
            xx = (x0 + t * (8 if self.z == 2 else 3) * v + math.sin(t * 0.8 + phase) * 18) % W
            yy = (y0 - t * (20 if self.z == 2 else 7) * v) % H
            alpha = int(85 + 65 * math.sin(t * 2 + phase))
            p.draw.circle(layer, (*self.c, alpha), (int(xx), int(yy)), max(1, int(v * 2)))
            if self.z == 2:
                p.draw.line(layer, (*self.c, alpha // 2), (xx, yy), (xx - 3, yy + 12), 1)
        if self.z == 0:
            for j in range(3):
                x0 = 150 + j * 320
                for k in range(15):
                    yy = (k * 37 + t * 130) % H
                    p.draw.line(layer, (130, 210, 245, 48), (x0 + math.sin(yy * 0.03 + t) * 5, yy), (x0, yy + 25), 2)
        if self.z == 1:
            for j in range(5):
                xx = 100 + j * 190
                p.draw.polygon(layer, (*self.c, 12 + int(7 * math.sin(t + j))), [(xx, 0), (xx + 25, 0), (xx + 150, 470), (xx - 45, 470)])
        s.blit(layer, (0, 0))

    def foreground(self, s, t, x):
        """Dibuja la vegetación decorativa en primer plano."""
        layer = p.Surface((W, H), p.SRCALPHA)
        for x0, length, phase in self.vines:
            xx = x0 - (x - W / 2) * 0.08
            pts = [(xx + math.sin(t * 1.5 + phase + k * 0.35) * k * 0.9, k * length / 12) for k in range(13)]
            p.draw.lines(layer, (9, 15, 26, 210), False, pts, 4)
            for k in range(3, 12, 2):
                a, b = pts[k]
                d = (-1) ** (k // 2)
                p.draw.polygon(layer, (18, 28, 42, 205), [(a, b), (a + d * 12, b - 8), (a + d * 19, b - 3), (a + d * 6, b + 5)])
        s.blit(layer, (0, 0))
