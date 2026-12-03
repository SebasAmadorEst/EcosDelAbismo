"""Colisiones AABB y algoritmos manuales de rasterización: Bresenham, DDA y punto medio."""

def overlap(a, b):
    """Comprueba la superposición estricta de dos cajas alineadas a los ejes (AABB)."""
    return a.left < b.right and a.right > b.left and (a.top < b.bottom) and (a.bottom > b.top)

def line(surface, a, b, color):
    """Rasteriza una línea con Bresenham mediante error entero y escritura directa de píxeles."""
    x, y = map(int, a)
    X, Y = map(int, b)
    dx = abs(X - x)
    dy = -abs(Y - y)
    sx = 1 if x < X else -1
    sy = 1 if y < Y else -1
    err = dx + dy
    while True:
        if 0 <= x < surface.get_width() and 0 <= y < surface.get_height():
            surface.set_at((x, y), color)
        if (x, y) == (X, Y):
            break
        e = 2 * err
        if e >= dy:
            err += dy
            x += sx
        if e <= dx:
            err += dx
            y += sy

# Rasterización manual: franjas horizontales con el grosor de la interfaz.
def raster_rule(surface, a, b, color, width=1, algorithm=line):
    """Dibuja franjas paralelas para obtener el grosor solicitado en separadores horizontales."""
    for offset in range(-((width - 1) // 2), width // 2 + 1):
        algorithm(surface, (a[0], a[1] + offset), (b[0], b[1] + offset), color)

def dda_line(surface, a, b, color):
    """DDA: incrementos uniformes y redondeo a coordenadas de píxel."""
    x, y = map(int, a)
    X, Y = map(int, b)
    steps = max(abs(X - x), abs(Y - y))
    for i in range(steps + 1):
        px = round(x + (X - x) * i / steps) if steps else x
        py = round(y + (Y - y) * i / steps) if steps else y
        if 0 <= px < surface.get_width() and 0 <= py < surface.get_height():
            surface.set_at((px, py), color)

def midpoint_circle(surface, center, radius, color):
    """Disco relleno mediante punto medio, simetría y franjas rasterizadas."""
    cx, cy = map(int, center)
    radius = max(0, int(radius))
    x, y, decision = (0, radius, 1 - radius)
    spans = {}
    while x <= y:
        for row, half in ((y, x), (-y, x), (x, y), (-x, y)):
            spans[row] = max(spans.get(row, 0), half)
        x += 1
        if decision < 0:
            decision += 2 * x + 1
        else:
            y -= 1
            decision += 2 * (x - y) + 1
    for row, half in spans.items():
        line(surface, (cx - half, cy + row), (cx + half, cy + row), color)
