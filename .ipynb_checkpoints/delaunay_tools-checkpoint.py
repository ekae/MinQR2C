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