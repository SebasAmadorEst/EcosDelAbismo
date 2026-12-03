# Guía técnica del código fuente

## Arquitectura

| Archivo | Responsabilidad |
|---|---|
| `main.py` | Punto de entrada del videojuego. Inicia la instancia principal de Game. |
| `src/game.py` | Control central: estados, entrada, simulación, cámara, interfaces y persistencia. La simulación avanza por fotogramas con un objetivo de 60 FPS. |
| `src/art.py` | Recursos visuales, caché, transformaciones, animaciones y geometría de ataques. Las redefiniciones históricas y sus alias se conservan en orden: algunas son utilizadas como alternativas por las versiones posteriores. |
| `src/beasts.py` | Comportamiento, dibujo y retroceso de los enemigos comunes. Las capas de comportamiento anteriores se conservan cuando son referenciadas por alias. |
| `src/bosses.py` | Máquinas de estados de los tres jefes, anticipación de ataques, proyectiles y geometría de colisión. Las capas de comportamiento y dibujo se mantienen en su orden original. |
| `src/cartography.py` | Representación del mapa, recorrido de habitaciones, posición actual y porcentaje explorado. |
| `src/hud.py` | Interfaz de vida, energía, habitación y salud de los jefes a resolución nativa. |
| `src/living.py` | Capas atmosféricas y efectos ambientales independientes de las colisiones. |
| `src/music.py` | Reproducción continua de la banda sonora y ajuste gradual del volumen. No incluye efectos sonoros. |
| `src/physics.py` | Colisiones AABB y algoritmos manuales de rasterización: Bresenham, DDA y punto medio. |
| `src/tutorial.py` | Reglas, señales y enemigos específicos de la habitación de aprendizaje. |

## Flujo de ejecución

`main.py` → `Game.run()` → eventos de teclado → `Game.update()` (solo durante juego activo) → dibujo de mundo o interfaz → audio → presentación. La simulación tiene un objetivo de 60 FPS; sus incrementos físicos son por fotograma.

## Computación gráfica

- Álgebra vectorial: componentes de dirección, distancia y ángulo en `beasts.py` y `bosses.py`.
- Transformaciones: escalado, reflexión y rotación de recursos mediante Pygame en `art.py` y `bosses.py`.
- Colisiones: `physics.overlap()` compara cajas AABB; `Game.update()` resuelve contactos por eje.
- Rasterización: `physics.line()` (Bresenham), `dda_line()` (DDA) y `midpoint_circle()` (punto medio) escriben píxeles; `Game.draw_records_native()` y el menú utilizan estos algoritmos.
- Cámara: `Game.draw()` recorta el mundo según la posición de cámara; las coordenadas de pantalla se obtienen restando el desplazamiento de cámara.
- Persistencia: `Game.read()`, `save()` y `autosave()` gestionan JSON en `data/`; las habitaciones se cargan desde `niveles/`.

## Criterios de mantenimiento

Se mantienen las redefiniciones y alias históricos, pues varias funciones actuales delegan en implementaciones anteriores. No eliminar recursos ni funciones por su nombre de versión sin comprobar sus dependencias. `TEST_ALL_SKILLS` permanece desactivado. Los nombres de recursos se conservan para evitar romper referencias.

## Validación de esta revisión

Se compiló cada archivo Python y se comparó su árbol sintáctico con el original, ignorando docstrings y la corrección del título de ventana. No se ejecutó Pygame en este entorno.
