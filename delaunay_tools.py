<<<<<<< HEAD
import itertools

import numpy as np
import networkx as nx
from scipy.spatial import Delaunay, ConvexHull

from graph_tools import *
from collections import defaultdict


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

        G = finalize_graph_creation(G)      
            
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

def init_delaunay_graph_data(gen_points):
    """Create Delaunay triangulation graph from points and collect data.
    
    :param gen_points: Array of points   
    :return DLN: DelaunayGraph object
    :return pos: Dictionary of node positions
    """
    DLN = DelaunayGraph(gen_points)
    # DLN.G = finalize_graph_creation(DLN.G)      
    pos = get_pos(DLN.G)
    inserted_face_points = []
    edge_to_faces = defaultdict(set)
    face_to_edges = defaultdict(set)
    face_to_positions = {}

    bad_ear_bad_start = []
    no_ear_good_start = []

    def calc_centroid(A, B, C):
        """
        Compute the centroid of a triangle given its vertices.
        
        :param A: Coordinate tuple (x, y) for vertex A.
        :param B: Coordinate tuple (x, y) for vertex B.
        :param C: Coordinate tuple (x, y) for vertex C.
        :return: NumPy array representing the centroid (average of the coordinates).
        """
        x_g = (A[0] + B[0] + C[0]) / 3
        y_g = (A[1] + B[1] + C[1]) / 3
        return np.array([x_g, y_g])

    for voronoi_vertex_index, (idx_p1, idx_p2, idx_p3) in enumerate(
        DLN.tri.simplices + 1
    ):
        p1 = pos[str(idx_p1)]
        p2 = pos[str(idx_p2)]
        p3 = pos[str(idx_p3)]

        tmp_face_pos = ()

        tmp_face_pos = calc_centroid(p1, p2, p3)

        # Label Steiner nodes
        tmp_face_label = f"F{len(inserted_face_points)}"
        inserted_face_points.append(tmp_face_pos)
        face_to_positions[tmp_face_label] = tmp_face_pos

        for edge in list(
            itertools.combinations(
                (str(idx_p1), str(idx_p2), str(idx_p3)), 2
            )
        ):
            if (edge[0], edge[1]) in edge_to_faces:
                DLN.G.add_edge(edge[0], edge[1])
                edge_to_faces[(edge[0], edge[1])].add(tmp_face_label)
                face_to_edges[tmp_face_label].add((edge[0], edge[1]))
            elif (edge[1], edge[0]) in edge_to_faces:
                DLN.G.add_edge(edge[1], edge[0])
                edge_to_faces[(edge[1], edge[0])].add(tmp_face_label)
                face_to_edges[tmp_face_label].add((edge[1], edge[0]))
            else:
                DLN.G.add_edge(edge[0], edge[1])
                edge_to_faces[edge].add(tmp_face_label)
                face_to_edges[tmp_face_label].add(edge)       
    
    return DLN, pos, face_to_positions, face_to_edges, edge_to_faces

def calc_circumcenter(A, B, C):
    """
    Compute the circumcenter of a triangle given its vertices.
    
    :param A: Coordinate tuple (x, y) for vertex A.
    :param B: Coordinate tuple (x, y) for vertex B.
    :param C: Coordinate tuple (x, y) for vertex C.
    :return: NumPy array representing the circumcenter.
    """
    # Convert to numpy arrays for easier calculations
    A, B, C = np.array(A), np.array(B), np.array(C)
    
    # Calculate vectors
    D = 2 * (A[0] * (B[1] - C[1]) + B[0] * (C[1] - A[1]) + C[0] * (A[1] - B[1]))
    
    Ux = ((A[0]**2 + A[1]**2) * (B[1] - C[1]) + (B[0]**2 + B[1]**2) * (C[1] - A[1]) + (C[0]**2 + C[1]**2) * (A[1] - B[1])) / D
    Uy = ((A[0]**2 + A[1]**2) * (C[0] - B[0]) + (B[0]**2 + B[1]**2) * (A[0] - C[0]) + (C[0]**2 + C[1]**2) * (B[0] - A[0])) / D
    
    return np.array([Ux, Uy])
=======
import graph_tools

import numpy as np
import math
import networkx as nx
from scipy.stats import norm, rankdata
from scipy.spatial import distance, Delaunay, ConvexHull
from collections import Counter
from shapely import *

class DelaunayGraph:
    """
    Class that holds the Delaunay graph and some relevant properties.

    Parameters
    ----------
    graph (Networkx Graph): NetworkX undirected graph.

    Attributes
    ----------
    graph : networkx.Graph
        Graph object representing the network.
    """
    def __init__(self, points):
        self.tri = Delaunay(points)
        self.simplices_based_one = self.tri.simplices + 1
        self.G = nx.Graph()
        self.tri_ext_nodes_count = {}
        self.hull = ConvexHull(points)  # Compute convex hull
        self.hull_based_one = self.hull.vertices + 1
        
        for simplex in self.simplices_based_one: # Adding nodes
            # Add node from simplex
            self.G.add_nodes_from(simplex)
        
        # for simplex in self.tri.simplices: # Adding edges and nodes
        #     # Add edges for each triangle (simplex)
        #     edges = [
        #         (simplex[0], simplex[1]),
        #         (simplex[1], simplex[2]),
        #         (simplex[2], simplex[0])
        #     ]
        #     self.G.add_edges_from(edges)

        # Add positions for visualization
        for i, point in enumerate(points):
            # print(i,point)
            # if(i==169 or i==170):
            #     print(list(G.nodes()))
            node_id = i + 1
            if self.G.has_node(node_id):
                self.G.nodes[node_id]['pos'] = point
            else:
                print(f"Warning: Node {node_id} at {point} was skipped by Delaunay.")
            # self.G.nodes[node_id]['type'] = 'repeater_node'
            
    def filter_internal_circumcenters(self, circumcenters):
        """Keep only circumcenters inside the convex hull"""
        return np.array([c for c in circumcenters if self.is_inside_hull(c)])

    def is_inside_hull(self, point):
        """Check if a point is inside the convex hull"""
        hull_delaunay = Delaunay(self.hull.points)  # Use Delaunay for inside-check
        return hull_delaunay.find_simplex(point) >= 0  # -1 means outside
>>>>>>> aaa8e7ef6425ba138f825ca58694d14ec7aee388
