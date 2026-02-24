import numpy as np
import math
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

def pos_nudge(pos, x_shift, y_shift, diameter):
    """
    Adjusts node positions by a given x and y shift.

    Parameters:
        pos (dict): Dictionary containing node positions.
        x_shift (float): Amount to shift node positions along the x-axis.
        y_shift (float): Amount to shift node positions along the y-axis.

    Returns:
        dict: Updated node positions.
    """
    nudge_amount = (diameter*x_shift, diameter*y_shift)
    
    
    if (x_shift == 1 and y_shift == 1):
        return pos
    else:
        return {n:(x+nudge_amount[0], y+nudge_amount[1]) for n,(x,y) in pos.items()}    
    
def prune_edge_exceeding_lmax(graph, lmax):
    """
    Removes edges from the graph exceeding the given maximum length.

    Parameters:
        graph (NetworkX graph): Input graph.
        lmax (float): Maximum allowed edge length.

    Returns:
        NetworkX graph: Graph with edges pruned.
    """
    edges_to_remove = []
    for (i,j) in graph.edges:
        if graph[i][j]["length"] > lmax:
            edges_to_remove.append((i,j))
    for (i,j) in edges_to_remove:
        graph.remove_edge(i, j)
    return graph
    
def convert_bidirectional(graph, is_logging=False):
    """
    Convert the graph to a bidirectional graph.

    Parameters:
        graph (NetworkX graph): Input graph.
        is_logging (bool): Whether to log the conversion process.

    Returns:
        NetworkX graph: Bidirectional graph.
    """
    graph = graph.to_directed()
    for edge, edge_data in graph.edges.items():
        chk_edge_start = edge[0]
        chk_edge_end = edge[1]
    
        for node, node_data in graph.nodes.items():
            if node == chk_edge_start:
                chk_edge_start = node_data["old_label"]
            elif node == chk_edge_end:
                chk_edge_end = node_data["old_label"]  
        if edge_data['start'] == chk_edge_end and edge_data['end'] == chk_edge_start:
            if is_logging: 
                print(edge, "start:", edge_data['start'], " end:", edge_data['end'], " >> start:", chk_edge_start, " end:", chk_edge_end) 
            edge_data['start'] = chk_edge_start
            edge_data['end'] = chk_edge_end
    return graph

def check_neighbour_length(graph, end_nodes, lmax, is_logging=False):
    """
    Checks if all neighbors of end nodes have lengths less than lmax.

    Parameters:
        graph (NetworkX graph): Input graph.
        end_nodes (list): List of end nodes.
        lmax (float): Maximum allowed edge length.
        is_logging (bool): Whether to log the checking process.

    Returns:
        bool: True if all neighbor lengths are less than lmax, False otherwise.
    """
    
    # Initialize the maximum length to zero
    max_length = 0
    num_possible_neighbour = 2

    # Iterate over each node in the graph
    for e_node in end_nodes:
        possible_neighbour = 0
        # Get the neighbors of the current node
        neighbors = graph.neighbors(e_node)
        if is_logging: print(f"node:{e_node} ", end=">>")

        # Iterate over each neighbor
        for neighbor in neighbors:
            # Get the shortest path length between the current node and its neighbor
            length = graph[e_node][neighbor]["length"]
            if is_logging: print(f"{neighbor}[{length}]",end=' ')

            # Return False if neighbors length more than lmax
            if length < lmax:
                possible_neighbour += 1
            
        if is_logging: print("")
        if possible_neighbour < num_possible_neighbour:
            return False
        
    return True

def sorted_end_node_pairs(graph, end_nodes_pair):
    
    dist_end_nodes_pair = []
    
    for (u,v) in end_nodes_pair:
        dx = np.abs(graph.nodes[u]['pos'][0] - graph.nodes[v]['pos'][0])
        dy = np.abs(graph.nodes[u]['pos'][1] - graph.nodes[v]['pos'][1])
        dist = np.round(np.sqrt(np.square(dx) + np.square(dy)), 5)
        dist_end_nodes_pair.append(dist)
    
    ranks = rankdata(dist_end_nodes_pair)
    sorted_data = sorted(zip(end_nodes_pair, ranks), key=lambda x: x[1], reverse=True)
    
    return [x[0] for x in sorted_data]
    
def shortest_path_repeaters(graph, start, rep_node, lmax, is_logging=False):
    """
    Checks if all neighbors of end nodes have lengths less than lmax.

    Parameters:
        graph (NetworkX graph): Input graph.
        end_nodes (list): List of end nodes.
        lmax (float): Maximum allowed edge length.
        is_log (bool): Whether to log the checking process.

    Returns:
        bool: True if all neighbor lengths are less than lmax, False otherwise.
    """
    priority_queue = [(0, start)] # Priority queue to store (distance, node) pairs
    edges_to_repeater = []
    edges_to_repeater_distance = {}
    founded_repeater = []
    distances = {node: float('infinity') for node in graph.nodes} # Dictionary to store the shortest distances from the start node
    predecessors = {node: None for node in graph.nodes}
    distances[start] = 0
    
    if is_logging: print(f"targeted: {start} to {rep_node}")
    while priority_queue:
        current_distance, current_node = heapq.heappop(priority_queue)
        if is_logging: print(f"pop {current_node}-{current_distance}")

        if current_distance > lmax: # Stop if the node type is rep_node or the distance exceeds lmax
            continue
        elif current_node in rep_node and current_node != start and current_node not in founded_repeater:
            nodes_to_repeater = []
            founded_repeater.append(current_node)
            traced_back_node = current_node
            edges_to_repeater_distance[current_node] = current_distance
            if is_logging: print(f"  current_node is {current_node}")
            # while traced_back_node is not None:# and traced_back_node:
            #     nodes_to_repeater.append(traced_back_node)
            #     edges_to_repeater.append((predecessors[traced_back_node], traced_back_node))
            #     traced_back_node = predecessors[traced_back_node]
            if is_logging: print(f"nodes to repeater {nodes_to_repeater}")
            continue
        else:        
            # Explore neighbors
            for neighbor in graph.neighbors(current_node):
                length = graph[current_node][neighbor].get('length')
                distance = current_distance + length

                # Update the distance if a shorter path is found
                if distance < distances[neighbor]:

                    if is_logging: print(f"  push {current_node}->{distance}->{neighbor}")
                    distances[neighbor] = distance
                    predecessors[neighbor] = current_node
                    heapq.heappush(priority_queue, (distance, neighbor))
    
    return edges_to_repeater_distance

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

def create_completed_graph(list_points):
    
    G = nx.Graph()
    n = len(list_points)
    
    # Add nodes with point coordinates as attributes
    for i, point in enumerate(list_points):
        G.add_node(i, pos=point)
    
    # Add weighted edges based on Euclidean distance
    for i, j in itertools.combinations(range(n), 2):
        # distance = math.sqrt((points[i][0] - points[j][0]) ** 2 + (points[i][1] - points[j][1]) ** 2)
        G.add_edge(i, j, weight=distance)
    
    return finalize_graph_creation(G)
    
    
    complete_graph = graph
    for node_i in graph.nodes():
        for node_j in graph.nodes():
            if node_i != node_j:
                complete_graph.add_edge(node_i, node_j)
                
    return finalize_graph_creation(graph)

def tsp_nearest_neighbor(G):
    
    all_nodes = list(G.nodes())
    n = len(all_nodes)
    visited = [False] * n
    path = []
    total_distance = 0.0

    # Start from the first node
    current_node = random.choice(all_nodes)
    path.append(current_node)
    visited[all_nodes.index(current_node)] = True

    # Repeat until all all_nodes are visited
    while len(path) < n:
        nearest_node = None
        nearest_distance = float('inf')

        # Find the nearest node
        neighbors = list(G.neighbors(current_node))    
        # print(f"neighbor: {neighbors}")
        for neighbor in neighbors:
            # print(f"is neighbor visited: {visited[all_nodes.index(neighbor)]}")
            if not visited[all_nodes.index(neighbor)]:
                distance = G[neighbor][current_node]['length']
                if distance < nearest_distance:
                    nearest_distance = distance
                    nearest_node = neighbor

        # print(f"path: {path}")
        # print(f"current_node: {current_node} nearest_node: {nearest_node}")

        # Move to the nearest node
        # total_distance += nearest_distance
        current_node = nearest_node
        path.append(current_node)
        visited[all_nodes.index(current_node)] = True

    # total_distance += G[current_node][path[0]]['length']
    path.append(path[0])
    
    return path#, total_distance

def depth_first_search_stop_at_non_steiner(graph, cur_node, traversed_queue, space = '-', is_logging = False):
    
    steiner_neighbors = []
    neighbors = list(graph.neighbors(cur_node))
    if is_logging: print("neigbor :", neighbors)
    if graph.nodes[cur_node].get('type') != 'steiner_node':
        if is_logging: print(space, "non steiner_node founded: exit")
        return [cur_node], traversed_queue
    for a_neighbor in neighbors:
        if is_logging: print(f"{space} cur :{cur_node} a_neighbor: {a_neighbor}"),
        if a_neighbor not in traversed_queue:
            traversed_queue.append(a_neighbor)
            if is_logging: print(f"{space} traversed queue: {traversed_queue}")
            out_steiner_neighbors, out_traversed_queue = depth_first_search_stop_at_non_steiner(graph, a_neighbor, traversed_queue, space+space)
            steiner_neighbors.extend(out_steiner_neighbors)
            if is_logging: print(space, steiner_neighbors)

    return steiner_neighbors, traversed_queue

def read_result(file_path):
    steiner_points = []
    steiner_edges = []

    with open(file_path, 'r') as file:
        nsps = int(file.readline().strip())
        nedges = int(file.readline().strip())

        # Read Steiner points
        for _ in range(nsps):
            x, y = map(float, file.readline().strip().split())
            steiner_points.append((x, y))

        # Read Steiner edges
        for _ in range(nedges):
            node1, node2 = map(int, file.readline().strip().split())
            steiner_edges.append((node1, node2))

    return nsps, nedges, steiner_points, steiner_edges

def read_results(file_path):

    file_name = os.path.basename(file_path)
    
    with open(file_path, 'r') as file:
        
        if file_name == "results.txt":
        
            steiner_points = []
            steiner_edges = []
            time = float(file.readline().strip())
            nsps = int(file.readline().strip())
            nedges = int(file.readline().strip())
            
            # Read Steiner points
            for _ in range(nsps):
                x, y = map(float, file.readline().strip().split())
                steiner_points.append((x, y))

            # Read Steiner edges
            for _ in range(nedges):
                node1, node2 = map(int, file.readline().strip().split())
                steiner_edges.append((node1, node2))

            return time, steiner_points, steiner_edges
        
        elif file_name == "disc.txt":
            
            discs = []
            cover_method_name = file.readline().strip()
            graph_side_lenght = float(file.readline().strip())
            disc_amt = int(file.readline().strip())
            skip = file.readline().strip()
            
            # Read Disc Position
            data = file.readline().strip().split()
            for i in range(0, len(data), 2):
                x, y = float(data[i]), float(data[i + 1])
                discs.append((x, y))  # Append the pair (x, y) as a tuple
            
            # for _ in range(disc_num):
            #     x, y = map(float, file.readline().strip().split())
            #     discs.append((x, y))
            
            return discs, graph_side_lenght, cover_method_name
        
def export_points(points):
    
    current_time = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"samples/data_{current_time}.txt"

    # Write points data to file
    with open(filename, 'w') as f:
        for point in points:
            f.write(f"{point[0]}, {point[1]}\n")

    print(f"Data written to {filename}")
    
def dist(graph, node_a, node_b):
    dx = np.abs(graph.nodes[node_a]['pos'][0] - graph.nodes[node_b]['pos'][0])
    dy = np.abs(graph.nodes[node_a]['pos'][1] - graph.nodes[node_b]['pos'][1])
    dist = np.round(np.sqrt(np.square(dx) + np.square(dy)), 5)
    return dist

def calculate_swap_cost(graph, route, i, j, k, l):
    lengthDelta = - dist(graph, route[i], route[j]) - dist(graph,route[k], route[l]) + dist(graph, route[j], route[l]) + dist(graph, route[i], route[k])
    # print(f"{i}-{j} and {k}-{l} = {lengthDelta}")
    return lengthDelta

def calculate_route_cost(graph, route):
    """Calculate the total cost of a route in the graph."""
    cost = 0
    for i in range(len(route)):
        # print(route[i],"-",route[(i + 1) % len(route)])
        cost += graph[route[i]][route[(i + 1) % len(route)]]["length"]
    return cost

def two_opt_swap(graph, route):
    """Apply 2-opt algorithm to improve the route."""
    best_route = route[:]
    #print(best_route)
    best_cost = calculate_route_cost(graph, best_route)
    improved = True
    # improved_factor = 1
    # improved_threshold = 0.01
    while improved:
        improved = False
        # previous_best = 
        
        for i in range(len(route) - 1):
            for j in range(i + 2, len(route)-1):
                new_route = best_route[:i] + best_route[i:j][::-1] + best_route[j:] # Swap two edges to create a new route
                new_cost = calculate_route_cost(graph, new_route)
                
                if new_cost < best_cost:
                    best_route, best_cost = new_route, new_cost
                    improved = True

    # improvement_factor = 1 - best_cost/previous_best
    best_route.append(best_route[0])

    return best_route, best_cost

def three_opt_swap(graph, route):
    """Applies the 3-opt algorithm to optimize the given route."""
    best_route = route[:-1]
    best_cost = calculate_route_cost(graph, best_route)
    improved = True

    while improved:
        improved = False
        # Iterate over all combinations of three edges
        for (i, j, k) in itertools.combinations(range(len(route)-1), 3):
            new_routes = []

            # Original segments: (A-B, C-D, E-F)
            A, B = best_route[i], best_route[(i + 1) % len(route)]
            C, D = best_route[j], best_route[(j + 1) % len(route)]
            if k + 1 < len(best_route):  # Ensure safe access
                E, F = best_route[k], best_route[k + 1]
            else:
                continue  # Skip iteration if out of bounds

            # Possible new connections to replace crossings
            new_routes.append(best_route[:i+1] + best_route[i+1:j+1][::-1] + best_route[j+1:k+1] + best_route[k+1:])
            new_routes.append(best_route[:i+1] + best_route[i+1:j+1] + best_route[j+1:k+1][::-1] + best_route[k+1:])
            new_routes.append(best_route[:i+1] + best_route[j+1:k+1] + best_route[i+1:j+1] + best_route[k+1:])
            new_routes.append(best_route[:i+1] + best_route[j+1:k+1][::-1] + best_route[i+1:j+1] + best_route[k+1:])

            # Evaluate all new possibilities
            for new_route in new_routes:
                new_cost = calculate_route_cost(graph, new_route)
                if new_cost < best_cost:
                    best_route, best_cost = new_route[:], new_cost
                    improved = True  # Keep improving
    best_route.append(best_route[0])
    return best_route, best_cost

def traverse_tree(G, search_type="dfs", root=None, depth_limit=None):
    if not root:
        eccentricities = nx.eccentricity(G)
        min_eccentricity = min(eccentricities.values())
        center_nodes = [node for node, ecc in eccentricities.items() if ecc == min_eccentricity]
        center_node = center_nodes[0]
    else:
        center_node = root
    traversal_edges = []

    if search_type == "dfs":
        traversal_edges = list(nx.dfs_edges(G,center_node, depth_limit=depth_limit))
    elif search_type == "bfs":
        traversal_edges = list(nx.bfs_edges(G,center_node, depth_limit=depth_limit))
    else:
        raise ValueError(f"Invalid option: {value}")
    
    # Initialize the list with the first node
    nodes = [traversal_edges[0][0]]  # Start with the first node 'S8'

    # Iterate through the path and collect nodes
    for edge in traversal_edges:
        # If the second node is not already in the list, add it
        if edge[1] not in nodes:
            nodes.append(edge[1])
    
    print("Center node:", center_node)
    print("Tree path:", traversal_edges)
    print("Nodes:", nodes)

    return nodes, traversal_edges

def euclidean_distance(p1, p2):
    """Calculate the Euclidean distance between two points."""
    return np.linalg.norm(np.array(p1) - np.array(p2))

def check_coverage(points, disc_center, radius=1):
    """
    Check if the radius of lmax can cover the list of points.
    
    Parameters:
        points (list of tuples): List of coordinates (x, y) of points.
        lmax (float): The radius to check for coverage.
    
    Returns:
        bool: True if all points are within the radius lmax, otherwise False.
    """
    covered_nodes = []
    
    for node, node_pos in points.items():
        distance = euclidean_distance(node_pos, disc_center)
        if distance < radius:
            covered_nodes.append(node)
    return covered_nodes

def find_chords(G):
    chords = []
    cycles = list(nx.cycle_basis(G))  # Find all simple cycles
    intersect_nodes = set(cycles[0]).intersection(set(cycles[1]))
    if len(intersect_nodes) == 2:
        return intersect_nodes
    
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

def write_coordinates_to_file(gen_points, filepath):
    n = len(gen_points)
    
    with open(filepath, 'w') as f:
        # Write the header
        f.write(f"{n} 0\n")
        
        # Write each coordinate
        for x, y in gen_points:
            f.write(f"{x:.6f} {y:.6f}\n")

def import_tsplib_file(filename):
    coords = []
    with open(filename, 'r') as f:
        in_node_section = False
        for line in f:
            line = line.strip()
            if line.startswith("NODE_COORD_SECTION"):
                in_node_section = True
                continue
            if line.startswith("EOF"):
                break
            if in_node_section:
                parts = line.split()
                if len(parts) >= 3:
                    x = float(parts[1])
                    y = float(parts[2])
                    coords.append((x, y))
        
        print(f"{filename} imported")
        
    return coords

def write_tsplib_graph(G, name="tsp_graph", comment="", filepath="samples\output.tsp"):
    
    if not nx.get_node_attributes(G, 'pos'):
        raise ValueError("Graph must have node positions under 'pos' attribute")

    with open(filepath, 'w') as f:
        f.write(f"NAME : {name}\n")
        f.write(f"COMMENT : {comment}\n")
        f.write("TYPE : TSP\n")
        f.write(f"DIMENSION : {G.number_of_nodes()}\n")
        f.write("EDGE_WEIGHT_TYPE : EUC_2D\n")
        f.write("NODE_COORD_SECTION\n")

        for node in sorted(G.nodes(), key=int):
            x, y = G.nodes[node]['pos']
            f.write(f"{node} {x:.5e} {y:.5e}\n")

        f.write("EOF\n")
        print(f"ℹ️{name} saved")
        
def skip_edge_to_tour(skipped_form_cycle, IS_PLUS_ONE=False):
    tmp_G = nx.Graph()
    tmp_G.add_edges_from(skipped_form_cycle)
    tmp_G.nodes()

    # Find the cycle
    cycle_edges = nx.find_cycle(tmp_G)

    # Extract nodes from the cycle edges in order
    cycle_nodes = [cycle_edges[0][0]]  # start with the first node
    for u, v in cycle_edges:
        if cycle_nodes[-1] == u:
            cycle_nodes.append(v)
        else:
            cycle_nodes.append(u)
    if IS_PLUS_ONE:
        output_tour = [str(int(node) + 1) for node in cycle_nodes]
    else:
        output_tour = cycle_nodes
    # print(len(cycle_nodes)-1)
    # print(" ".join(cycle_nodes))
    for n in output_tour:
        print(n)
        
def edge_list(edges):
    for (u, v) in edges:
        print(u, v)