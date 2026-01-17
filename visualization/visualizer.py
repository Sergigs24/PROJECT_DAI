import pygame 
import sys

CELL = 48
MARGIN = 2

class Visualizer:
    def __init__(self, court, agents, ball, fps=30):
        pygame.init()
        self.court = court
        self.agents = agents
        self.ball = ball
        # Medidas en píxeles de la pista
        self.width_px = court.width * CELL
        self.height_px = court.height * CELL
        # Creamos la pista (window)
        self.screen = pygame.display.set_mode((self.width_px, self.height_px))
        # Pone el título de la ventana
        pygame.display.set_caption("Padel TOTA Simulation")
        # Crea un clock para controlar los FPS
        self.clock = pygame.time.Clock()
        # Define el tipo de letra para los textos
        self.font = pygame.font.SysFont("Arial", 14, bold=True)
        self.fps = fps

    """
    Pinta el fondo, dibuja la cuadrícula de celdas, 
    la línea de la red horizontal y la línea central vertical, y sombrea 
    las zonas "forward" y "back"
    """
    def draw_grid(self):
        # fondo base (gris oscuro)
        self.screen.fill((20, 20, 20))

        for y in range(self.court.height):
            for x in range(self.court.width):
                # Calculamos la medida del rectángulo de cada celda (x,y)
                rect = pygame.Rect(
                    x * CELL,
                    y * CELL,
                    CELL - MARGIN,
                    CELL - MARGIN,
                )
                pygame.draw.rect(self.screen, (50, 50, 50), rect)
        # Obtenemos la fila de la red y la dibujamos
        net_y = self.court.net_row
        pygame.draw.line(
            self.screen,
            (0, 150, 255),
            (0, net_y * CELL),
            (self.width_px, net_y * CELL),
            4
        )
        # Dibujamos la línea central vertical
        mid_x = self.court.width // 2
        px = mid_x * CELL
        pygame.draw.line(
            self.screen,
            (200, 200, 200),
            (px, 0),
            (px, self.height_px),
            3,
        )
        # Calculamos y sombreamos las zonas forward (las pintamos)
        s = pygame.Surface((self.width_px, self.height_px), pygame.SRCALPHA)
        # Zona A
        a_start = max(0, self.court.net_row - 2)
        a_end = self.court.net_row
        for ry in range(a_start, a_end):
            rect = pygame.Rect(0, ry * CELL, self.width_px, CELL)
            s.fill((255, 200, 0, 40), rect)
        # Zona B
        b_start = self.court.net_row
        b_end = min(self.court.height, self.court.net_row + 2)
        for ry in range(b_start, b_end):
            rect = pygame.Rect(0, ry * CELL, self.width_px, CELL)
            s.fill((0, 180, 255, 40), rect)
        self.screen.blit(s, (0, 0))


    def draw_agents(self):
        for a in self.agents:
            # Decide el color del agente según su equipo (A rojo, B verde)
            color = (255, 50, 50) if a.team == "A" else (50, 255, 50)
            # Calculamos el tamaño y posición del rectángulo del agente
            rect = pygame.Rect(
                a.x * CELL + 6,
                (self.court.height - 1 - a.y) * CELL + 6,
                CELL - 12,
                CELL - 12,
            )
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            # Si la pelota se dirige a este agente, se dibuja un borde en el rectángulo, para indicar el receptor
            try:
                if getattr(self.ball, 'target_agent', None) is a and getattr(self.ball, 'moving', False):
                    pygame.draw.rect(self.screen, (0, 255, 255), rect, width=3, border_radius=6)
            except Exception:
                pass
            # Escribe el nombre del agente (A1, B2, etc.) en la esquina superior izquierda del rectángulo
            label = self.font.render(a.name, True, (0, 0, 0))
            self.screen.blit(label, (a.x * CELL + 8, (self.court.height - 1 - a.y) * CELL + 8))
            # Detecta que rol tiene el agente (forward/back) y lo escribe en la esquina inferior derecha del rectángulo
            try:
                role = getattr(a, 'role', None)
                if role is not None:
                    rlabel = self.font.render(role[0].upper(), True, (0, 0, 0))
                    self.screen.blit(rlabel, (a.x * CELL + CELL - 18, (self.court.height - 1 - a.y) * CELL + CELL - 18))
            except Exception:
                pass

    def draw_ball(self):
        # Pide la posicion de la pelota a BallAgent
        bx, by = self.ball.position()
        # Calculamos la posición en píxeles del centro de la pelota
        cx = bx * CELL + CELL // 2
        cy = (self.court.height - 1 - by) * CELL + CELL // 2
        # Dibuja la pelota como un círculo blanco y pinta encima una letra "O"
        pygame.draw.circle(self.screen, (255, 255, 255), (cx, cy), CELL // 4)
        label = self.font.render("O", True, (0, 0, 0))
        self.screen.blit(label, (cx - 4, cy - 8))

    def update(self, tick):
        for event in pygame.event.get():
            # Si el usuario cierra la ventana, termina la simulación
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        # Llamamos a los métodos en este orden
        self.draw_grid()
        self.draw_agents()
        self.draw_ball()
        # Informacion que sale arriba a la derecha: nombres de agentes y roles
        hud_x = self.width_px - 160
        hud_y = 8
        hud_y += 18
        for a in self.agents:
            role = getattr(a, 'role', '-')
            text = f"{a.name} ({a.team}) {role}"
            lbl = self.font.render(text, True, (220, 220, 220))
            self.screen.blit(lbl, (hud_x, hud_y))
            hud_y += 14
        # Muestra el tick actual arriba a la izquierda
        tick_label = self.font.render(f"Tick: {tick}", True, (255, 255, 255))
        self.screen.blit(tick_label, (8, 8))
        # Mostrar todo lo dibujado
        pygame.display.flip()
        # Controlar los FPS (velocidad de la simulación)
        self.clock.tick(self.fps)