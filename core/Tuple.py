class Tuple:
    def __init__(self, t_type, value, origin, ttl=5, decay=1.0):
        self.t_type = t_type     
        self.value = float(value)
        self.origin = origin
        self.ttl = int(ttl)
        self.decay = float(decay)

    def copy_tuple(self):
        return Tuple(self.t_type, self.value, self.origin, self.ttl, self.decay)
    """"
    - t_type -> Tipo de la tupla (cadena que identifica el tipo de información).
    - value -> Valor de la tupla (fuerza o intensidad).
    - origin -> Identificador del nodo que creó la tupla.
    - ttl -> Limita cuántos saltos puede dar la tupla (alcance en hops/Manhattan distance).
    - decay -> Cuánto se reduce el valor de la tupla en cada salto (en 1).
    
    """