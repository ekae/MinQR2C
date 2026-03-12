import numpy as np
import networkx as nx
from scipy.spatial import Delaunay, ConvexHull


class DelaunayGraph:
    """
    Graph structure holding a Delaunay triangulation and its properties for the scaffold construction phase.
    
    References:
    - [paper1.pdf] Deploying 2-connected quantum networks... (Sripotchanart et al.)
    - Delaunay Triangulation as the scaffold for the 2-connected subgraph search.
    """
    def __init__(self, points):
        """
        Initialize the Delaunay triangulation scaffold from a set of points.

        :param points: NumPy array of (x, y) coordinates representing QCs (terminal nodes).
        """
        self.points = points
        self.tri = Delaunay(points)
        self.hull = ConvexHull(points)
        self.G = self._build_networkx_graph()

    def _build_networkx_graph(self):
        """
        Construct a NetworkX Graph G = (V, E) from the Delaunay triangulation.
        - V: Terminal nodes (ground QCs).
        - E: Edges (u, v) formed by the triangulation simplices.
        
        :return: Initialized NetworkX Graph.
        """
        G = nx.Graph()
        
        # Add ground nodes with ground-truth positions
        for i, pt in enumerate(self.points):
            G.add_node(str(i + 1), pos=(pt[0], pt[1]), type='ground_node')
            
        # Add triangulation edges
        for simplex in self.tri.simplices:
            # Nodes are indexed 1..n to match TSPLIB-like output
            u, v, w = [str(idx + 1) for idx in simplex]
            G.add_edge(u, v)
            G.add_edge(v, w)
            G.add_edge(w, u)
            
        return G

    def is_inside_hull(self, point):
        """
        Check if a given point is inside the terminal (ground QC) convex hull.
        Useful for pruning Steiner nodes or verifying feasibility.

        :param point: Coordinate tuple (x, y).
        :return: Boolean.
        """
        hull_delaunay = Delaunay(self.hull.points)
        return hull_delaunay.find_simplex(point) >= 0

    def get_hull_vertices(self):
        """
        Return the terminal nodes that form the convex hull of the ground network.
        - notation correspondence: ∂G (boundary nodes).

        :return: List of node labels.
        """
        return [str(v + 1) for v in self.hull.vertices]
