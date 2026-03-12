import numpy as np
import math
<<<<<<< HEAD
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
=======
from scipy.stats import norm, rankdata
from scipy.spatial import ConvexHull, distance, Delaunay, Voronoi, voronoi_plot_2d
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from collections import Counter
import time, datetime
import networkx as nx
import itertools
import ast
import os
import random
import heapq


def finalize_graph_creation(graph, end_node_mode="", graph_side_length=1, is_enable_scale_pos_to_side_lenght=False):
    """
    Assigns type and coordinates for nodes and changes node labels to strings.

    Parameters:
        graph (NetworkX graph): Input graph.
        end_node_mode (str): Mode for selecting end nodes ("4corners" or "convexhull").
        graph_side_length (float): Length of the graph side.

    Returns:
        NetworkX graph: Updated graph with assigned types and coordinates.
    """
    # Convert node labels to strings
    label_remapping = {key: str(key) for key in graph.nodes() if type(key) is not str}
    graph = nx.relabel_nodes(graph, label_remapping)
    
    # Assign type for all nodes
    for node in graph.nodes():
        if 'type' not in graph.nodes[node]:
            graph.nodes[node]['type'] = 'repeater_node'
    
    # Determine end nodes based on selected mode
    if end_node_mode == "4corners":
        for node in find_4corners_node(graph, graph_side_length):
            graph.nodes[node]['type'] = 'end_node'
    elif end_node_mode == "convexhull":
        for node in find_convex_hull(graph, graph_side_length):
            graph.nodes[node]['type'] = 'end_node'
    else:
        end_nodes = []
    
    # Assign coordinates for all nodes
    for node in graph.nodes():
        if is_enable_scale_pos_to_side_lenght:
            graph.nodes[node]['pos'][0] = graph.nodes[node]['pos'][0]*graph_side_length
            graph.nodes[node]['pos'][1] = graph.nodes[node]['pos'][1]*graph_side_length
            
        # graph.nodes[node]['xcoord'] = graph.nodes[node]['pos'][0]
        # graph.nodes[node]['ycoord'] = graph.nodes[node]['pos'][1]
    
    # Add length parameter to edges if this is not defined yet
    for u, v, data in graph.edges(data=True):
        if 'length' not in data:
            if 'Longitude' in list(graph.nodes())[0]:
                graph = compute_dist_lat_lon(graph)
            else:
                graph = compute_dist_cartesian(graph)
    
    return graph

def compute_dist_lat_lon(graph):
    """Compute the distance in km between two points based on their latitude and longitude.
    Assumes both are given in radians.

    Parameters:
        graph (NetworkX graph): Graph containing nodes with latitude and longitude attributes.

    Returns:
        None
    """
    R = 6371  # Radius of the earth in km
    for edge in graph.edges():
        node1, node2 = edge
        lon1 = np.radians(graph.nodes[node1]['Longitude'])
        lon2 = np.radians(graph.nodes[node2]['Longitude'])
        lat1 = np.radians(graph.nodes[node1]['Latitude'])
        lat2 = np.radians(graph.nodes[node2]['Latitude'])
        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1
        a = np.sin(delta_lat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * (np.sin(delta_lon / 2) ** 2)
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
        dist = np.round(R * c, 5)
        graph.edges[node1, node2]['length'] = dist
        
    return graph

def compute_dist_cartesian(graph):
    """
    Compute the distance in kilometers between two points based on their Cartesian coordinates.

    Parameters:
    graph (NetworkX graph): Graph containing nodes with Cartesian coordinates.

    Returns:
    None
    """
    for edge in graph.edges():
        node1, node2 = edge
        # dx = np.abs(graph.nodes[node1]['xcoord'] - graph.nodes[node2]['xcoord'])
        # dy = np.abs(graph.nodes[node1]['ycoord'] - graph.nodes[node2]['ycoord'])
        # print(f"node1:{node1}/ node2:{node2}")
        # print(graph.nodes[node1])
        # print(graph.nodes[node2])
        dx = np.abs(graph.nodes[node1]['pos'][0] - graph.nodes[node2]['pos'][0])
        dy = np.abs(graph.nodes[node1]['pos'][1] - graph.nodes[node2]['pos'][1])
        dist = np.round(np.sqrt(np.square(dx) + np.square(dy)), 5)
        
        graph.edges[node1, node2]['length'] = dist
        
    return graph


def draw_point(graph, title="", cover_point=[], disc_size=1, extra_point=[], extra_vh_line=[], show_node_label = True, show_edges=False, show_edge_label=False):
    """
    Draws the input graph.

    Parameters:
        graph (NetworkX graph): Input graph.
        title (str): Title of the plot.
        edge_label (bool): Whether to display edge labels.

    Returns:
        None
    """
    node_pos = nx.get_node_attributes(graph, 'pos')
    edge_pos = node_pos
    label_pos = node_pos #pos_nudge(node_pos, 0.002, 0.002, nx.diameter(graph))
    length = nx.get_edge_attributes(graph, 'length')
    
    none_type_node = []
    repeater_nodes = []
    end_nodes = []
    
    node_labels = {}
    end_node_labels = {}
    repeater_node_labels = {}
    chosen_node_labels = {}
    
    for node, nodedata in graph.nodes.items():
        if not nodedata['type']:
            none_type_node.append(node)
            if show_node_label:
                node_labels[node] = node
        else:
            if nodedata['type'] == 'repeater_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'end_node':
                end_nodes.append(node)
                if show_node_label:
                    end_node_labels[node] = node
            else:
                NotImplementedError(f"Unknowed node type: {nodedata['type']}")
    
    fig, ax = plt.subplots(figsize=(20, 10))
    
    #draw nodes
    if end_nodes:
        end_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=end_nodes, node_shape='s', node_size=50,
                                       node_color=[[1.0, 120 / 255, 0.]], label="End Node", linewidths=3)
        end_nodes.set_edgecolor(["k"])
        if end_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=end_node_labels, font_size=20,
                                font_weight="bold", font_color="b", font_family='serif')
    if repeater_nodes:
        rep_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=repeater_nodes, node_size=1,
                                      node_shape=',', node_color=[[1, 1, 1]], label="Repeater Node")
        rep_nodes.set_edgecolor(["k"])
        if repeater_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=repeater_node_labels, font_size=12, font_weight="bold")

    #draw cover
    if cover_point:
        for disc_center in cover_point:
            cover = Circle(disc_center, radius=disc_size, edgecolor='r', facecolor='none')
            ax.add_patch(cover)
    
    if extra_point:
        for disc_center in extra_point:
            cover = Circle(disc_center, radius=disc_size, edgecolor='b', facecolor='none')
            ax.add_patch(cover)
    
    #draw edges
    if show_edges:
        nx.draw_networkx_edges(G=graph, pos=node_pos, width=1, node_size=750)
        if show_edge_label:
            nx.draw_networkx_edge_labels(G=graph, pos=node_pos, edge_labels=length)
        
    #draw_lines
    if extra_vh_line:
        for x in extra_vh_line[0]:
            plt.axvline(x, color='b', linestyle='--')
        for y in extra_vh_line[1]:
            plt.axhline(y, color='r', linestyle='--')
            
    ax.set_title(title, fontsize=15)   
    ax.set_aspect(1)
    ax.axis('equal') 
    ax.tick_params(left=True, bottom=True, labelleft=True, labelbottom=True)
    plt.axis('on')
    fig.tight_layout()
    plt.show()

def draw_graph(graph, title="", disc_size=1, chosen_edges=[], chosen_edges2=[], updated_edges=[], chosen_nodes=[], chosen_nodes2=[], extra_points=[], extra_points_dict={}, extra_discs=[], extra_discs2=[], extra_discs3=[], extra_discs4=[] , show_node_label = True, show_edge_label=True):
    """
    Draws the input graph.

    Parameters:
        graph (NetworkX graph): Input graph.
        title (str): Title of the plot.
        edge_label (bool): Whether to display edge labels.

    Returns:
        None
    """
    node_pos = nx.get_node_attributes(graph, 'pos')
    edge_pos = node_pos
    label_pos = node_pos #pos_nudge(node_pos, 0.002, 0.002, nx.diameter(graph))
    length = nx.get_edge_attributes(graph, 'length')
    
    none_type_node = []
    repeater_nodes = []
    end_nodes = []
    
    node_labels = {}
    end_node_labels = {}
    repeater_node_labels = {}
    chosen_node_labels = {}
    chosen_node_labels2 = {}
    
    for node, nodedata in graph.nodes.items():
        if not nodedata['type']:
            none_type_node.append(node)
            if show_node_label:
                node_labels[node] = node
        else:
            if nodedata['type'] == 'repeater_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'steiner_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'end_node':
                end_nodes.append(node)
                if show_node_label:
                    end_node_labels[node] = node
            else:
                NotImplementedError(f"Unknowed node type: {nodedata['type']}")
        
        if node in chosen_nodes:
            chosen_node_labels[node] = node
        if node in chosen_nodes2:
            chosen_node_labels2[node] = node
    
    fig, ax = plt.subplots(figsize=(10, 10))
    
    #draw nodes
    if end_nodes:
        end_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=end_nodes, node_shape='s', node_size=750,
                                       node_color=[[1.0, 120 / 255, 0.]], label="End Node", linewidths=3)
        end_nodes.set_edgecolor(["k"])
        if end_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=end_node_labels, font_size=20, 
                                font_weight="bold", font_color="b", font_family='serif')
    if repeater_nodes:
        rep_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=repeater_nodes, node_size=350,
                                       node_color=[[1, 1, 1]], label="Repeater Node")
        rep_nodes.set_edgecolor(["k"])
        if repeater_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=repeater_node_labels, font_size=12, font_weight="bold") #12
        
    if chosen_nodes:
        chosen_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=chosen_nodes, node_size=750,node_color="#2CBAFA", label="Chosen Node")
        chosen_nodes.set_edgecolor(["k"])
        # if chosen_node_labels and show_node_label:
        #     nx.draw_networkx_labels(G=graph, pos=label_pos, labels=chosen_node_labels, font_size=20, 
        #                             font_weight="bold", font_color="k", font_family='serif')
            
    if chosen_nodes2:
        chosen_nodes2 = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=chosen_nodes2, node_size=750,
                                   node_color="#F98181", label="Chosen Node2")
        chosen_nodes2.set_edgecolor(["k"])
        # if chosen_node_labels2 and show_node_label:
        #     nx.draw_networkx_labels(G=graph, pos=label_pos, labels=chosen_node_labels2, font_size=20, 
        #                             font_weight="bold", font_color="k", font_family='serif')
    
    if extra_points:
        for point in extra_points:
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            ax.scatter(*point, s=100, edgecolor='#2CBAFA', facecolor='#2CBAFA', marker='s')  # Change marker here 'b'
            
    if extra_points_dict:
        for point in extra_points_dict:
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            plt.text(extra_points_dict[point][0], extra_points_dict[point][1], point, fontsize=12, color='red')
            ax.scatter(*extra_points_dict[point], s=150, edgecolor='b', facecolor='none', marker='^')  # Change marker here
            
    if extra_discs:
        for disc_center in extra_discs:
            cover = Circle(disc_center, radius=disc_size, edgecolor='b', facecolor='none')
            ax.add_patch(cover)
    if extra_discs2:
        for disc_center in extra_discs2:
            cover = Circle(disc_center, radius=disc_size*2, edgecolor='y', facecolor='none')
            ax.add_patch(cover)
    if extra_discs3:
        for disc_center in extra_discs3:
            cover = Circle(disc_center, radius=disc_size*3, edgecolor='b', facecolor='none')
            ax.add_patch(cover)
    if extra_discs4:
        for disc_center in extra_discs4:
            cover = Circle(disc_center, radius=disc_size*4, edgecolor='y', facecolor='none')
            ax.add_patch(cover)
    
    #draw edges
    
    nx.draw_networkx_edges(G=graph, pos=node_pos, width=0.5, node_size=750)
    if show_edge_label:
        nx.draw_networkx_edge_labels(G=graph, pos=node_pos, edge_labels=length, font_size=8) #12
    if chosen_edges:
        nx.draw_networkx_edges(G=graph, pos=node_pos, edgelist=chosen_edges, edge_color="#2CBAFA", width=3, node_size=750)
    if chosen_edges2:
        nx.draw_networkx_edges(G=graph, pos=node_pos, edgelist=chosen_edges2, edge_color="#2CFFFA", width=3, node_size=750)
            
    ax.set_title(title, fontsize=15)   
    ax.set_aspect(1)
    ax.axis('equal') 
    ax.tick_params(left=True, bottom=True, labelleft=True, labelbottom=True, labelsize=20)
    plt.axis('on')
    fig.tight_layout()
    plt.show()
    
def draw_triangural(graph, title="", disc_size=1, chosen_edges=[], chosen_edges2=[], updated_edges=[], chosen_nodes=[], chosen_nodes2=[], extra_points=[], extra_points_dict={}, convex_discs=[], convex_discs2=[], show_node_label = True, show_edge_label=True):
    """
    Draws the input graph.

    Parameters:
        graph (NetworkX graph): Input graph.
        title (str): Title of the plot.
        edge_label (bool): Whether to display edge labels.

    Returns:
        None
    """
    node_pos = nx.get_node_attributes(graph, 'pos')
    edge_pos = node_pos
    label_pos = node_pos #pos_nudge(node_pos, 0.002, 0.002, nx.diameter(graph))
    length = nx.get_edge_attributes(graph, 'length')
    
    none_type_node = []
    repeater_nodes = []
    end_nodes = []
    
    node_labels = {}
    end_node_labels = {}
    repeater_node_labels = {}
    chosen_node_labels = {}
    chosen_node_labels2 = {}
    
    for node, nodedata in graph.nodes.items():
        if not nodedata['type']:
            none_type_node.append(node)
            if show_node_label:
                node_labels[node] = node
        else:
            if nodedata['type'] == 'repeater_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'steiner_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'end_node':
                end_nodes.append(node)
                if show_node_label:
                    end_node_labels[node] = node
            else:
                NotImplementedError(f"Unknowed node type: {nodedata['type']}")
        
        if node in chosen_nodes:
            chosen_node_labels[node] = node
        if node in chosen_nodes2:
            chosen_node_labels2[node] = node
    
    fig, ax = plt.subplots(figsize=(10, 10))
    
    #draw nodes
    if end_nodes:
        end_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=end_nodes, node_shape='s', node_size=750,
                                       node_color=[[1.0, 120 / 255, 0.]], label="End Node", linewidths=3)
        end_nodes.set_edgecolor(["k"])
        if end_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=end_node_labels, font_size=20, 
                                font_weight="bold", font_color="b", font_family='serif')
    if repeater_nodes:
        rep_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=repeater_nodes, node_size=350,
                                       node_color=[[1, 1, 1]], label="Repeater Node")
        rep_nodes.set_edgecolor(["k"])
        if repeater_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=repeater_node_labels, font_size=12, font_weight="bold") #12
        
    if chosen_nodes:
        chosen_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=chosen_nodes, node_size=750,
                                       node_color="#2CBAFA", label="Chosen Node")
        chosen_nodes.set_edgecolor(["k"])
        # if chosen_node_labels and show_node_label:
        #     nx.draw_networkx_labels(G=graph, pos=label_pos, labels=chosen_node_labels, font_size=20, 
        #                             font_weight="bold", font_color="k", font_family='serif')
            
    if chosen_nodes2:
        chosen_nodes2 = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=chosen_nodes2, node_size=750,
                                   node_color="#F98181", label="Chosen Node2")
        chosen_nodes2.set_edgecolor(["k"])
        # if chosen_node_labels2 and show_node_label:
        #     nx.draw_networkx_labels(G=graph, pos=label_pos, labels=chosen_node_labels2, font_size=20, 
        #                             font_weight="bold", font_color="k", font_family='serif')
    
    if extra_points:
        for point in extra_points:
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            ax.scatter(*point, s=200, edgecolor='b', facecolor='none', marker='s')  # Change marker here
            
    if extra_points_dict:
        for point in extra_points_dict:
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            plt.text(extra_points_dict[point][0], extra_points_dict[point][1], point, fontsize=12, color='red')
            ax.scatter(*extra_points_dict[point], s=200, edgecolor='b', facecolor='none', marker='s')  # Change marker here
            
    if convex_discs:
        for convex_i in range(1, convex_discs[0]+1):
            cover = Circle(convex_discs[1], radius=convex_i*disc_size, edgecolor='b', facecolor='none')
            ax.add_patch(cover)
    if convex_discs2:
        for convex_i in range(1, convex_discs2[0]+1):
            cover = Circle(convex_discs2[1], radius=convex_i*disc_size, edgecolor='y', facecolor='none')
            ax.add_patch(cover)
    
    #draw edges
    
    nx.draw_networkx_edges(G=graph, pos=node_pos, width=1, node_size=750)
    if show_edge_label:
        nx.draw_networkx_edge_labels(G=graph, pos=node_pos, edge_labels=length, font_size=8) #12
    if chosen_edges:
        nx.draw_networkx_edges(G=graph, pos=node_pos, edgelist=chosen_edges, edge_color="#2CBAFA", width=3, node_size=750)
    if chosen_edges2:
        nx.draw_networkx_edges(G=graph, pos=node_pos, edgelist=chosen_edges2, edge_color="#2CFFFA", width=3, node_size=750)
            
    ax.set_title(title, fontsize=15)   
    ax.set_aspect(1)
    ax.axis('equal') 
    ax.tick_params(left=True, bottom=True, labelleft=True, labelbottom=True, labelsize=20)
    plt.axis('on')
    fig.tight_layout()
    plt.show()
    
def draw_DLN_craved_graph(graph, title="", disc_size=1, chosen_edges=[], chosen_edges2=[], updated_edges=[], chosen_nodes=[], extra_points=[], extra_points_dict={}, faces_pos={}, faces_status={}, extra_discs=[], extra_discs2=[], show_node_label = True, show_edge_label=True, show_edge=True):
    """
    Draws the input graph.

    Parameters:
        graph (NetworkX graph): Input graph.
        title (str): Title of the plot.
        edge_label (bool): Whether to display edge labels.

    Returns:
        None
    """
    node_pos = nx.get_node_attributes(graph, 'pos')
    edge_pos = node_pos
    label_pos = node_pos #pos_nudge(node_pos, 0.002, 0.002, nx.diameter(graph))
    length = nx.get_edge_attributes(graph, 'length')
    edge_labels = {edge: f"{val:.2f}" for edge, val in length.items()}
    
   
    none_type_node = []
    repeater_nodes = []
    end_nodes = []
    
    node_labels = {}
    end_node_labels = {}
    repeater_node_labels = {}
    chosen_node_labels = {}
    
    for node, nodedata in graph.nodes.items():
        if not nodedata['type']:
            none_type_node.append(node)
            if show_node_label:
                node_labels[node] = node
        else:
            if nodedata['type'] == 'repeater_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'steiner_node':
                repeater_nodes.append(node)
                if show_node_label:
                    repeater_node_labels[node] = node
            elif nodedata['type'] == 'end_node':
                end_nodes.append(node)
                if show_node_label:
                    end_node_labels[node] = node
            else:
                NotImplementedError(f"Unknowed node type: {nodedata['type']}")
        
        if node in chosen_nodes:
            chosen_node_labels[node] = node
    
    fig, ax = plt.subplots(figsize=(8, 8))
    
    #draw nodes
    if end_nodes:
        end_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=end_nodes, node_shape='s', node_size=750,
                                       node_color=[[1.0, 120 / 255, 0.]], label="End Node", linewidths=3)
        end_nodes.set_edgecolor(["k"])
        if end_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=end_node_labels, font_size=20, 
                                font_weight="bold", font_color="b", font_family='serif')
    if repeater_nodes:
        rep_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=repeater_nodes, node_size=5, #350
                                       node_color=[[1, 1, 1]], label="Repeater Node")
        rep_nodes.set_edgecolor(["k"])
        if repeater_node_labels:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=repeater_node_labels, font_size=12, font_weight="bold") #12
        
    if chosen_nodes:
        chosen_nodes = nx.draw_networkx_nodes(G=graph, pos=node_pos, nodelist=chosen_nodes, node_size=750,
                                       node_color="#2CBAFA", label="Chosen Node")
        chosen_nodes.set_edgecolor(["k"])
        if chosen_node_labels and show_node_label:
            nx.draw_networkx_labels(G=graph, pos=label_pos, labels=chosen_node_labels, font_size=20, 
                                    font_weight="bold", font_color="k", font_family='serif')
    if extra_points:
        for point in extra_points:
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            ax.scatter(*point, s=50, edgecolor='b', facecolor='b', marker='s')  # Change marker here
            
    if extra_points_dict:
        for point in extra_points_dict:
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            plt.text(extra_points_dict[point][0], extra_points_dict[point][1], point, fontsize=12, color='red')
            ax.scatter(*extra_points_dict[point], s=50, edgecolor='r', facecolor='r', marker='o')  # Change marker here
    
    if faces_pos and faces_status:
        for face in faces_pos:
            if faces_status[face] == 'unvisited':
                status_color = 'b'
            elif faces_status[face] == 'visited':
                status_color = 'k'
            elif faces_status[face] == 'yellow':
                status_color = 'y'
            elif faces_status[face] == 'red':
                status_color = 'r'
            else:
                status_color = 'b'
            
            # extra_node = Circle(point, radius=0.2, edgecolor='b', facecolor='none')
            plt.text(faces_pos[face][0], faces_pos[face][1], face, fontsize=12, color='red')
            ax.scatter(*faces_pos[face], s=200, edgecolor=status_color, facecolor='none', marker='s')  # Change marker here
            
    if extra_discs:
        for disc_center in extra_discs:
            cover = Circle(disc_center, radius=disc_size, edgecolor='b', facecolor='none')
            ax.add_patch(cover)
    if extra_discs2:
        for disc_center in extra_discs2:
            cover = Circle(disc_center, radius=disc_size, edgecolor='y', facecolor='none')
            ax.add_patch(cover)
    
    #draw edges
    if show_edge:
        nx.draw_networkx_edges(G=graph, pos=node_pos, width=0.5, node_size=750)
    if show_edge_label:
        nx.draw_networkx_edge_labels(G=graph, pos=node_pos, edge_labels=edge_labels, font_size=8) #12
    if chosen_edges:
        nx.draw_networkx_edges(G=graph, pos=node_pos, edgelist=chosen_edges, edge_color="#2CBAFA", width=3, node_size=750)
    if chosen_edges2:
        nx.draw_networkx_edges(G=graph, pos=node_pos, edgelist=chosen_edges2, edge_color="#2CFFFA", width=3, node_size=750)
            
    ax.set_title(title, fontsize=15)   
    ax.set_aspect(1)
    ax.axis('equal') 
    ax.tick_params(left=True, bottom=True, labelleft=True, labelbottom=True, labelsize=20)
    plt.axis('on')
    fig.tight_layout()
    plt.show()    

def create_voronoi_graph(list_points, graph_side_length=1):
    #actually create delaunay graph
    graph = nx.Graph()
    for i, point in enumerate(list_points):
        graph.add_node(i, pos=(point[0], point[1]))
    tri = Delaunay(list_points)
    for simplex in tri.simplices:
        for i in range(len(simplex)):
            for j in range(i + 1, len(simplex)):
                graph.add_edge(simplex[i], simplex[j])
                
    return finalize_graph_creation(graph)
>>>>>>> aaa8e7ef6425ba138f825ca58694d14ec7aee388

def dist(graph, node_a, node_b):
    dx = np.abs(graph.nodes[node_a]['pos'][0] - graph.nodes[node_b]['pos'][0])
    dy = np.abs(graph.nodes[node_a]['pos'][1] - graph.nodes[node_b]['pos'][1])
    dist = np.round(np.sqrt(np.square(dx) + np.square(dy)), 5)
    return dist

<<<<<<< HEAD
def draw_graph(G, title="", disc_size=1.0, chosen_edges=None, extra_points=None, extra_discs=None, extra_discs_layers=1):
    """
    A professional visualization tool for the network graph G.
    Displays terminal nodes with extra nodes and communication radii.

    :param G: NetworkX Graph.
    :param title: Plot title.
    :param disc_size: Radius R for communication coverage discs.
    :param chosen_edges: List of edges (u, v) to highlight.
    :param extra_points: List of coordinates (x, y) for extra nodes.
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
=======
def calculate_route_cost(graph, route):
    """Calculate the total cost of a route in the graph."""
    cost = 0
    for i in range(len(route)):
        # print(route[i],"-",route[(i + 1) % len(route)])
        cost += graph[route[i]][route[(i + 1) % len(route)]]["length"]
    return cost

def euclidean_distance(p1, p2):
    """Calculate the Euclidean distance between two points."""
    return np.linalg.norm(np.array(p1) - np.array(p2))

def concord_parse_graph_file(filepath):
    with open(filepath, 'r') as f:
        lines = f.readlines()

    # Parse the first line to get the number of nodes
    header = lines[0].strip()
    num_nodes = int(header.split()[0])  # Assume format like "40 40" or "100 100"

    # Split coordinate and edge sections
    coord_lines = lines[1:num_nodes + 1]
    edge_lines = lines[num_nodes + 1:]

    # Parse coordinates
    coordinates = [tuple(map(float, line.strip().split())) for line in coord_lines]

    # Parse edges (ignoring the 3rd value)
    edges = []
    for line in edge_lines:
        parts = line.strip().split()
        if len(parts) >= 2:
            node1, node2 = int(parts[0]), int(parts[1])
            edges.append((node1, node2))

    return coordinates, edges

def import_tsplib_file(filename):
    coords = []
    with open(filename, 'r') as f:
>>>>>>> aaa8e7ef6425ba138f825ca58694d14ec7aee388
        in_node_section = False
        for line in f:
            line = line.strip()
            if line.startswith("NODE_COORD_SECTION"):
                in_node_section = True
                continue
<<<<<<< HEAD
            if line.startswith("EOF") or line.startswith("-1"):
=======
            if line.startswith("EOF"):
>>>>>>> aaa8e7ef6425ba138f825ca58694d14ec7aee388
                break
            if in_node_section:
                parts = line.split()
                if len(parts) >= 3:
<<<<<<< HEAD
                    coords.append((float(parts[1]), float(parts[2])))
    return coords


def write_tsplib_graph(G, name="network", filepath="output.tsp"):
    """
    Export the graph coordinates to a TSPLIB compatible file.
    """
    with open(filepath, 'w') as f:
        f.write(f"NAME : {name}\n")
=======
                    x = float(parts[1])
                    y = float(parts[2])
                    coords.append((x, y))
        
        print(f"{filename} imported")
        
    return coords

def write_tsplib_graph(G, name="tsp_graph", comment="", filepath="samples\\output.tsp"):
    
    if not nx.get_node_attributes(G, 'pos'):
        raise ValueError("Graph must have node positions under 'pos' attribute")

    with open(filepath, 'w') as f:
        f.write(f"NAME : {name}\n")
        f.write(f"COMMENT : {comment}\n")
>>>>>>> aaa8e7ef6425ba138f825ca58694d14ec7aee388
        f.write("TYPE : TSP\n")
        f.write(f"DIMENSION : {G.number_of_nodes()}\n")
        f.write("EDGE_WEIGHT_TYPE : EUC_2D\n")
        f.write("NODE_COORD_SECTION\n")
<<<<<<< HEAD
        for i, node in enumerate(G.nodes(), 1):
            x, y = G.nodes[node]['pos']
            f.write(f"{i} {x:.5e} {y:.5e}\n")
        f.write("EOF\n")
=======

        for node in sorted(G.nodes(), key=int):
            x, y = G.nodes[node]['pos']
            f.write(f"{node} {x:.5e} {y:.5e}\n")

        f.write("EOF\n")
        print(f"ℹ️{name} saved")
        
>>>>>>> aaa8e7ef6425ba138f825ca58694d14ec7aee388
