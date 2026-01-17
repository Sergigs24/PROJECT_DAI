class Network:
    def __init__(self, nodes):
        self.nodes = nodes

    def propagate_all(self):
        for n in self.nodes:
            n.aggregate()
        for n in self.nodes:
            n.propagate()
    """
    agregación y propagación de tuplas entre nodos.
    aggregate() en todos los nodos para consolidar tuplas locales.
    propagate() en todos los nodos para enviar copias a los vecinos.
    """
    