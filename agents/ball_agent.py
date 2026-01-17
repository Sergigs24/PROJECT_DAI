from core.Tuple import Tuple
import random

class BallAgent:
    # Si pones un valor menor (2-3), la pelota se moverá y recalculará más a menudo: se verá más rápida y tendrás más carga de cómputo.
    # Si lo subes (8-10), se volverá muy lenta y torpe para responder a los jugadores.
    # 5 es un punto de equilibrio entre fluidez visual, tiempo de reacción y baja carga. 
    def __init__(self, x, y, court, ticks_between_moves=5):
        self.x = x
        self.y = y
        self.court = court

        self.moving = False

        self.ticks_between_moves = ticks_between_moves
        self._tick_counter = 0
        self.target_agent = None
        
        self.hits = [] # Historial de golpes
        self.awaiting_hit = False
        self._await_ticks = 0
        self.AWAIT_TIMEOUT = 20
        self.fx = float(x)
        self.fy = float(y)
        
        self.vx = 0.0
        self.vy = 0.0
        # Determina la velocidad de la pelota en unidades por tick
        self.speed = 1.2

    # Devuelve la posición actual de la pelota como una tupla (x, y)
    def position(self):
        return (self.x, self.y)

    """
    Cuando la pelota necesita un destino pero la celda aleatoria elegida 
    no es accesible para el receptor (por restricciones de role), 
    esta función busca una celda alternativa cercana que sí sea válida.
    """
    def _find_valid_cell_near(self, center_x, center_y, rows=None, max_radius=4):
        for r in range(max_radius):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    nx = center_x + dx
                    ny = center_y + dy
                    # Descarta celdas fuera de los límites de la cancha:
                    if nx < 0 or nx >= self.court.width or ny < 0 or ny >= self.court.height:
                        continue
                    # Descarta celdas fuera de la zona permitida (forward/back)
                    if rows is not None and ny not in rows:
                        continue
                    # Comprueba si el receptor puede entrar en la celda:
                    try:
                        if self.target_agent.can_enter(nx, ny):
                            return (nx, ny)
                    except Exception:
                        pass
        return None

    """
    Crear una tupla TOTA en el nodo donde está la pelota para que los 
    agentes puedan detectar su posición. 
    Los agentes no tienen acceso directo a self.ball.x, self.ball.y. Usan la red TOTA 
    para percibir dónde está la pelota mediante gradientes/valores.
    """
    def emit_ball_field(self):
        # Obtenemos el nodo correspondiente a la posición actual de la pelota
        node = self.court.node_at(int(self.fx), int(self.fy))
        # Creamos y añadimos la tupla TOTA de la pelota en ese nodo
        node.add_tuple(Tuple("ball", value=30.0, origin="BALL", ttl=5, decay=4.0))

    """_
    Encontrar el jugador del lado correcto de la red que está más cerca de la pelota, usando 
    distancia Manhattan. Solo cuando la pelota no esta esperando un receptor especifico.
    """
    def nearest_player(self):
        best = None
        # Valor arbitrariamente grande que garantiza que cualquier distancia real sea menor
        best_d = 9999
        # Definimos en que lado de la red está la pelota
        ball_side = "A" if self.y < self.court.net_row else "B"
        for p in self.court.agents:
            # Jugadores incorrectos son ignorados
            if p.team != ball_side:
                continue
            # Calcula distancia Manhattan entre jugador y pelota:
            # distancia = |x_jugador - x_pelota| + |y_jugador - y_pelota|, Ejemplo:
            # Pelota: (7, 2)
            # Jugador A1: (3, 1)
            # d = |3 - 7| + |1 - 2| = 4 + 1 = 5
            d = abs(p.x - self.x) + abs(p.y - self.y)
            # Actualiza el mejor candidato si este esta más cerca
            if d < best_d:
                best_d = d
                best = p
        # Devolvemos el jugador mas cercano y su distancia a la pelota
        return best, best_d

    # Calcula el destino del golpe y pone la pelota en movimiento
    def bounce_or_cross(self, hitter):
        # Golpea hacia abajo
        if hitter.team == "A":
            target_dir_y = 1
        else:
            # Golpea hacia arriba
            target_dir_y = -1
        # Nos guardamos los jugadores del equipo contrario
        opponents = [p for p in self.court.agents if p.team != hitter.team]
        # Caso especial sin oponentes (asigna centro de la pista)
        if len(opponents) == 0:
            target_x = self.court.width // 2
            target_y = hitter.y + target_dir_y
            raise ValueError("There are no opponents on the court — invalid configuration.")
        else:
            opponent_team = 'A' if hitter.team == 'B' else 'B'
            if opponent_team == 'A':
                # Calcula las filas forward/back del equipo A
                start = max(0, self.court.net_row - 2)
                forward_rows = list(range(start, self.court.net_row))
                back_rows = [r for r in range(0, self.court.net_row) if r not in forward_rows]
            else:
                # Calcula las filas forward/back del equipo B
                end = min(self.court.height, self.court.net_row + 2)
                forward_rows = list(range(self.court.net_row, end))
                back_rows = [r for r in range(self.court.net_row, self.court.height) if r not in forward_rows]
            # Ejemplo senzillo (pista 14x8, red en fila 4):
            # Equipo A forward rows: [2, 3]
            # Equipo A back rows: [0, 1]
            # Equipo B forward rows: [4, 5]
            # Equipo B back rows: [6, 7]
            
            # Selecciona aleatoriamente si el golpe va a zona forward o back
            zone = random.choice(['forward', 'back'])
            # Selecciona la lista de filas válidas según la zona elegida
            rows = forward_rows if zone == 'forward' else back_rows
            
            # Selecciona una columna cualquiera y una fila válida aleatoria dentro de la zona
            target_x = random.randint(0, self.court.width - 1)
            target_y = random.choice(rows) if len(rows) > 0 else (self.court.net_row if opponent_team == 'B' else self.court.net_row - 1)
            # receptor
            target = None
            # Buscamos un oponente que tenga el rol que coincida con la zona elegida
            for p in opponents:
                if getattr(p, 'role', None) == zone:
                    target = p
                    break
            # Si ningun oponente tiene el rol adecuado, elegimos uno aleatoriamente
            if target is None:
                target = random.choice(opponents)
            # Marcamos al receptor como "incoming" para que sepa que la pelota va hacia él, a los demas los ponemos a false
            # En player_agent.py, cada jugador puede comprobar if self.incoming: y decidir moverse hacia la pelota
            for a in self.court.agents:
                try:
                    a.incoming = False
                except Exception:
                    pass
            try:
                target.incoming = True
            except Exception:
                pass
            self.target_agent = target
            
            # Intento 1: Validamos que la celda destino sea accesible para el receptor
            if hasattr(target, 'can_enter') and not target.can_enter(int(target_x), int(target_y)):
                result = self._find_valid_cell_near(int(target_x), int(target_y), rows=rows)
                if result:
                    target_x, target_y = result
                else:
                    # Intento 2: Buscar cerca de posición actual del agente, sin restricción de zona
                    result = self._find_valid_cell_near(int(target.x), int(target.y), rows=None)
                    if result:
                        target_x, target_y = result
                    else:
                        # Fallback final: usar posición exacta del receptor
                        target_x = int(target.x)
                        target_y = int(target.y)
            # "Mejor que la pelota llegue a una celda válida (aunque no sea la ideal) que fallar completamente"
            
            # Guardamos las coordenadas destino finales
            self.target_x = int(target_x)
            self.target_y = int(target_y)
            # Copia la posicion actual de la pelota a las variables de punto flotante
            # (3,2) -> (3.0, 2.0)
            self.fx = float(self.x)
            self.fy = float(self.y)
            # Calcula el vector unitario desde la posición actual hasta el destino
            # Origen: (3.0, 2.0) Destino: (7, 5)
            # dx = 7.0 - 3.0 = 4.0  # ← 4 celdas a la derecha
            # dy = 5.0 - 2.0 = 3.0  # ← 3 celdas hacia abajo
            dx = float(self.target_x) - self.fx
            dy = float(self.target_y) - self.fy
            # Calcula la distancia euclidiana (real) al destino
            dist = (dx*dx + dy*dy) ** 0.5
            if dist == 0:
                self.vx, self.vy = 0.0, 0.0
            else:
                # Normalizar: calcula el vector unitario (longitud 1)
                ux = dx / dist
                uy = dy / dist
                # Aplicamos la velocidad para obtener el vector de velocidad
                self.vx = ux * self.speed
                self.vy = uy * self.speed
            self.moving = True
        # Devuelve el nombre del receptor y las coordenadas destino
        return (getattr(self.target_agent, 'name', None), self.target_x, self.target_y)

    # Ejecuta el movimiento de la pelota
    def move(self):
        # Comprueba si la pelota está en movimiento (si no, sale de la función)
        if not getattr(self, 'moving', False):
            return
        # Verifica que existan las coordenadas destino
        if not hasattr(self, 'target_x') or not hasattr(self, 'target_y'):
            return
        # Avanza la posición de la pelota según su velocidad
        self.fx += self.vx
        self.fy += self.vy
        # Limita y asegura que la pelota no salga de los límites de la pista
        self.fx = max(0.0, min(float(self.court.width - 1), self.fx))
        self.fy = max(0.0, min(float(self.court.height - 1), self.fy))
        # Convierte las coordenadas de punto flotante a enteras para la posición en la cuadrícula
        self.x = self.fx
        self.y = self.fy
        # Calcula la distancia restante al destino (si no ha llegado aún)
        rem_dx = float(self.target_x) - self.fx
        rem_dy = float(self.target_y) - self.fy
        # Calcula la distancia euclidiana restante
        rem_dist = (rem_dx*rem_dx + rem_dy*rem_dy) ** 0.5

        # Si la distancia restante es menor que la distancia que avanzaría en el próximo paso -> ha llegado a destino
        if rem_dist <= max(self.speed * 0.5, 0.01):
            self.fx = float(self.target_x)
            self.fy = float(self.target_y)
            self.x = float(self.target_x)
            self.y = float(self.target_y)
            self.moving = False
            # La pelota espera a ser golpeada de nuevo
            self.awaiting_hit = True
            # Reinicia el contador de espera
            self._await_ticks = 0
            try:
            # Elimina las variables de destino ya que ha llegado
                del self.target_x
                del self.target_y
            except Exception:
                pass

    # Engloba todas las acciones que la pelota realiza en cada tick (saque, vuelo, deteccion de golpe, logica de espera...)
    def step(self, global_tick):
        # Crea una tupla TOTA en el nodo actual de la pelota
        self.emit_ball_field()
        # Mientras no lleguemos a los 5 ticks (umbral), salimos sin hacer nada más
        self._tick_counter += 1
        if self._tick_counter < self.ticks_between_moves:
            return
        self._tick_counter = 0
        # Si no ha habido saque, no hay golpes previos, la pelota no se está moviendo y no está esperando un receptor:
        if not getattr(self, '_served', False) and len(self.hits) == 0 and not getattr(self, 'moving', False) and not getattr(self, 'awaiting_hit', False):
            # Jugadores que realizaran el saque: solo los jugadores con rol 'back'
            backs = [p for p in self.court.agents if getattr(p, 'role', None) == 'back']
            if len(backs) > 0:
                # Elije uno al azar para que realice el saque
                first = random.choice(backs)
                # Genera destino y recepción del saque, pone la pelota en movimiento
                info = self.bounce_or_cross(first)
                try:
                    tgt_name, tx, ty = info # Nos guargamos la informacion que nos devuelve la funcion en cada variable
                except Exception:
                    tgt_name, tx, ty = (None, None, None)
                # Registro del golpe en el historial
                entry = {
                    'tick': global_tick,
                    'hitter': first.name if first is not None else None,
                    'target': tgt_name,
                    'target_x': tx,
                    'target_y': ty,
                    'received': False,
                }
                self.hits.append(entry)
                self._served = True
                return
        HIT_DISTANCE = 2 # Si un jugador está a ≤ 2 celdas de la pelota, puede golpearla.
        hitter = None
        dist = None

        if getattr(self, 'moving', False):
            hitter = None
            dist = None
        else:
            # La pelota esta esperando ser golpeada y existe un receptor asignado
            if self.awaiting_hit and getattr(self, 'target_agent', None) is not None:
                candidate = self.target_agent
                # Calcular la distancia al receptor
                dist = abs(candidate.x - self.x) + abs(candidate.y - self.y)
                if dist == 0:
                    hitter = candidate
                else:
                    self._await_ticks += 1
                    # Si espera demasiado tiempo, (20) cancela la espera y sale
                    if self._await_ticks > self.AWAIT_TIMEOUT:
                        try:
                            if self.target_agent is not None:
                                self.target_agent.incoming = False
                        except Exception:
                            pass
                        self.target_agent = None
                        self.awaiting_hit = False
                        hitter = None
                        dist = None
            # Si no hay receptor asignado, busca el jugador más cercano
            else:
                hitter, dist = self.nearest_player()
        # Existe un golpeador válido y está lo suficientemente cerca para golpear la pelota
        if hitter is not None and dist is not None and dist <= HIT_DISTANCE:
            # Calcula el nuevo golpe y pone la pelota en movimiento
            info = self.bounce_or_cross(hitter)
            try:
                tgt_name, tx, ty = info
            except Exception:
                tgt_name, tx, ty = (None, None, None)
            entry = {
                'tick': global_tick,
                'hitter': hitter.name if hitter is not None else None,
                'target': tgt_name,
                'target_x': tx,
                'target_y': ty,
                'received': False,
            }
            self.hits.append(entry)
            # Si hay almenos 2 golpes en el historial, marcamos el anterior como recibido
            # Lógica: Si B2 era el destino del golpe anterior y ahora B2 es quien golpea, 
            #         significa que recibió el golpe correctamente.
            if len(self.hits) >= 2:
                prev = self.hits[-2]
                try:
                    if prev.get('target') is not None and prev.get('target') == entry.get('hitter'):
                        prev['received'] = True
                except Exception:
                    pass
            # Si esta esperando golpe, resetea ese estado
            if getattr(self, 'awaiting_hit', False):
                self.awaiting_hit = False
                self._await_ticks = 0
        # Llama al método para actualizar la posición de la pelota
        self.move()
    
    # Exporta el historial de golpes a un archivo CSV
    # Para cada golpe, guarda: tick, hitter, target, target_x, target_y, received
    # Para ejecutarlo correctamente: python3 main.py --mode tota --headless --ticks 200
    def dump_hits_csv(self, path="hits.csv"):
        import csv
        try:
            with open(path, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["tick", "hitter", "target", "target_x", "target_y", "received"])
                for row in self.hits:
                    try:
                        w.writerow([row.get('tick'), row.get('hitter'), row.get('target'), row.get('target_x'), row.get('target_y'), bool(row.get('received'))])
                    except Exception:
                        try:
                            w.writerow(list(row) + [False])
                        except Exception:
                            pass
        except Exception:
            pass