from core.Tuple import Tuple

class Node:
    def __init__(self, id, x, y):
        self.id = id
        self.x = x
        self.y = y
        self.tuples = []
        self.neighbors = []

    def add_neighbor(self, node):
        if node not in self.neighbors:
            self.neighbors.append(node)

    def add_tuple(self, t: Tuple):
        self.tuples.append(t)

    def aggregate(self):
        aggregated = {}
        for t in self.tuples:
            key = (t.t_type, t.origin)
            if key not in aggregated or aggregated[key].value < t.value:
                aggregated[key] = t
        self.tuples = list(aggregated.values())
    
    """"
    Mantiene una sola tupla por (tipo, origen): conserva la de mayor valor y descarta duplicados.
    TOTA puede producir múltiples copias de la misma información por caminos 
    distintos, sin aggregate() la cantidad de tuplas crecería exponencialmente con el 
    tiempo.
    """

    def propagate(self):
        new_local = []
        for t in self.tuples:
            if t.ttl > 0 and t.value > 0.0:
                t.ttl -= 1
                t.value = max(0.0, t.value - t.decay)
                
                for n in self.neighbors:
                    newt = t.copy_tuple()
                    n.add_tuple(newt)
                new_local.append(t)
        self.tuples = new_local
        
    """
    Hace que las tuplas se muevan por los nodos, su objetivo es aplicarles las reglas
    de vida y atenuación (TTL y decay),  y enviar copias de esas tuplas a todos los nodos
    vecinos para que la información se propague por la red en los ticks sucesivos. 
    """
        