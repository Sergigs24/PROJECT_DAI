# Simulación de Pádel con TOTA (DAI)

Proyecto de simulación multi‑agente de pádel 2v2 utilizando el middleware TOTA (tuplas) para percepción y coordinación distribuida. Incluye roles tácticos (forward/back), heurísticas de decisión, visualización en tiempo real con Pygame y experimentos comparativos.

## Características
- Coordinación distribuida con tuplas (TOTA): `presence_pressure`, `ball`, `claim_ball`.
- Agentes jugadores con roles: `forward` (ataque) y `back` (defensa).
- Máquina de estados con 9 casos de decisión en `PlayerAgent`.
- Heurística ponderada para movimiento: repulsión del equipo, atracción al balón, preferencia de zona y evitar aglomeraciones.
- Visualización Pygame de la pista, red, agentes y balón.
- Runner de experimentos para comparar `tota` vs `baseline`.

## Requisitos
- Python 3.10+
- Linux con entorno gráfico (para GUI)
- Dependencias:
  ```bash
  pip install pygame
  ```

## Estructura del repositorio
- [main.py](main.py): punto de entrada, modos de ejecución, GUI/headless.
- [agents/player_agent.py](agents/player_agent.py): jugador, roles, heurística y casos de decisión.
- [agents/ball_agent.py](agents/ball_agent.py): dinámica del balón, rebotes, receptor objetivo.
- [core/Tuple.py](core/Tuple.py): tupla TOTA (tipo, valor, origen, TTL, decay).
- [core/network.py](core/network.py): red de nodos, propagación/gestión de tuplas.
- [simulation/court.py](simulation/court.py): pista, validación de movimientos y zonas.
- [simulation/simulation_engine.py](simulation/simulation_engine.py): bucle de simulación.
- [visualization/visualizer.py](visualization/visualizer.py): visualizador Pygame.
- [run_experiments.py](run_experiments.py): runner de experimentos y métricas.
- [docs/DAI_Padel_TOTA_Presentation.md](docs/DAI_Padel_TOTA_Presentation.md): presentación del proyecto.

## Uso rápido
- GUI (modo TOTA):
  ```bash
  python3 main.py --mode tota --fps 8
  ```
- Headless (CSV de posiciones y golpes):
  ```bash
  python3 main.py --mode tota --headless --ticks 200
  ```
- Otros modos:
  - `--mode baseline`: ignora presencia (comparación)
  - `--mode roles2v2`: fuerza roles forward/back desde inicio

## Visualización
La GUI dibuja:
- Cuadrícula de la pista y la red (línea azul).
- Agentes A (rojo) y B (verde), con su rol marcado (F/B).
- Balón (círculo blanco). Si va dirigido a un agente, se resalta su borde.
Ver [visualization/visualizer.py](visualization/visualizer.py).

## Middleware TOTA (tuplas)
- Tuplas en nodos de la pista (malla):
  - `presence_pressure`: presencia del equipo en celdas cercanas.
  - `ball`: intensidad en la celda del balón.
  - `claim_ball`: reclamaciones para golpear.
- Cada tupla tiene `ttl` y `decay` (se atenúan con el tiempo).
- Beneficio: coordinación implícita y robusta sin mensajes directos.
Ver [core/Tuple.py](core/Tuple.py) y [core/network.py](core/network.py).

## PlayerAgent (comportamiento)
- Rol `forward`/`back` delimita filas válidas (zonas cercanas/lejos de la red).
- Heurística de movimiento (menor es mejor):
  $$h = w_r\cdot P + w_b\cdot B + w_p\cdot d_{pref} + w_c\cdot \rho$$
  - Forward: pesos favorecen ir al balón.
  - Back: pesos favorecen mantener posición.
- Casos de decisión (en `decide_move()`):
  1. Designado para golpear → el designado se acerca, otros esperan.
  2. Evitar bloquear al compañero.
  3. Espera coordinada tras recepción.
  4. Patrullaje defensivo si no hay acción.
  5. Persigue el balón si fue designado.
  6. Espera mientras el compañero persigue.
  7. Acercarse si el balón está en su zona.
  8. Movimiento aleatorio (12%) para variedad.
  9. Heurística (fallback) si nada aplica.
Ver [agents/player_agent.py](agents/player_agent.py).

## BallAgent (comportamiento)
- Posición y movimiento del balón, rebotes, cruces de red.
- Objetivo `target_agent` y destino `target_x,target_y` cuando está en trayectoria.
- Registro de golpes para análisis posterior.
Ver [agents/ball_agent.py](agents/ball_agent.py).

## Experimentos
Ejecuta comparativas `tota` vs `baseline`:
```bash
python3 run_experiments.py
```
Genera CSVs en [experiments/](experiments/): posiciones por agente, golpes del balón y métricas por tick (distancia media/mínima al balón, agentes sobre el balón). Resumen en `overall_summary.csv`.

## Salidas
- `positions_*`: trayectorias (tick, nombre, equipo, x, y).
- `hits_*`: secuencia de golpes del balón.
- `metrics_*`: métricas por tick.

## Limitaciones y futuro
- Heurísticas con pesos fijos; no hay aprendizaje.
- Futuro: ajuste dinámico de pesos, aprendizaje por refuerzo, más táctica/estrategia, visual analítica.

## Contribuir
- PRs y issues bienvenidos. Mantén estilo y comentarios claros.

