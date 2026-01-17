class SimulationEngine:
    def __init__(self, court, agents, ball, network):
        self.court = court
        self.agents = agents
        self.ball = ball
        self.network = network
        self.tick = 0
        self.is_running = True

    # Ejecuta un tick de simulación
    def step(self):
        if not self.is_running:
            return

        self.tick += 1
        
        for agent in self.agents:
            # Cada player_agent realiza su logica para este tick
            agent.step(self.tick)

        # Actualiza la lógica del objeto pelota para este tick 
        self.ball.step(self.tick)
        
        
        self.network.propagate_all()
        """
        Ejecuta el mecanismo TOTA sobre todos los nodos: 
        primero aggregate() en cada nodo (consolidar/filtrar tuplas) y luego 
        propagate() en cada nodo (decrementar ttl/value y copiar tuplas a vecinos).
        """