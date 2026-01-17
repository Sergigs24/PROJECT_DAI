from simulation.court import Court
from simulation.simulation_engine import SimulationEngine
from agents.player_agent import PlayerAgent
from agents.ball_agent import BallAgent
from core.network import Network
from visualization.visualizer import Visualizer
import argparse
import time
import sys
import random

COURT_WIDTH = 14
COURT_HEIGHT = 8
NET_ROW = 4

parser = argparse.ArgumentParser(description="Simulación TOTA Padel")
parser.add_argument("--mode", choices=["tota", "baseline", "roles2v2"], default="tota", help="Modo de la simulación: 'tota' usa presencia, 'baseline' la ignora, 'roles2v2' activa roles forward/back")
parser.add_argument("--headless", action="store_true", help="Ejecutar sin GUI y salir tras --ticks pasos")
parser.add_argument("--ticks", type=int, default=200, help="Número de ticks a ejecutar en modo headless (por defecto 200)")
parser.add_argument("--fps", type=int, default=8, help="FPS para la GUI (reduzca para hacer la simulación más lenta). Por defecto 8 para presentación.)")
args = parser.parse_args()

court = Court(COURT_WIDTH, COURT_HEIGHT, net_row=NET_ROW)

network = Network(court.nodes)

use_presence = True if args.mode == "tota" else False
if args.mode == 'roles2v2':
    player_a1 = PlayerAgent(name="A1", team="A", x=3, y=court.net_row-2, court=court, move_delay=2, use_presence=use_presence, role='forward')
    player_a2 = PlayerAgent(name="A2", team="A", x=10, y=1, court=court, move_delay=2, use_presence=use_presence, role='back')
    player_b1 = PlayerAgent(name="B1", team="B", x=3, y=court.net_row+1, court=court, move_delay=2, use_presence=use_presence, role='forward')
    player_b2 = PlayerAgent(name="B2", team="B", x=10, y=6, court=court, move_delay=2, use_presence=use_presence, role='back')
else:
    player_a1 = PlayerAgent(name="A1", team="A", x=3, y=court.net_row-2, court=court, move_delay=2, use_presence=use_presence, role='forward')
    player_a2 = PlayerAgent(name="A2", team="A", x=10, y=1, court=court, move_delay=2, use_presence=use_presence, role='back')
    player_b1 = PlayerAgent(name="B1", team="B", x=3, y=court.net_row+1, court=court, move_delay=2, use_presence=use_presence, role='forward')
    player_b2 = PlayerAgent(name="B2", team="B", x=10, y=6, court=court, move_delay=2, use_presence=use_presence, role='back')

agents = [player_a1, player_a2, player_b1, player_b2]
court.agents = agents

# Crear la pelota
ball = BallAgent(x=7, y=2, court=court, ticks_between_moves=5)
court.ball = ball

try:
    backs = [a for a in agents if getattr(a, 'role', None) == 'back']
    if len(backs) > 0:
        server = random.choice(backs)
        ball.x = server.x
        ball.y = server.y
        try:
            ball.fx = float(server.x)
            ball.fy = float(server.y)
        except Exception:
            pass
        info = ball.bounce_or_cross(server)
        try:
            tgt_name, tx, ty = info
        except Exception:
            tgt_name, tx, ty = (None, None, None)
        entry = {
            'tick': 0,
            'hitter': server.name if server is not None else None,
            'target': tgt_name,
            'target_x': tx,
            'target_y': ty,
            'received': False,
        }
        ball.hits.append(entry)
        ball._served = True
except Exception:
    pass

engine = SimulationEngine(court, agents, ball, network)

if args.headless:
    for _ in range(args.ticks):
        engine.step()
    for a in agents:
        a.dump_history_csv(path=f"positions_{args.mode}_{a.name}.csv")
    try:
        ball.dump_hits_csv(path=f"hits_{args.mode}.csv")
    except Exception:
        pass

    print(f"Headless run finished (mode={args.mode}, ticks={args.ticks}). CSVs written.")
    sys.exit(0)

vis = Visualizer(court, agents, ball, fps=args.fps)

running = True
while running:
    try:
        engine.step()
        vis.update(engine.tick)
        
    except SystemExit:
        running = False
    except Exception as e:
        print(f"Error en la simulación: {e}")
        running = False

print("Simulación finalizada.")