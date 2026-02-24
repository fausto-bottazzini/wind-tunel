# Flujos III - Tubo de viento con perfil de Joukowski
# Simulación de flujo alrededor de un perfil aerodinámico generado por la transformación de Joukowski
import numpy as np
import pygame
import json
import os

# --------- configuración general --------- #

# flujo 
alpha = 2.0   # ángulo de ataque en grados θ ∈ (-90°, 90°)
alpha = np.radians(alpha)      # el modelo solo funciona para angulos chicos < 5°
U0 = 1.0                    
U = U0 * np.exp(-1j*alpha)  # flujo plano con angulo de ataque
rho = 1.225                 # densidad del fluido [kg/m^3] (1.225 aire)

# pantalla 
width, height = 900, 800  # tamaño de la ventana
fps = 60
sep_pixels = 5  # espacio entre panel superior e inferior

BG_COLOR = (20, 20, 20)
AXIS_COLOR = (80, 80, 80)
STREAM_COLOR = (0, 200, 255)
CIRCLE_COLOR = (220, 220, 220)

# simulación 
N_lines = 30        # número de líneas de corriente
Ds = 0.025          # paso de integración de las streamlines
N_steps = 1200      # número máximo de pasos por streamline
injected_speed = 2  # velocidad de inyección de las streamlines en modo evolutivo

domain_zeta = dict(xmin=-5, xmax=5, ymin=-2, ymax=2)
domain_z = dict(xmin=-5, xmax=5, ymin=-2, ymax=2)

mode_static = 0
mode_evolve = 1

state_file = "state.json"

# --------- Carga estado --------- #

def load_state():
    """Carga el estado del perfil desde un archivo JSON."""
    if not os.path.exists("state.json"):
        return 1.0, 1.0, 0.0, 0.0  # valores por defecto: r, a, xc, yc
    with open("state.json", "r") as f:
        state = json.load(f)
        return state["r"], state["a"], state["xc"], state["yc"]
    
r, a, xc, yc = load_state()
z0 = xc + 1j*yc

# --------- Utilidades --------- #
gamma = 4*np.pi*U0*r*np.sin(alpha) # condicion de Kutta

# (Plano ζ)
def velocity_zeta(zeta):
    """Calcula la velocidad en el punto zeta en el plano complejo."""
    zt = zeta - z0
    if abs(zt) < r:
        return 0.0 + 0.0j
    # dW/dz = U0*(1 - r^2/zt^2) - i*Gamma/(2*pi*zt)
    # la convención: W' = u - i v, por lo que el desplazamiento físico dz/dt = conj(W')
    return (U * (1 - (r**2)/(zt**2)) - 1j * gamma/(2 * np.pi * zt))

def joukowski(zeta):
    return zeta + a**2 / zeta

# streamlines
def integrate_streamline(z_init, n_steps, ds):
    """Calcula una línea de corriente desde el punto z_init."""
    traj = [z_init]
    zeta = z_init
    for _ in range(n_steps):
        w = velocity_zeta(zeta)
        if abs(w) < 1e-6:
            break
        # W' = u - i v. Para avanzar en el plano físico: dz = conj(W') * dt
        # usamos la dirección unitaria conj(w)/|w|
        zeta += (np.conj(w) / abs(w)) * ds

        # si la nueva posición ha entrado en el cilindro, terminar
        if abs(zeta - z0) < r:
            break

        # mantener dentro del dominio (x e y deben estar ambos dentro)
        if not (domain_zeta["xmin"] <= zeta.real <= domain_zeta["xmax"] and domain_zeta["ymin"] <= zeta.imag <= domain_zeta["ymax"]):
            break

        traj.append(zeta)

    return traj

# streemlines estáticas
# generar semillas ligeramente a la izquierda del dominio para que las líneas entren en la ventana
seeds = [complex(domain_zeta["xmin"] - 0.01, y) for y in np.linspace(domain_zeta["ymin"], domain_zeta["ymax"], N_lines)]
stremlines = [integrate_streamline(seed, N_steps, Ds) for seed in seeds]
max_stream_len = max((len(t) for t in stremlines), default=0)

# funciones dibujo 
def world_to_screen_zeta(x, y):
    """Mapea coordenadas del dominio `domain_zeta` al panel superior.

    Mantiene la relación de aspecto (escala uniforme en x/y) para evitar deformar el círculo.
    """
    panel_h = height // 2 - sep_pixels // 2
    xmin, xmax = domain_zeta["xmin"], domain_zeta["xmax"]
    ymin, ymax = domain_zeta["ymin"], domain_zeta["ymax"]
    # escala uniforme
    scale_x = width / (xmax - xmin)
    scale_y = panel_h / (ymax - ymin)
    scale = min(scale_x, scale_y)

    # centro del dominio y del panel
    cx_dom = 0.5 * (xmin + xmax)
    cy_dom = 0.5 * (ymin + ymax)
    cx_scr = width / 2
    cy_scr = panel_h / 2

    sx = int(cx_scr + (x - cx_dom) * scale)
    sy = int(cy_scr - (y - cy_dom) * scale)
    return sx, sy

def world_to_screen_physical(x, y):
    """Mapea coordenadas del dominio físico `domain_z` al panel inferior.

    Mantiene la relación de aspecto para evitar distorsiones del perfil transformado.
    """
    panel_h = height // 2 - sep_pixels // 2
    xmin, xmax = domain_z["xmin"], domain_z["xmax"]
    ymin, ymax = domain_z["ymin"], domain_z["ymax"]
    scale_x = width / (xmax - xmin)
    scale_y = panel_h / (ymax - ymin)
    scale = min(scale_x, scale_y)

    cx_dom = 0.5 * (xmin + xmax)
    cy_dom = 0.5 * (ymin + ymax)
    cx_scr = width / 2
    # centro vertical del panel inferior
    bottom_top = panel_h + sep_pixels
    cy_scr = bottom_top + panel_h / 2

    sx = int(cx_scr + (x - cx_dom) * scale)
    sy = int(cy_scr - (y - cy_dom) * scale)
    return sx, sy

def draw_axes_physical(screen):
    # eje x
    sx1, sy1 = world_to_screen_physical(domain_z["xmin"], 0)
    sx2, sy2 = world_to_screen_physical(domain_z["xmax"], 0)
    pygame.draw.line(screen, AXIS_COLOR, (sx1, sy1), (sx2, sy2), 1)

    # eje y
    sx1, sy1 = world_to_screen_physical(0, domain_z["ymin"])
    sx2, sy2 = world_to_screen_physical(0, domain_z["ymax"])
    pygame.draw.line(screen, AXIS_COLOR, (sx1, sy1), (sx2, sy2), 1)

def draw_physical_panel(k=None):
    """Dibuja el plano físico (transformación de Joukowski) y las streamlines transformadas.

    Si `k` es un entero, dibuja sólo los primeros `k` puntos de cada streamline (modo evolutivo).
    """
    draw_axes_physical(screen)

    # dibujar airefoil transformado
    zeta_circle = [xc + r * np.cos(th) + 1j*(yc + r * np.sin(th)) for th in np.linspace(0, 2*np.pi, 400)]
    z_air = [joukowski(zc) for zc in zeta_circle]
    pts_air = [world_to_screen_physical(z.real, z.imag) for z in z_air]
    if len(pts_air) > 1:
        pygame.draw.lines(screen, (255, 180, 100), True, pts_air, 2)

    # dibujar streamlines mapeadas desde zeta
    for traj in stremlines:
        if k is None:
            mapped = [joukowski(zeta_pt) for zeta_pt in traj]
        else:
            mapped = [joukowski(zeta_pt) for zeta_pt in traj[:k]]
        pts = [world_to_screen_physical(z.real, z.imag) for z in mapped]
        if len(pts) > 1:
            pygame.draw.lines(screen, STREAM_COLOR, False, pts, 2)

def draw_axes(screen):
    # eje x
    sx1, sy1 = world_to_screen_zeta(domain_zeta["xmin"], 0)
    sx2, sy2 = world_to_screen_zeta(domain_zeta["xmax"], 0)
    pygame.draw.line(screen, AXIS_COLOR, (sx1, sy1), (sx2, sy2), 1)

    # eje y
    sx1, sy1 = world_to_screen_zeta(0, domain_zeta["ymin"])
    sx2, sy2 = world_to_screen_zeta(0, domain_zeta["ymax"])
    pygame.draw.line(screen, AXIS_COLOR, (sx1, sy1), (sx2, sy2), 1)

# --------- Init Pygame --------- #
pygame.init()
pygame.font.init()
font = pygame.font.SysFont('consolas', 18)
screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("Tubo de viento")
clock = pygame.time.Clock()

# estado
mode = mode_static
inject_step = 0
running = True

# --------- Bucle principal --------- #
while running:
    clock.tick(fps)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                mode = mode_evolve if mode == mode_static else mode_static
                inject_step = 0
            # no hay control de circulación (gamma) aquí
    
    screen.fill(BG_COLOR)

    # ejes
    draw_axes(screen)

    # Círculo del cilindro en el plano ζ (panel superior)
    circle_pts = []
    for th in np.linspace(0, 2*np.pi, 300):
        x = xc + r * np.cos(th)
        y = yc + r * np.sin(th)
        circle_pts.append(world_to_screen_zeta(x, y))
    if len(circle_pts) > 1:
        pygame.draw.lines(screen, CIRCLE_COLOR, True, circle_pts, 2)

    # streamlines
    k = None
    if mode == mode_static:
        for traj in stremlines:
            points = [world_to_screen_zeta(z.real, z.imag) for z in traj]
            if len(points) > 1:
                pygame.draw.lines(screen, STREAM_COLOR, False, points, 2)
    else:
        # dibuja progresivamente cada streamline: tomar los primeros `k` puntos de cada trayectoria
        k = int(inject_step)
        if k < 1:
            k = 1
        for traj in stremlines:
            points = [world_to_screen_zeta(z.real, z.imag) for z in traj[:k]]
            if len(points) > 1:
                pygame.draw.lines(screen, STREAM_COLOR, False, points, 2)

        inject_step += injected_speed
        # cuando la inyección llega al final volver a modo estático
        if inject_step >= max_stream_len or inject_step >= N_steps:
            mode = mode_static
            inject_step = 0
    
    # info 
    txt = f"Modo: {'Evolutivo' if mode == mode_evolve else 'Estático'} (Presiona ESP para cambiar modo)"      
    alpha_txt = f"α = {np.degrees(alpha):.2f}°"
    L_txt = f"L = ρU₀Γ = {U0*gamma*rho:.3f}"
    
    screen.blit(font.render(txt, True, (200,200,200)), (5,2.5))
    screen.blit(font.render(alpha_txt, True, (200,200,200)), (685,410))
    screen.blit(font.render(L_txt, True, (200,200,200)), (685,430))

    # separador horizontal (divide zeta arriba / físico abajo)
    top_h = height // 2 - sep_pixels // 2
    pygame.draw.rect(screen, (255,255,255), (0, top_h, width, sep_pixels))
    # dibujar panel físico (transformado) en la mitad inferior
    draw_physical_panel(k=k)

    pygame.display.flip()

pygame.quit()
