# Transformación de Joukowski - Visualización interactiva

import numpy as np
import pygame
import json

# configuración 
width, height = 1820, 980
fps = 30
Zmin = 0.05

# plano complejo
N = 400
theta = np.linspace(0, 2 * np.pi, N)

# circulo 
r, a, xc, yc = 1.0, 1.0, 0.0, 0.0
R = r*a        # para que la transformacion sea válida r > a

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
    return z + (a**2) / z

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
    scale = 120
    sx = int(offset_x + x * scale)
    sy = int(height / 2 - y * scale)
    return sx, sy

def draw_grid_physical(offset_x, spacing = 0.5, extent = 3.0):
    """Dibuja una cuadrícula en el plano físico (perfil)."""
    color = (60, 60, 60)
    vals = np.arange(-extent, extent + spacing, spacing)
    for v in vals:
        zeta_line = v + 1j * vals
        mask = np.abs(zeta_line) > Zmin
        zeta_safe = zeta_line[mask]

        if len(zeta_safe) < 2:
            continue

        z = joukowski_transform(zeta_safe)
        pts = [world_to_screen(z_i.real, z_i.imag, offset_x) for z_i in z]
        pygame.draw.lines(screen, color, False, pts, 1)    # lineas verticales
        zeta_line = vals + 1j * v
        mask = np.abs(zeta_line) > Zmin
        zeta_safe = zeta_line[mask]

        if len(zeta_safe) < 2:
            continue

        z = joukowski_transform(zeta_safe)
        pts = [world_to_screen(z_i.real, z_i.imag, offset_x) for z_i in z]
        pygame.draw.lines(screen, color, False, pts, 1)    # lineas horizontales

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

def save_state(r,xc,yc):
    state = {
        "r": r,
        "a": a,
        "xc": xc,
        "yc": yc
    }
    with open("state.json", "w") as f:
        json.dump(state, f, indent=4)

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

    if keys[pygame.K_a]:
        r += 0.01

    if keys[pygame.K_s]:
        r = max(0.2, r - 0.01)

    R = r * a

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_state(r,xc,yc)
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                save_state(r,xc,yc)
                print("Estado guardado")

    screen.fill((20, 20, 20))

    # texto de parámetros
    txt_r = font.render(f"r = {r:.2f}", True, (255, 255, 255))
    screen.blit(txt_r, (20, 20))
    txt_xc = font.render(f"x = {xc:.2f}", True, (255, 255, 255))
    screen.blit(txt_xc, (20, 40))
    txt_yc = font.render(f"y = {yc:.2f}", True, (255, 255, 255))
    screen.blit(txt_yc, (20, 60))

    # dibujar cuadrículas
    draw_grid_zeta(width * 0.25)
    draw_axes(width * 0.25)
    draw_grid_physical(width * 0.75)

    # coordenadas
    zeta = (xc + R*np.cos(theta)) + 1j*(yc + R*np.sin(theta))
    z = joukowski_transform(zeta)
    
    # circulo
    pts_circle = [world_to_screen(z.real, z.imag, width*0.25) for z in zeta]
    pygame.draw.lines(screen, (100, 180, 255), True, pts_circle, 2)

    # perfil 
    pts_airfoil = [world_to_screen(z.real, z.imag, width*0.75) for z in z]
    pygame.draw.lines(screen, (255, 180, 100), True, pts_airfoil, 2)

    # separador
    pygame.draw.line(screen, (120,120,120), (width//2, 0), (width//2, height), 2)
    screen.blit(font.render("Plano ζ", True, (200,200,200)), (width*0.25-40, 20))
    screen.blit(font.render("Plano físico", True, (200,200,200)), (width*0.75-60, 20))

    pygame.display.flip()

pygame.quit()