"""Banda sonora única, continua y sin efectos de sonido."""
import pygame as p

class Music:
    """Gestiona la pista musical y tolera la falta de un dispositivo de audio."""

    def __init__(self, folder):
        self.folder = folder
        self.volume = 0.8
        self.current = None
        self.gain = 0.0
        self.last = p.time.get_ticks()
        self.available = bool(p.mixer.get_init())

    def update(self, g):
        """Inicia la reproducción continua y aproxima gradualmente la ganancia al volumen elegido."""
        if not self.available:
            return
        now = p.time.get_ticks()
        dt = min(0.1, max(0, (now - self.last) / 1000))
        self.last = now
        target = self.volume * 0.65
        try:
            if self.current is None:
                p.mixer.music.load(str(self.folder / 'The_Edge.ogg'))
                p.mixer.music.set_volume(0)
                p.mixer.music.play(-1)
                self.current = 'The Edge'
            self.gain += max(-dt * 0.8, min(dt * 0.8, target - self.gain))
            p.mixer.music.set_volume(min(self.gain, target))
        except (p.error, OSError):
            self.available = False
