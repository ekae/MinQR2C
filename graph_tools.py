import numpy as np
import math
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.patches import Circle


def finalize_graph_creation(G, graph_side_length=1.0, scale_pos=False):
    """
    Standardize the graph G by assigning node types, coordinates, and edge lengths.
    Follows TSPLIB-like node labeling and coordinate mapping.

    :param G: NetworkX Graph object.
    :param end_node_mode: Mode for selecting terminal nodes ("4corners" or "convexhull").
    :param graph_side_length: Scaling factor for coordinates.
    :param scale_pos: Whether to apply the side length scaling to the 'pos' attribute.
    :return: Standardized NetworkX Graph G.
    """
    # Relabel nodes to strings for consistency
    mapping = {node: str(node) for node in G.nodes() if not isinstance(node, str)}
    G = nx.relabel_nodes(G, mapping)
    
    # Assign default types
    for node in G.nodes():
        if 'type' not in G.nodes[node]:
            G.nodes[node]['type'] = 'unknown_node'
    
    # Scale coordinates if requested
    if scale_pos:
        for node in G.nodes():
            pos = G.nodes[node]['pos']
            G.nodes[node]['pos'] = (pos[0] * graph_side_length, pos[1] * graph_side_length)
    
    # Compute edge lengths (EUC_2D convention)
    G = compute_dist_cartesian(G)
    
    return G

def compute_dist_cartesian(G):
    """
    Compute Euclidean distances (EUC_2D) for all edges in G based on 'pos'.
    
    :param G: NetworkX Graph object.
    :return: G with 'length' attribute on edges.
    """
    for u, v in G.edges():
        pos_u = G.nodes[u]['pos']
        pos_v = G.nodes[v]['pos']
        # Euclidean distance rounded to 5 decimals as per legacy behavior
        dist = round(math.dist(pos_u, pos_v), 5)
        G.edges[u, v]['length'] = dist
    return G

def get_pos(G):
    """
    Get the positions of the nodes in the graph for visualization or further processing.

    :return: Dictionary mapping node labels to (x, y) coordinates.
    """
    return nx.get_node_attributes(G, 'pos')

def dist(graph, node_a, node_b):
    """
    Calculate the Euclidean distance between two nodes in the graph.
            
    :param graph: NetworkX Graph object.
    :param node_a: Label of the first node.
    :param node_b: Label of the second node.
    :return: Euclidean distance rounded to 5 decimal places.
    """
    dx = np.abs(graph.nodes[node_a]['pos'][0] - graph.nodes[node_b]['pos'][0])
    dy = np.abs(graph.nodes[node_a]['pos'][1] - graph.nodes[node_b]['pos'][1])
    dist = np.round(np.sqrt(np.square(dx) + np.square(dy)), 5)
    return dist

def draw_graph(G, title="", disc_size=1.0, chosen_edges=None, extra_points=None, extra_discs=None, extra_discs_layers=1):
    """
    A professional visualization tool for the network graph G.
    Displays terminal nodes with extra nodes and communication radii.

    :param G: NetworkX Graph.
    :param title: Plot title.
    :param disc_size: Radius R for communication coverage discs.
    :param chosen_edges: List of edges (u, v) to highlight.
    :param extra_points: List or dictionary of coordinates for extra nodes.
    :param extra_discs: List of coordinates for extra coverage discs.
    :param extra_discs_layers: Number of concentric layers for the discs.
    """
    pos = get_pos(G)
    
    fig, ax = plt.subplots(figsize=(10, 10))
    
                               
    # Draw  Nodes
    nx.draw_networkx_nodes(G, pos, nodelist=G.nodes(), node_size=300, 
                            node_color='white', edgecolors='black', label="Ground Node")

    # Draw Standard Edges
    nx.draw_networkx_edges(G, pos, width=0.5, alpha=0.5)
    
    # Highlight Edges
    if chosen_edges:
        nx.draw_networkx_edges(G, pos, edgelist=chosen_edges, edge_color="#2CBAFA", width=2.5)

    # Draw Extra Points
    if extra_points:
        if isinstance(extra_points, dict):
            # Handle Dictionary: { 'name': [x, y] }
            for name, coords in extra_points.items():
                ax.scatter(*coords, s=150, edgecolor='b', facecolor='none', marker='^')
                plt.text(coords[0], coords[1], name, fontsize=12, color='red')

        elif isinstance(extra_points, list):
            # Handle List: [[x1, y1], [x2, y2]]
            for point in extra_points:
                ax.scatter(*point, s=50, edgecolor='b', facecolor='b', marker='s')
            
    # Draw coverage Discs
    if extra_discs:
        for disc_center in extra_discs:
            for i in range(extra_discs_layers):
                circle = Circle(disc_center, radius=disc_size*(i+1), edgecolor='blue', facecolor='none', linestyle='--', alpha=0.3)
                ax.add_patch(circle)

    ax.set_title(title)
    ax.set_aspect('equal')
    plt.legend()
    plt.tight_layout()
    plt.show()


def import_tsplib_file(filepath):
    """
    Import node coordinates from a TSPLIB .tsp file.
    
    :param filepath: Path to the .tsp file.
    :return: List of (x, y) tuples.
    """
    coords = []
    with open(filepath, 'r') as f:
        in_node_section = False
        for line in f:
            line = line.strip()
            if line.startswith("NODE_COORD_SECTION"):
                in_node_section = True
                continue
            if line.startswith("EOF") or line.startswith("-1"):
                break
            if in_node_section:
                parts = line.split()
                if len(parts) >= 3:
                    coords.append((float(parts[1]), float(parts[2])))
    return coords


def write_tsplib_graph(G, name="network", filepath="output.tsp"):
    """
    Export the graph coordinates to a TSPLIB compatible file.
            
    :param G: NetworkX Graph object.
    :param name: Name of the problem instance.
    :param filepath: Output path for the .tsp file.
    """
    with open(filepath, 'w') as f:
        f.write(f"NAME : {name}\n")
        f.write("TYPE : TSP\n")
        f.write(f"DIMENSION : {G.number_of_nodes()}\n")
        f.write("EDGE_WEIGHT_TYPE : EUC_2D\n")
        f.write("NODE_COORD_SECTION\n")
        for i, node in enumerate(G.nodes(), 1):
            x, y = G.nodes[node]['pos']
            f.write(f"{i} {x:.5e} {y:.5e}\n")
        f.write("EOF\n")
