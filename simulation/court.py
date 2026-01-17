from core.node import Node

class Court:
    def __init__(self, width, height, net_row=None):
        self.width = width
        self.height = height
        self.nodes = [] 
        self.grid = [] 
        self.ball = None
        self.agents = []

        # Calcula la fila de la red
        self.net_row = net_row if net_row is not None else height // 2 
        # Crea los nodos y los conecta 
        self._build_grid()

    def _build_grid(self):
        for y in range(self.height):
            row = []
            # Crea todos los nodos de la pista (x,y)
            # x -> columnas, y -> filas
            for x in range(self.width):
                node = Node(id=f"{x},{y}", x=x, y=y)
                row.append(node)
                self.nodes.append(node)
            self.grid.append(row)

        for y in range(self.height):
            for x in range(self.width):
                node = self.grid[y][x]
                # Asignacion de sus 4 vecinos para cada nodo (x,y)
                if x > 0:
                    node.add_neighbor(self.grid[y][x-1])
                if x < self.width - 1:
                    node.add_neighbor(self.grid[y][x+1])

                if y > 0:
                    node.add_neighbor(self.grid[y-1][x])
                if y < self.height - 1:
                    node.add_neighbor(self.grid[y+1][x])
    """"          
    Ejemplos de vecinos para algunas celdas:
    (0, 0): -> [(1, 0), (0, 1)]
    (3, 2): -> [(2, 2), (4, 2), (3, 1), (3, 3)]
    (7, 4): -> [(6, 4), (8, 4), (7, 3), (7, 5)]
    (13, 7): -> [(12, 7), (13, 6)]
    """
    # Valida si las coordenadas estan dentro de la pista y devuelve el nodo correspondiente
    def node_at(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
        return None