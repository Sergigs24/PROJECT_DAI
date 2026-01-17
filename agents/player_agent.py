from core.Tuple import Tuple
import random
import csv

class PlayerAgent:
    def __init__(self, name, team, x, y, court, move_delay=1, use_presence=True, role="back"):
        self.name = name
        self.team = team
        self.x = x
        self.y = y
        self.court = court
        self.history = []
        self.presence_value = 10.0 
        self.use_presence = use_presence
        self.preferred_x = x
        self.preferred_y = y
        self.role = role
        
        # Crea puntos de patrullaje (lugares donde se va a parar aleatoriamente)
        # Usa seed del nombre para que siempre salgan los mismos puntos
        import random as _rnd
        seed = sum(ord(c) for c in name)
        rnd = _rnd.Random(seed)
        
        # Calcula el rango de filas donde puede patrullar según su equipo
        x_min, x_max = 0, self.court.width - 1
        if team == 'A':
            # Equipo A: filas de su mitad (0 a net_row-1)
            y_min, y_max = 0, self.court.net_row - 1
        else:
            # Equipo B: filas de su mitad (net_row a height-1)
            y_min, y_max = self.court.net_row, self.court.height - 1

        # Crea 2 puntos aleatorios dentro del rango permitido para el equipo
        self.patrol_points = []
        for i in range(2):
            px = rnd.randint(x_min, x_max)
            py = rnd.randint(y_min, y_max)
            self.patrol_points.append((px, py))
        
        # Control de patrullaje
        self._patrol_index = 0
        
        # Control de velocidad: espera este número de ticks entre movimientos
        self.move_delay = move_delay
        self._move_counter = 0

    def _zone_rows(self):
        # Devuelve qué filas son forward (cerca de la red) y back (lejos de la red)
        if self.team == 'A':
            # Equipo A (arriba): forward = las 2 filas más cercanas a la red (arriba)
            start = max(0, self.court.net_row - 2)
            forward_rows = list(range(start, self.court.net_row))
            back_rows = [r for r in range(0, self.court.net_row) if r not in forward_rows]
        else:
            # Equipo B (abajo): forward = las 2 filas más cercanas a la red (abajo)
            end = min(self.court.height, self.court.net_row + 2)
            forward_rows = list(range(self.court.net_row, end))
            back_rows = [r for r in range(self.court.net_row, self.court.height) if r not in forward_rows]
        return forward_rows, back_rows

    def position(self):
        # Retorna la posición actual del jugador como tupla (x, y)
        return (self.x, self.y)

    def emit_presence_pressure(self):
        # Aviso a los otros: "aquí estoy yo, no me choquéis"
        # Los otros lo sienten y se apartan (si está activado)
        if not getattr(self, "use_presence", True):
            return
        # Meto un mensaje en el nodo de mi posición actual
        node = self.court.node_at(self.x, self.y)
        # El mensaje dice: "estoy aquí con intensidad 10, me desaparece en 3 ticks"
        node.add_tuple(Tuple("presence", self.presence_value, self.name, ttl=3, decay=1.5))

    def perceive_node_scores(self, nx, ny):
        # Leo el nodo (nx, ny) y extrae cuánta "información" hay: balón, compañeros, reclamaciones
        node = self.court.node_at(nx, ny)
        if node is None:
            return None
        
        # Preparo 4 contadores para guardar lo que encuentre
        score = {
            "presence_team": 0.0,  # Hay compañeros aquí?
            "ball": 0.0,           # Hay balón aquí?
            "claim_team": 0.0,     # Mis compañeros lo reclaman?
            "claim_self": 0.0      # Yo lo reclamo?
        }

        # Recorro todos los mensajes TOTA en el nodo
        for t in node.tuples:
            if t.t_type == "presence":
                # Presencia: si es de un compañero, acumulo su intensidad
                if not getattr(self, "use_presence", True):
                    continue
                if t.origin.startswith(self.team) and t.origin != self.name:
                    score["presence_team"] += t.value

            elif t.t_type == "ball":
                # Balón: acumulo toda la señal que encuentre
                score["ball"] += t.value
            elif t.t_type == "claim_ball":
                # Reclamación: diferencia entre compañeros y yo
                if t.origin.startswith(self.team) and t.origin != self.name:
                    score["claim_team"] += t.value
                if t.origin == self.name:
                    score["claim_self"] += t.value
        return score

    def neighbors_coords(self):
        # Calcula 4 movimientos posibles (arriba, abajo, izq, der) respetando mi rol
        opts = []
        if self.x > 0: opts.append((self.x-1, self.y))
        if self.x < self.court.width - 1: opts.append((self.x+1, self.y))
        if self.y > 0: opts.append((self.x, self.y-1))
        if self.y < self.court.height - 1: opts.append((self.x, self.y+1))

        forward_rows, back_rows = self._zone_rows()

        # Filtro: elimino movimientos que no me permite mi rol
        filtered = []
        for (nx, ny) in opts:
            if self.role == 'forward':
                # Forward: solo puedo ir a filas forward
                if ny not in forward_rows:
                    continue
            else:
                # Back: no puedo ir a filas forward
                if ny in forward_rows:
                    continue

            filtered.append((nx, ny))

        return filtered

    def can_enter(self, nx, ny):
        # Comprueba si puedo ir a (nx, ny) - si supera todas las validaciones devuelve True
        
        # 1. ¿Está dentro de los límites del campo? Si no, no puedo ir
        if nx < 0 or nx >= self.court.width or ny < 0 or ny >= self.court.height:
            return False

        # 2. ¿Puedo cruzar la red? Cada equipo tiene su mitad del campo
        # Equipo A no puede pasar hacia abajo (no puede entrar en net_row o más)
        if self.team == 'A' and ny >= self.court.net_row:
            return False
        # Equipo B no puede pasar hacia arriba (no puede entrar en menos de net_row)
        if self.team == 'B' and ny < self.court.net_row:
            return False

        # 3. ¿Mi rol tiene permiso para esta zona? Calculo qué filas me corresponden
        if self.team == 'A':
            start = max(0, self.court.net_row - 2)
            forward_rows = list(range(start, self.court.net_row))
            back_rows = [r for r in range(0, self.court.net_row) if r not in forward_rows]
        else:
            end = min(self.court.height, self.court.net_row + 2)
            forward_rows = list(range(self.court.net_row, end))
            back_rows = [r for r in range(self.court.net_row, self.court.height) if r not in forward_rows]

        # Compruebo si la fila destino es la que me corresponde según mi rol
        if self.role == 'forward':
            return ny in forward_rows  # Si soy forward, solo puedo ir a filas forward
        else:
            return ny in back_rows     # Si soy back, solo puedo ir a filas back

    def compute_heuristic(self, nx, ny):
        # Calculo puntuación de (nx, ny): BAJO=bueno, ALTO=malo
        # Sumo: repulsión (compañeros) + atracción (balón) + preferencia (posición habitual) + agruparse
        
        s = self.perceive_node_scores(nx, ny)
        if s is None:
            return float("inf")

        ball_intensity = s["ball"]
        claim_team = s.get("claim_team", 0.0)

        # Pesos base: cuánto importa cada factor
        REPULSION_WEIGHT = 3.0   # Evito compañeros
        ATTRACTION_WEIGHT = -10.0 # Atraído por el balón

        # Si compañeros ya reclaman, menos me interesa
        if claim_team > 0.0:
            ball_intensity = ball_intensity * 0.25

        # Forward vs Back: prioridades diferentes
        if self.role == 'forward':
            # Forward: ATAQUE! Balón > todo
            PREF_WEIGHT = 0.15
            ATTRACTION_WEIGHT = -14.0
            CLUSTER_WEIGHT = 5.0
        else:
            # Back: DEFENSA! Mantén posición habitual
            PREF_WEIGHT = 0.6
            ATTRACTION_WEIGHT = -8.0
            CLUSTER_WEIGHT = 8.0

        # Distancia a mi posición habitual
        pref_dist = abs(nx - self.preferred_x) + abs(ny - self.preferred_y)

        # Cuántos compañeros hay cerca (evito agruparme)
        density = 0.0
        for p in self.court.agents:
            if p is self:
                continue
            d = abs(p.x - nx) + abs(p.y - ny)
            if d <= 3:
                density += 1.0 / (d + 0.5)

        # FÓRMULA: suma ponderada de 4 factores
        h = (REPULSION_WEIGHT * s["presence_team"]) + (ATTRACTION_WEIGHT * ball_intensity) + (PREF_WEIGHT * pref_dist) + (CLUSTER_WEIGHT * density)
        return h

    def is_claiming_ball(self):
        # ¿Tengo un reclamo activo del balón? Miro si hay un mensaje mío en el nodo del balón
        try:
            bx, by = self.court.ball.position()
        except Exception:
            return False

        node = self.court.node_at(bx, by)
        if node is None:
            return False

        # Busco si algún tuple de reclamación es mío
        for t in node.tuples:
            if t.t_type == 'claim_ball' and t.origin == self.name:
                return True
        return False

    def owns_ball_cell(self, bx, by):
        # ¿Tengo derecho a pelear por balón en (bx, by)?
        # Compruebo: 1) está en mi lado?, 2) mi rol tiene acceso a esa zona?
        
        if bx is None or by is None:
            return False
        
        # Primero: ¿está en mi lado (no pasó la red)?
        if self.team == 'A' and by >= self.court.net_row:
            return False
        if self.team == 'B' and by < self.court.net_row:
            return False

        # Segundo: ¿mi rol puede acceder a esa fila?
        if self.team == 'A':
            start = max(0, self.court.net_row - 2)
            forward_rows = list(range(start, self.court.net_row))
            back_rows = [r for r in range(0, self.court.net_row) if r not in forward_rows]
        else:
            end = min(self.court.height, self.court.net_row + 2)
            forward_rows = list(range(self.court.net_row, end))
            back_rows = [r for r in range(self.court.net_row, self.court.height) if r not in forward_rows]

        # Retorno True solo si mi rol tiene acceso a esa fila
        if by in forward_rows:
            return self.role == 'forward'
        if by in back_rows:
            return self.role == 'back'
        return False

    def attempt_claim_ball(self):
        # Intento reclamar el balón emitiendo un mensaje si cumplo 3 condiciones
        
        CLAIM_DISTANCE = 3
        CLAIM_VALUE = 1.0
        CLAIM_TTL = 4

        # 1. ¿Existe balón?
        if not hasattr(self.court, 'ball') or self.court.ball is None:
            return

        ball = self.court.ball
        if ball is None:
            return

        bx, by = ball.x, ball.y
        
        # 2. ¿Es una zona donde puedo reclamar (mi rol + mi lado)?
        if not self.owns_ball_cell(bx, by):
            return

        # 3. ¿Estoy lo bastante cerca (máx 6 celdas)?
        d = abs(self.x - bx) + abs(self.y - by)
        if d > 6:
            return

        # OK, emito mensaje de reclamación desde mi posición actual
        node = self.court.node_at(self.x, self.y)
        node.add_tuple(Tuple('claim_ball', CLAIM_VALUE, self.name, ttl=CLAIM_TTL, decay=0.0))

    def decide_move(self):
        # Decide el siguiente movimiento usando una máquina de estados compleja
        # Retorna (nx, ny) con el mejor movimiento según el estado del juego
        # Prioridad: reclamar balón > responder hit > patrullaje > exploración heurística
        
        # Genera candidatos: vecinos válidos + posición actual
        candidates = self.neighbors_coords() + [(self.x, self.y)]
        
        # Intenta obtener estado del balón de forma segura
        try:
            ball = self.court.ball
            target_agent = getattr(ball, 'target_agent', None)  # ¿Quién fue asignado a golpear?
            moving = getattr(ball, 'moving', False)             # ¿Se está moviendo?
            bx, by = ball.position()
        except Exception:
            # Si hay error, asume que no hay balón
            ball = None
            target_agent = None
            moving = False
            bx, by = (None, None)

        # CASO 1: Alguien fue designado para golpear el balón
        # En este caso: El sistema asignó a un jugador para dar el siguiente golpe
        # - Si Tú eres el designado: acércate al balón lo máximo posible
        # - Si NO eres tú: quédate quieto para no entorpecer
        try:
            if target_agent is not None:
                # Si no soy yo, retrocedo y espero
                if self is not target_agent:
                    return (self.x, self.y)
                # Si soy yo, intento llegar al balón
                else:
                    # Obtiene posición destino del balón en su trayectoria esperada
                    dest_x = getattr(ball, 'target_x', None)
                    dest_y = getattr(ball, 'target_y', None)
                    if dest_x is None or dest_y is None:
                        try:
                            dest_x, dest_y = ball.position()
                        except Exception:
                            dest_x, dest_y = (self.x, self.y)

                    # Busca el movimiento que me acerca más a (dest_x, dest_y)
                    best = (self.x, self.y)
                    best_d = abs(self.x - dest_x) + abs(self.y - dest_y)
                    for (nx, ny) in candidates:
                        if not self.can_enter(nx, ny):
                            continue
                        d = abs(nx - dest_x) + abs(ny - dest_y)
                        if d < best_d:
                            best_d = d
                            best = (nx, ny)
                    return best
        except Exception:
            pass

        # CASO 2: Evita bloquear el camino de tu compañero 
        # En este caso: Tu compañero forward está designado para atacar
        # - Los jugadores back se apartan para no interferir en su movimiento
        try:
            # Si compañero forward fue asignado a golpear, yo (back) me aparto
            if target_agent is not None and target_agent.team == self.team and getattr(target_agent, 'role', None) == 'back' and self.role == 'forward':
                return (self.x, self.y)
        except Exception:
            pass

        # CASO 3: Espera coordinada después de recibir 
        # En este caso: El balón acaba de ser recibido y alguien del equipo fue designado
        # - Todos los demás compañeros se quedan quietos, permitiendo que el designado ataque
        try:
            # Si el balón espera a ser golpeado y hay alguien designado,
            # otros compañeros del equipo se quedan quietos
            if getattr(ball, 'awaiting_hit', False) and target_agent is not None:
                if self.team == target_agent.team and self is not target_agent:
                    return (self.x, self.y)
        except Exception:
            pass

        # CASO 4: Patrullaje defensivo (cuando no hay acción) 
        # En este caso: El balón no se está moviendo, nadie tiene que golpear, y el balón no está en tu zona
        # - Patrullas entre los puntos de guardia asignados (alternando entre ellos)
        # - Te mueves hacia el siguiente punto de patrullaje
        if not moving and target_agent is None and not self.owns_ball_cell(bx, by):
            # Si no hay acción del balón, patrulla entre puntos de guardia
            if len(self.patrol_points) > 0:
                # Obtiene punto de patrullaje actual
                wp = self.patrol_points[self._patrol_index]
                # Si llegó al punto, avanza al siguiente
                if (self.x, self.y) == wp:
                    self._patrol_index = (self._patrol_index + 1) % len(self.patrol_points)
                    wp = self.patrol_points[self._patrol_index]

                # Busca movimiento que acerca más al punto de patrullaje
                best = (self.x, self.y)
                best_d = abs(self.x - wp[0]) + abs(self.y - wp[1])
                for (nx, ny) in candidates:
                    if not self.can_enter(nx, ny):
                        continue
                    d = abs(nx - wp[0]) + abs(ny - wp[1])
                    if d < best_d:
                        best_d = d
                        best = (nx, ny)
                return best

        # CASO 5: Persigue el balón si fuiste designado 
        # En este caso: El balón está en movimiento y Tú fuiste designado para interceptarlo
        # - Sigues la trayectoria esperada del balón para alcanzarlo en el mejor punto
        try:
            # Si el balón se está moviendo y tú fuiste designado, sigue su trayectoria esperada
            if getattr(ball, 'moving', False) and target_agent is self:
                dest_x = getattr(ball, 'target_x', None)
                dest_y = getattr(ball, 'target_y', None)
                if dest_x is None or dest_y is None:
                    dest_x, dest_y = ball.x, ball.y
                # Acercarse al destino esperado
                best = (self.x, self.y)
                best_d = abs(self.x - dest_x) + abs(self.y - dest_y)
                for (nx, ny) in candidates:
                    if not self.can_enter(nx, ny):
                        continue
                    d = abs(nx - dest_x) + abs(ny - dest_y)
                    if d < best_d:
                        best_d = d
                        best = (nx, ny)
                return best
        except Exception:
            pass

        # CASO 6: Espera mientras tu compañero persigue el balón
        # En este caso: El balón está en movimiento y tu compañero del equipo fue designado
        # - Tú esperas quieto para no interferir mientras él persigue el balón
        try:
            # Re-valida estado del balón para este caso
            ball = self.court.ball
            target_agent = getattr(ball, 'target_agent', None)
            moving = getattr(ball, 'moving', False)
        except Exception:
            ball = None
            target_agent = None
            moving = False

        # Si el balón se mueve y hay alguien designado del mismo equipo, espero
        if moving and target_agent is not None:
            if self.team == target_agent.team:
                if self is not target_agent:
                    return (self.x, self.y)

        # CASO 7: Acércate al balón si está en tu zona 
        # En este caso: El balón está parado en tu zona de responsabilidad
        # - Te acercas lo máximo posible para estar listo para atacar o defender
        try:
            bx, by = self.court.ball.position()
        except Exception:
            bx, by = None, None

        # Si el balón está en mi zona de control, intento acercarme
        if bx is not None and self.owns_ball_cell(bx, by):
            best = (self.x, self.y)
            best_d = abs(self.x - bx) + abs(self.y - by)
            for (nx, ny) in candidates:
                if not self.can_enter(nx, ny):
                    continue
                d = abs(nx - bx) + abs(ny - by)
                if d < best_d:
                    best_d = d
                    best = (nx, ny)
            return best

        # CASO 8: Movimiento aleatorio (pequeña variedad)
        # En este caso: El balón no se mueve, nadie tiene que golpear, y decides moverte al azar
        # - Con 12% de probabilidad, te mueves a una posición aleatoria (para no ser predecible)
        # - Si no entra en esa probabilidad, pasas al siguiente caso
        try:
            ball = self.court.ball
            target_agent = getattr(ball, 'target_agent', None)
            moving = getattr(ball, 'moving', False)
        except Exception:
            target_agent = None
            moving = False

        # Si no hay acción, a veces elige movimiento aleatorio (para variedad)
        if not moving and target_agent is None:
            if random.random() < 0.12:  # 12% probabilidad de movimiento exploratorio
                if len(candidates) > 0:
                    choice = random.choice(candidates)
                    nx, ny = choice
                    if not self.can_enter(nx, ny):
                        return (self.x, self.y)
                    return choice
        
        # CASO 9: Heurística inteligente (movimiento por defecto)
        # En este caso: Ninguno de los 8 casos anteriores aplica (fallback final)
        # - Calcula la mejor posición según: atracción al balón + repulsión de compañeros + preferencia de zona
        # - Elige el movimiento que minimiza la distancia ponderada (mejor jugada ofensiva/defensiva)
        # Si nada de lo anterior aplica, elige movimiento con mejor heurística
        best = (self.x, self.y)
        best_score = float("inf")

        for (nx, ny) in candidates:
            if not self.can_enter(nx, ny):
                continue

            # Calcula heurística (atracción/repulsión)
            score = self.compute_heuristic(nx, ny)

            # Elige el que minimiza la heurística
            if score < best_score:
                best_score = score
                best = (nx, ny)

        return best

    def step(self, tick):
        # Un paso de juego: actualizo mi estado y me muevo si es hora
        
        self._move_counter += 1
        
        # Si no he esperado suficientes ticks, me quedo donde estoy
        if self._move_counter < self.move_delay:
            self.emit_presence_pressure()  # Pero aviso que estoy aquí
            self.history.append((tick, self.name, self.team, self.x, self.y))
            return
        
        self._move_counter = 0  # Reinicio el contador

        # Intento reclamar el balón
        try:
            self.attempt_claim_ball()
        except Exception:
            pass

        # Decido a dónde voy
        nx, ny = self.decide_move()
        self.x, self.y = nx, ny
        
        # Aviso a otros que estoy aquí
        self.emit_presence_pressure()
        # Guardo en mi historial
        self.history.append((tick, self.name, self.team, self.x, self.y))

    def dump_history_csv(self, path="positions.csv"):
        # Guardo todo mi historial en un CSV para analizar después
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["tick","player","team","x","y"])
            for row in self.history:
                writer.writerow(row)