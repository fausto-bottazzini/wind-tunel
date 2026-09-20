# Flujos III - Tubo de viento con perfil de Joukowski
# Simulación de flujo alrededor de un perfil aerodinámico generado por la transformación de Joukowski
import numpy as np
import pygame
import json
import sys
from pathlib import Path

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

STATE_FILE = Path(__file__).resolve().parents[1] / "state.json"

# --------- Carga estado --------- #

def load_state():
    """Carga el estado del perfil desde un archivo JSON."""
    default = {"a": 1.0, "xc": -0.15, "yc": 0.18}
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        a = float(state["a"])
        xc = float(state["xc"])
        yc = float(state["yc"])
        constrained = bool(state.get("constrained", True))
        r = float(state.get("r", abs(a - complex(xc, yc))))
        if (not np.isfinite((r, a, xc, yc)).all() or r <= 0 or a <= 0
                or (constrained and xc >= 0)):
            raise ValueError
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        a, xc, yc = default["a"], default["xc"], default["yc"]
        constrained = True

    if constrained:
        r = abs(a - complex(xc, yc))
    return r, a, xc, yc, constrained
    
r, a, xc, yc, constrained = load_state()
z0 = xc + 1j*yc

# --------- Utilidades --------- #
beta = np.angle(a - z0)
gamma = 4 * np.pi * U0 * r * np.sin(beta - alpha) if constrained else 0.0

# (Plano ζ)
def velocity_zeta(zeta):
    """Calcula la velocidad en el punto zeta en el plano complejo."""
    zt = zeta - z0
    if abs(zt) < r:
        return 0.0 + 0.0j
    # dW/dz = U0*(1 - r^2/zt^2) - i*Gamma/(2*pi*zt)
    # la convención: W' = u - i v, por lo que el desplazamiento físico dz/dt = conj(W')
    return U - np.conj(U) * (r**2)/(zt**2) - 1j * gamma/(2 * np.pi * zt)

def joukowski(zeta):
    if abs(zeta) <= 1e-12:
        raise ValueError("La transformación de Joukowski no está definida en ζ = 0")
    return zeta + a**2 / zeta


def check_model():
    """Comprueba la cúspide, la impermeabilidad y la condición de Kutta."""
    theta = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    boundary = z0 + r * np.exp(1j * theta)
    velocity = np.conj(np.array([velocity_zeta(point) for point in boundary]))
    normal = np.exp(1j * theta)
    assert np.max(np.abs(np.real(velocity * np.conj(normal)))) < 1e-10
    if constrained:
        assert np.isclose(r, abs(a - z0), atol=1e-12)
        assert abs(velocity_zeta(a)) < 1e-10
    else:
        assert gamma == 0


check_model()

if "--check" in sys.argv:
    print("Modelo verificado correctamente.")
    raise SystemExit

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


def mapped_screen_points(points):
    result = []
    for point in points:
        if abs(point) <= 0.05:
            result.append(None)
        else:
            mapped = joukowski(point)
            result.append(world_to_screen_physical(mapped.real, mapped.imag))
    return result


def draw_curve(points, color, width, closed=False):
    if closed and None not in points:
        pygame.draw.lines(screen, color, True, points, width)
        return
    segment = []
    for point in points + [None]:
        if point is None:
            if len(segment) > 1:
                pygame.draw.lines(screen, color, False, segment, width)
            segment = []
        else:
            segment.append(point)
def draw_physical_panel(k=None):
    """Dibuja el plano físico (transformación de Joukowski) y las streamlines transformadas.

    Si `k` es un entero, dibuja sólo los primeros `k` puntos de cada streamline (modo evolutivo).
    """
    draw_axes_physical(screen)

    draw_curve(airfoil_points, (255, 180, 100), 2, closed=True)

    for points in physical_streamline_points:
        pts = points if k is None else points[:k]
        draw_curve(pts, STREAM_COLOR, 2)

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

# La geometría es estática: se transforma una sola vez, no en cada cuadro.
zeta_circle = [z0 + r * np.exp(1j * th) for th in np.linspace(0, 2*np.pi, 400)]
circle_points = [world_to_screen_zeta(z.real, z.imag) for z in zeta_circle]
airfoil_points = mapped_screen_points(zeta_circle)
zeta_streamline_points = [
    [world_to_screen_zeta(z.real, z.imag) for z in traj]
    for traj in stremlines
]
physical_streamline_points = [
    mapped_screen_points(traj)
    for traj in stremlines
]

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
    if len(circle_points) > 1:
        pygame.draw.lines(screen, CIRCLE_COLOR, True, circle_points, 2)

    # streamlines
    k = None
    if mode == mode_static:
        for points in zeta_streamline_points:
            if len(points) > 1:
                pygame.draw.lines(screen, STREAM_COLOR, False, points, 2)
    else:
        # dibuja progresivamente cada streamline: tomar los primeros `k` puntos de cada trayectoria
        k = int(inject_step)
        if k < 1:
            k = 1
        for points in zeta_streamline_points:
            partial = points[:k]
            if len(partial) > 1:
                pygame.draw.lines(screen, STREAM_COLOR, False, partial, 2)

        inject_step += injected_speed
        # cuando la inyección llega al final volver a modo estático
        if inject_step >= max_stream_len or inject_step >= N_steps:
            mode = mode_static
            inject_step = 0
    
    # info 
    txt = f"Modo: {'Evolutivo' if mode == mode_evolve else 'Estático'} (Presiona ESP para cambiar modo)"      
    alpha_txt = f"α = {np.degrees(alpha):.2f}°"
    lift = -rho * U0 * gamma
    L_txt = f"L' = -ρU₀Γ = {lift:.3f}"
    
    top_h = height // 2 - sep_pixels // 2
    screen.blit(font.render(txt, True, (200,200,200)), (5,2.5))
    screen.blit(font.render("Plano del cilindro ζ", True, (200,200,200)), (5,22))
    screen.blit(font.render("Plano físico z", True, (200,200,200)), (5, top_h + 8))
    warning_color = BG_COLOR if constrained else (255, 80, 80)
    screen.blit(font.render("MODO GENERAL", True, warning_color), (700, 50))
    screen.blit(font.render("No aplica Kutta", True, warning_color), (700, 72))
    screen.blit(font.render(alpha_txt, True, (200,200,200)), (685,410))
    screen.blit(font.render(L_txt, True, (200,200,200)), (685,430))

    # separador horizontal (divide zeta arriba / físico abajo)
    pygame.draw.rect(screen, (255,255,255), (0, top_h, width, sep_pixels))
    # dibujar panel físico (transformado) en la mitad inferior
    draw_physical_panel(k=k)

    pygame.display.flip()

pygame.quit()
