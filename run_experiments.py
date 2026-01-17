import os
import csv
from simulation.court import Court
from simulation.simulation_engine import SimulationEngine
from agents.player_agent import PlayerAgent
from agents.ball_agent import BallAgent
from core.network import Network

EXPERIMENT_DIR = "experiments"
os.makedirs(EXPERIMENT_DIR, exist_ok=True)

def make_simulation(mode):
    COURT_WIDTH = 14
    COURT_HEIGHT = 8
    NET_ROW = 4

    court = Court(COURT_WIDTH, COURT_HEIGHT, net_row=NET_ROW)
    network = Network(court.nodes)

    use_presence = True if mode == "tota" else False
    if mode == 'roles2v2':
        player_a1 = PlayerAgent(name="A1", team="A", x=3, y=court.net_row-2, court=court, move_delay=2, use_presence=use_presence, role='forward')
        player_a2 = PlayerAgent(name="A2", team="A", x=10, y=1, court=court, move_delay=2, use_presence=use_presence, role='back')
        player_b1 = PlayerAgent(name="B1", team="B", x=3, y=court.net_row+1, court=court, move_delay=2, use_presence=use_presence, role='forward')
        player_b2 = PlayerAgent(name="B2", team="B", x=10, y=6, court=court, move_delay=2, use_presence=use_presence, role='back')
    else:
        player_a1 = PlayerAgent(name="A1", team="A", x=3, y=1, court=court, move_delay=2, use_presence=use_presence)
        player_a2 = PlayerAgent(name="A2", team="A", x=10, y=1, court=court, move_delay=2, use_presence=use_presence)
        player_b1 = PlayerAgent(name="B1", team="B", x=3, y=6, court=court, move_delay=2, use_presence=use_presence)
        player_b2 = PlayerAgent(name="B2", team="B", x=10, y=6, court=court, move_delay=2, use_presence=use_presence)

    agents = [player_a1, player_a2, player_b1, player_b2]
    court.agents = agents

    ball = BallAgent(x=7, y=2, court=court, ticks_between_moves=5)
    court.ball = ball

    engine = SimulationEngine(court, agents, ball, network)
    return engine, agents, ball


def run_one(mode, ticks, run_id):
    engine, agents, ball = make_simulation(mode)
    
    metrics = []  

    for _ in range(ticks):
        engine.step()
        bx, by = ball.x, ball.y
        dists = [abs(a.x - bx) + abs(a.y - by) for a in agents]
        mean_d = sum(dists) / len(dists)
        min_d = min(dists)
        num_on = sum(1 for d in dists if d == 0)
        metrics.append((engine.tick, mean_d, min_d, num_on))

    for a in agents:
        path = os.path.join(EXPERIMENT_DIR, f"positions_{mode}_run{run_id}_{a.name}.csv")
        a.dump_history_csv(path=path)

    try:
        ball.dump_hits_csv(path=os.path.join(EXPERIMENT_DIR, f"hits_{mode}_run{run_id}.csv"))
    except Exception:
        pass

    summary_path = os.path.join(EXPERIMENT_DIR, f"metrics_{mode}_run{run_id}.csv")
    with open(summary_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["tick","mean_dist","min_dist","num_on_ball"])
        for row in metrics:
            writer.writerow(row)

    avg_mean_dist = sum(m[1] for m in metrics) / len(metrics)
    return avg_mean_dist


if __name__ == "__main__":
    MODES = ["tota", "baseline"]
    REPS = 5
    TICKS = 200

    overall = {}
    for mode in MODES:
        results = []
        print(f"Running mode={mode} ({REPS} reps, {TICKS} ticks each)")
        for r in range(1, REPS + 1):
            avg = run_one(mode, TICKS, r)
            print(f"  run {r}: avg_mean_distance={avg:.3f}")
            results.append(avg)
        overall[mode] = results

    overall_path = os.path.join(EXPERIMENT_DIR, "overall_summary.csv")
    with open(overall_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["mode","rep","avg_mean_distance"])
        for mode, vals in overall.items():
            for i, v in enumerate(vals, start=1):
                writer.writerow([mode, i, v])

    print("Experiments finished. Results in ./experiments/")
