# Ecos del Abismo

![Portada](assets/portada.png)

Videojuego 2D de acción y exploración tipo metroidvania, de estética gótica oscura, desarrollado en Python y Pygame CE como proyecto final de Computación Gráfica de la Universidad Tecnológica de Pereira.

**Autores:** Camilo Giraldo Montoya y Juan Sebastián Amador Martínez · **Docente:** Francisco Alejandro Medina · **Periodo:** 2026 · **Edición:** v3.0 (compilación 158).

## Demostración

[Ver gameplay completo en YouTube](https://youtu.be/wr_YttFphYQ)

## Características

- 20 habitaciones, incluyendo el tutorial, y tres guardianes.
- Exploración, combate direccional, parry, escudo, curación, pogo, dash y doble salto.
- Progresión por habilidades, mapa, tres ranuras de guardado y clasificación local de récords.
- Animaciones, fondos ilustrados, interfaz y música ambiental.
- Rasterización implementada mediante Bresenham, DDA y círculo de punto medio; colisiones AABB.

## Instalación y ejecución

Requiere Python 3 y Pygame CE. Entorno validado: Ubuntu, Python 3.14.4 y pygame-ce 2.5.8.

### Linux

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

### Windows (PowerShell)

```powershell
py -3 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe main.py
```

Windows no fue validado en las pruebas de rendimiento.

## Controles predeterminados

| Acción | Tecla |
|---|---|
| Movimiento | J / L |
| Apuntar arriba / abajo | I / K |
| Saltar | Espacio |
| Atacar | A |
| Parry / escudo | S |
| Curar | D |
| Dash | Shift izquierdo |
| Mapa | Tab |
| Pausa / volver | Esc |
| Ataque vertical / pogo | I + A / K + A |

Los controles pueden configurarse desde el menú. Dash y doble salto se desbloquean durante la progresión.

## Estructura

```text
main.py          Punto de entrada
src/             Lógica, física, arte, interfaz y persistencia
assets/          Recursos gráficos y música
bestiario/       Ilustraciones de criaturas
niveles/         Definiciones JSON de habitaciones
data/            Datos locales de partida
docs/            GDD, informe de pruebas y guía técnica
tests/           Pruebas automatizadas y evidencias
requirements.txt Dependencias
```

## Documentación y validación

- [Game Design Document](docs/Ecos_del_Abismo_GDD_Entrega_Final.pdf)
- [Informe de pruebas y actualización de récords](docs/Ecos_del_Abismo_Informe_Pruebas.pdf)
- [Guía técnica](docs/GUIA_TECNICA.md)
- [Pruebas](tests/README.md)

39/39 pruebas automatizadas aprobadas en Ubuntu (0,252 s); 45 comprobaciones funcionales iniciales y cuatro comprobaciones posteriores de récords confirmadas por el equipo. Rendimiento de la versión anterior a la corrección: 61,14 actualizaciones/s de promedio en una sesión de 326,65 s. No constituye garantía de rendimiento en otros equipos.

```bash
python -B -m unittest discover -s tests -v
```

## Créditos y derechos

Consulta [CRÉDITOS](CREDITOS.md). Se utilizó asistencia de IA en programación, arte y documentación. No se ha concedido una licencia general de reutilización del código o los recursos; la música conserva sus condiciones propias. El repositorio se prepara para entrega académica.
