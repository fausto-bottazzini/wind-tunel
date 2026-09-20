# Transformación de Joukowski - Visualización interactiva

import numpy as np
import pygame
import json
from pathlib import Path

# configuración 
width, height = 1400, 800
fps = 30
Zmin = 0.05
STATE_FILE = Path(__file__).with_name("state.json")

# plano complejo
N = 400
theta = np.linspace(0, 2 * np.pi, N)

# círculo: el radio se ajusta para que pase por ζ = a y forme la cúspide
def load_state():
    default = {"a": 1.0, "xc": -0.15, "yc": 0.18}
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        a = float(state["a"])
        xc = float(state["xc"])
        yc = float(state["yc"])
        constrained = bool(state.get("constrained", True))
        r = float(state.get("r", abs(a - complex(xc, yc))))
        if not np.isfinite((r, a, xc, yc)).all() or r <= 0 or a <= 0:
            raise ValueError
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        a, xc, yc = default["a"], default["xc"], default["yc"]
        constrained = True

    if constrained:
        xc = min(xc, -0.01)  # mantiene 0 y -a dentro del círculo
        r = abs(a - complex(xc, yc))
    return r, a, xc, yc, constrained


r, a, xc, yc, constrained = load_state()

# pygame
pygame.init()
pygame.font.init()
font = pygame.font.SysFont('consolas', 18)
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("Transformación de Joukowski")
clock = pygame.time.Clock()

# funciones 
def joukowski_transform(z):
    """Aplica la transformación de Joukowski a un número complejo z."""
    if np.any(np.abs(z) <= 1e-12):
        raise ValueError("La transformación de Joukowski no está definida en ζ = 0")
    return z + (a**2) / z


def safe_segments(points):
    """Separa una curva para no unirla a través de la singularidad ζ = 0."""
    segment = []
    for point in points:
        if abs(point) > Zmin:
            segment.append(point)
        elif segment:
            yield segment
            segment = []
    if segment:
        yield segment

def draw_grid_zeta(offset_x, spacing = 0.5, extent = 3.0):
    """Dibuja una cuadrícula en el plano zeta (círculo)."""
    color = (60, 60, 60)
    vals = np.arange(-extent, extent + spacing, spacing)
    for v in vals:
        pts = [world_to_screen(v, y, offset_x) for y in vals]
        pygame.draw.lines(screen, color, False, pts, 1)     # lineas verticales 
        pts = [world_to_screen(x, v, offset_x) for x in vals]
        pygame.draw.lines(screen, color, False, pts, 1)     # lineas horizontales

def world_to_screen(x, y, offset_x):
    """Convierte coordenadas del mundo a coordenadas de pantalla."""
    scale = min(width / 14, height / 7)
    sx = int(offset_x + x * scale)
    sy = int(height / 2 - y * scale)
    return sx, sy

def draw_grid_physical(offset_x, spacing = 0.5, extent = 3.0):
    """Dibuja una cuadrícula en el plano físico (perfil)."""
    color = (60, 60, 60)
    vals = np.arange(-extent, extent + spacing, spacing)

    def draw_mapped_line(zeta_line):
        for segment in safe_segments(zeta_line):
            if len(segment) > 1:
                mapped = joukowski_transform(np.asarray(segment))
                pygame.draw.lines(screen, color, False,
                                  [world_to_screen(z.real, z.imag, offset_x) for z in mapped], 1)

    for v in vals:
        draw_mapped_line(v + 1j * vals)
        draw_mapped_line(vals + 1j * v)

def draw_axes(offset_x):
    axis_color = (160, 160, 160)
    axis_width = 3

    # eje x (y = 0)
    pts = [world_to_screen(-3, 0, offset_x),
           world_to_screen(3, 0, offset_x)]
    pygame.draw.line(screen, axis_color, pts[0], pts[1], axis_width)

    # eje y (x = 0)
    pts = [world_to_screen(0, -3, offset_x),
           world_to_screen(0, 3, offset_x)]
    pygame.draw.line(screen, axis_color, pts[0], pts[1], axis_width)

def save_state(r, xc, yc, constrained):
    state = {
        "r": r,
        "a": a,
        "xc": xc,
        "yc": yc,
        "constrained": constrained
    }
    STATE_FILE.write_text(json.dumps(state, indent=4), encoding="utf-8")

# loop principal
running = True
while running:
    clock.tick(fps)

    speed = 0.01
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT]:
        xc -= speed
    if keys[pygame.K_RIGHT]:
        xc += speed 
    if keys[pygame.K_UP]:
        yc += speed
    if keys[pygame.K_DOWN]:
        yc -= speed

    if constrained:
        xc = min(xc, -0.01)
        r = abs(a - complex(xc, yc))
    else:
        if keys[pygame.K_a]:
            r += speed
        if keys[pygame.K_s]:
            r = max(0.2, r - speed)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_state(r, xc, yc, constrained)
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                save_state(r, xc, yc, constrained)
                print("Estado guardado")
            if event.key == pygame.K_x:
                constrained = not constrained
                if constrained:
                    xc = min(xc, -0.01)
                    r = abs(a - complex(xc, yc))

    screen.fill((20, 20, 20))

    # texto de parámetros
    txt_r = font.render(f"r = {r:.2f}", True, (255, 255, 255))
    screen.blit(txt_r, (20, 20))
    txt_xc = font.render(f"x = {xc:.2f}", True, (255, 255, 255))
    screen.blit(txt_xc, (20, 40))
    txt_yc = font.render(f"y = {yc:.2f}", True, (255, 255, 255))
    screen.blit(txt_yc, (20, 60))
    screen.blit(font.render("X: transformación general", True,
                            (20, 20, 20) if constrained else (255, 80, 80)), (20, 85))
    screen.blit(font.render("A/S: cambiar radio; no aplica la condición de Kutta", True,
                            (20, 20, 20) if constrained else (255, 80, 80)), (20, 110))

    # dibujar cuadrículas
    draw_grid_zeta(width * 0.25)
    draw_axes(width * 0.25)
    draw_grid_physical(width * 0.75)

    # coordenadas
    zeta = (xc + r*np.cos(theta)) + 1j*(yc + r*np.sin(theta))
    
    # circulo
    pts_circle = [world_to_screen(z.real, z.imag, width*0.25) for z in zeta]
    pygame.draw.lines(screen, (100, 180, 255), True, pts_circle, 2)

    # perfil
    segments = list(safe_segments(zeta))
    for segment in segments:
        z = joukowski_transform(np.asarray(segment))
        pts_airfoil = [world_to_screen(point.real, point.imag, width*0.75) for point in z]
        if len(pts_airfoil) > 1:
            pygame.draw.lines(screen, (255, 180, 100), len(segments) == 1, pts_airfoil, 2)

    # separador
    pygame.draw.line(screen, (120,120,120), (width//2, 0), (width//2, height), 2)
    screen.blit(font.render("Plano ζ", True, (200,200,200)), (width*0.25-40, 20))
    screen.blit(font.render("Plano físico", True, (200,200,200)), (width*0.75-60, 20))

    pygame.display.flip()

pygame.quit()
