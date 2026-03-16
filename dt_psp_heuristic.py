import copy
import heapq
import math
import itertools
import networkx as nx
import numpy as np
from collections import defaultdict, Counter
from shapely.geometry import Point, LineString
from shapely import affinity
from typing import Dict, List, Tuple, Set, Optional, Any, NamedTuple

# Local imports
try:
    from graph_tools import finalize_graph_creation, get_pos, draw_graph
    import graph_tools as gt
except ImportError:
    # Minimal fallback
    def finalize_graph_creation(G, **kwargs): return G
    def get_pos(G): return nx.get_node_attributes(G, 'pos')
    def draw_graph(*args, **kwargs): pass
    gt = None

# --- Geometric Utilities ---

def calculate_angle(p1: Tuple[float, float], p2: Tuple[float, float], p3: Tuple[float, float]) -> float:
    """
    Calculate the angle at p2 formed by p1, p2, and p3 in degrees.
    
    :param p1: Coordinate tuple (x, y) for the first point.
    :param p2: Coordinate tuple (x, y) for the vertex of the angle.
    :param p3: Coordinate tuple (x, y) for the third point.
    :return: The angle at p2 in degrees.
    """
    v1 = (p1[0] - p2[0], p1[1] - p2[1])
    v2 = (p3[0] - p2[0], p3[1] - p2[1])
    
    dot_product = v1[0] * v2[0] + v1[1] * v2[1]
    mag_v1 = math.hypot(*v1)
    mag_v2 = math.hypot(*v2)
    
    if mag_v1 == 0 or mag_v2 == 0:
        return 0.0
        
    cos_theta = dot_product / (mag_v1 * mag_v2)
    cos_theta = max(-1.0, min(1.0, cos_theta))
    
    return math.degrees(math.acos(cos_theta))

def triangle_angles(a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float]) -> Tuple[float, float, float]:
    """
    Calculate all three interior angles of a triangle.
    
    :param a: First vertex coordinate (x, y).
    :param b: Second vertex coordinate (x, y).
    :param c: Third vertex coordinate (x, y).
    :return: A tuple containing the angles at a, b, and c respectively.
    """
    return (
        calculate_angle(b, a, c), 
        calculate_angle(a, b, c), 
        calculate_angle(a, c, b)
    )

def find_equilateral_triangle_vertex(a: Point, b: Point, cw: int = 1) -> Point:
    """
    Find the third vertex of an equilateral triangle given two vertices and a direction.
    
    :param a: First vertex as a shapely Point.
    :param b: Second vertex as a shapely Point.
    :param cw: Direction indicator (1 for clockwise, -1 for counter-clockwise).
    :return: The third vertex as a shapely Point.
    """
    base_vector = LineString([a, b])
    rotated_vector = affinity.rotate(base_vector, 60 * cw, origin=(a.x, a.y))
    return Point(rotated_vector.coords[1])

def find_fermat_point(p1: Point, p2: Point, p3: Point) -> Optional[Point]:
    """
    Find the Fermat point of a triangle defined by three vertices.
    The Fermat point minimizes the total distance to the three vertices.
    
    :param p1: First vertex as a shapely Point.
    :param p2: Second vertex as a shapely Point.
    :param p3: Third vertex as a shapely Point.
    :return: The Fermat point as a shapely Point, or None if no valid intersection exists.
    """
    def round_point(p, digits=9):
        return Point(round(p.x, digits), round(p.y, digits))
    
    for cw in [1, -1]:
        p4 = find_equilateral_triangle_vertex(p1, p2, cw)
        p5 = find_equilateral_triangle_vertex(p2, p3, cw)
        p6 = find_equilateral_triangle_vertex(p3, p1, cw)

        l1, l2, l3 = LineString([p3, p4]), LineString([p1, p5]), LineString([p2, p6])
        i1, i2, i3 = l1.intersection(l2), l1.intersection(l3), l2.intersection(l3)

        if not (i1.is_empty or i2.is_empty or i3.is_empty):
            i1, i2, i3 = round_point(i1), round_point(i2), round_point(i3)
            # Check if all three lines intersect at roughly the same point
            if i1.distance(i2) < 1e-7 and i1.distance(i3) < 1e-7:
                return i1
    return None

def normalize_points(pa: Tuple[float, float], pb: Tuple[float, float], pc: Tuple[float, float], r: float = 1.0):
    """
    Normalize points such that pb is at the origin and pc is on the positive x-axis.
    Used for simplifying complex geometric calculations.
    
    :param pa: First point coordinate (x, y).
    :param pb: Second point coordinate (x, y), will become origin.
    :param pc: Third point coordinate (x, y), will be rotated to the x-axis.
    :param r: A distance value (like radius) to be scaled proportionally.
    :return: Tuple of (pa_norm, pb_norm, pc_norm, r_norm).
    """
    pa, pb, pc = np.array(pa), np.array(pb), np.array(pc)
    v = pc - pb
    d = np.linalg.norm(v)
    if d == 0: 
        raise ValueError("pb and pc must be distinct to establish an axis.")
    
    pa0, pc0 = pa - pb, pc - pb
    angle = -math.atan2(pc0[1], pc0[0])
    ca, sa = math.cos(angle), math.sin(angle)
    rot_matrix = np.array([[ca, -sa], [sa, ca]])
    
    pa1, pc1 = rot_matrix @ pa0, rot_matrix @ pc0
    scale = 1.0 / d
    return pa1 * scale, np.array([0.0, 0.0]), pc1 * scale, r * scale

def circle_circle_intersection_nearest(c1: Point, c2: Point, r1: float, r2: float, ref_p: Point) -> Optional[Point]:
    """
    Find the intersection point of two circles nearest to a reference point.
    
    :param c1: Center of first circle as a Point.
    :param c2: Center of second circle as a Point.
    :param r1: Radius of first circle.
    :param r2: Radius of second circle.
    :param ref_p: Reference Point to choose the closest intersection.
    :return: The nearest intersection Point, or None if the circles do not intersect.
    """
    p1, p2, p_ref = np.array((c1.x, c1.y)), np.array((c2.x, c2.y)), np.array((ref_p.x, ref_p.y))
    d = np.linalg.norm(p2 - p1)
    
    if d > r1 + r2 or d < abs(r1 - r2) or d == 0: 
        return None
    
    a = (r1**2 - r2**2 + d**2) / (2 * d)
    h_squared = r1**2 - a**2
    h = math.sqrt(max(0, h_squared))
    
    p_mid = p1 + a * (p2 - p1) / d
    perp = np.array([-(p2[1] - p1[1]), p2[0] - p1[0]]) / d
    
    i1, i2 = p_mid + h * perp, p_mid - h * perp
    
    if np.linalg.norm(i1 - p_ref) < np.linalg.norm(i2 - p_ref):
        return Point(i1)
    return Point(i2)


# --- Core Heuristic Class ---

class DTPSPHeuristic:
    """
    Implementation of the DT-PSP (Delaunay Triangulation with Pruning, Steiner points, 
    and Pruning again) heuristic for the Minimum Quantum Repeater for 2-Connected 
    Networks (MinQR2C) problem.
    """
    
    def __init__(self, dln_graph: Any, d_max: float, verbose: bool = True):
        """
        Initialize the heuristic with a Delaunay scaffold and a distance constraint.
        
        :param dln_graph: A Delaunay networkx graph object containing the triangulation scaffold.
        :param d_max: Maximum allowed distance between any two connected repeaters.
        :param verbose: Whether to print detailed status messages during execution.
        """
        self.d_max = d_max
        self.verbose = verbose
        
        self.graph = copy.deepcopy(dln_graph)
        self.pos = get_pos(self.graph)
        
        self.boundary_nodes = set()
        self.boundary_edges = []
        self.edge_to_faces = None
        self.steinerized_count = 0
        self.junction_count = 0

    def set_edge_faces(self, edge_to_faces: Dict):
        """
        Inject mapping of edges to their common faces in the Delaunay Triangulation.
        
        :param edge_to_faces: Dictionary mapping edge tuples to sets of face labels.
        """
        self.edge_to_faces = edge_to_faces

    def run(self, p1=True, ear=True, p2=True, p3=True, st=True) -> nx.Graph:
        """
        Execute the full DT-PSP three-phase pipeline.
        params p1, p2, p3, st: Booleans to enable/disable each phase of the heuristic.
        :return: The final 2-connected network as a NetworkX Graph.
        """
        if self.verbose: 
            print(f"Executing DT-PSP Heuristic (D_max={self.d_max})...")
        
        if p1:
            self.phase_1_pruning(ear=ear)

            # Start following phase with the pruned boundary edges
            self.graph = nx.Graph(self.boundary_edges)
            nx.set_node_attributes(self.graph, self.pos, 'pos')
        if p2:
            self.phase_2_steiner_optimization()
            if p3:
                self.phase_3_pruning()
        if st:
            self._steinerize_all_edges()
        
        self.graph = finalize_graph_creation(self.graph)
        self.pos = get_pos(self.graph)
        
        if self.verbose:
            sol_len = sum(d.get('length', 0) for _, _, d in self.graph.edges(data=True))
            print(f"Heuristic Complete. Total Length: {sol_len:.2f}")
            
        return self.graph

    # --- Phase 1: Pruning ---

    def phase_1_pruning(self,ear=True):
        """
        Phase 1: Pruning edges from the Delaunay Triangulation to form a 2-connected path.
        Iteratively removes edges with large apex angles until a 2-connected boundary is formed.
        """
        if not self.edge_to_faces: 
            if self.verbose: print("Warning: edge_to_faces mapping missing. Skipping Phase 1.")
            return
        
        if self.verbose: print("Starting Phase 1: Pruning...")

        hull_edges = [e for e, f in self.edge_to_faces.items() if len(f) == 1]
        heap = []
        
        for e in hull_edges:
            apex = self._get_nearest_apex(e)
            ang = calculate_angle(self.pos[e[0]], self.pos[apex], self.pos[e[1]])
            heapq.heappush(heap, (-ang, e))
            self.boundary_nodes.update(e)


        while heap:
            _, edge = heapq.heappop(heap)
            apex = self._get_nearest_apex(edge)
            if not apex: 
                continue

            # If the checking face is a dangling face, consider crossing edge
            is_dangling = self.graph.degree(edge[0]) == 2 or self.graph.degree(edge[1]) == 2
            
            if is_dangling:
                self._handle_dangling_crossing(edge, heap)
            elif apex not in self.boundary_nodes:
                self.graph.remove_edge(*edge)
                
                # Add the two interior edges of the triangle to the border heap
                for next_e in [(edge[0], apex), (edge[1], apex)]:
                    next_a = self._get_nearest_apex(next_e)
                    if next_a:
                        ang = calculate_angle(self.pos[next_e[0]], self.pos[next_a], self.pos[next_e[1]])
                        heapq.heappush(heap, (-ang, next_e))
                        self.boundary_nodes.add(apex)
            else:
                self.boundary_edges.append(edge)  # Edge remains a boundary edge
            
            # self.graph = gt.compute_dist_cartesian(self.graph)

        disconnected_nodes = set(self.graph.nodes()) - self.boundary_nodes
        if disconnected_nodes and ear:
            if self.verbose:
                print(f"Adding ears to connect {len(disconnected_nodes)} disconnected nodes. (ADDEARS procedure)") 
            self._add_ears(disconnected_nodes)

    def _get_nearest_apex(self, edge: Tuple[str, str], omit_node: Optional[str] = None) -> Optional[str]:
        """
        Identify the node that on the opposite side of the edge.
        
        :param edge: Tuple (u, v) representing an edge.
        :param omit_node: Node ID to omit from consideration.
        :return: Node ID of the apex, or None if no triangle is found.
        """
        if not self.graph.has_edge(*edge): 
            return None
        nb = set(self.graph.neighbors(edge[0])) & set(self.graph.neighbors(edge[1]))
        if omit_node:
            nb = nb - {omit_node}
        if not nb: 
            return None
        return min(nb, key=lambda n: self.graph[edge[0]][n].get('length', math.inf) + self.graph[edge[1]][n].get('length', math.inf))

    def _handle_dangling_crossing(self, edge: Tuple[str, str], heap: List):
        """
        Handle cases where a non-DT edge (crossing edge) is shorter.
        
        :param edge: The popped border edge.
        :param heap: The current priority queue of border edges to be updated.
        """
        u = edge[0] if self.graph.degree(edge[0]) == 2 else edge[1]
        v = edge[1] if u == edge[0] else edge[0]
        
        s = next(n for n in self.graph.neighbors(u) if n != v)
        t = self._get_nearest_apex((s, v), omit_node=u)
        
        if not t: 
            return
        
        t = next(iter(t))
        dist_ut = math.dist(self.pos[u], self.pos[t])
        
        if dist_ut < self.graph[u][v].get('length', math.inf) and t not in self.boundary_nodes:
            self.graph.add_edge(u, t, length=dist_ut)
            self.graph.remove_edge(u, v)
            self.graph.remove_edge(s, v)
            self.boundary_nodes.add(t)
            
            for new_e in [(u, t), (s, t)]:
                new_a = self._get_nearest_apex(new_e)
                if new_a:
                    ang = calculate_angle(self.pos[new_e[0]], self.pos[new_a], self.pos[new_e[1]])
                    heapq.heappush(heap, (-ang, new_e))
        else:
            # If no valid shortcut nor exist in the boundary nodes, the edge remains a boundary edge
            self.boundary_edges.append(edge) 

    def _add_ears(self, disconnected):
        """
        Ensure connectivity for nodes not reached by the pruning cycle (ADDEARS procedure).
        Attempts to connect disconnected ground nodes with minimal edge lengths.
        """
        if not disconnected: 
            return
        
        # 1. Initialize tracking structures for O(1) lookups
        # vertex_degrees tracks how many times a node appears in self.boundary_edges
        vertex_degrees = Counter()
        for u, v in self.boundary_edges:
            vertex_degrees[u] += 1
            vertex_degrees[v] += 1

        boundary_set = set(self.boundary_edges)
        boundary_edges_heapq = [] 
        non_boundary_edges_heapq = []

        # 2. Build Heaps
        for u in disconnected:
            for v in self.graph.neighbors(u):
                weight = self.graph[u][v].get('length', math.inf)
                edge = (u, v)
                if v in self.boundary_nodes:
                    heapq.heappush(boundary_edges_heapq, (weight, edge))
                else:
                    heapq.heappush(non_boundary_edges_heapq, (weight, edge))
        
        # Helper to process heaps and avoid repeating code
        def process_heap(heap):
            while heap:
                _, (u_pop, v_pop) = heapq.heappop(heap)
                
                # Check degree of the disconnected node (u_pop)
                # and ensure the edge (or its reverse) isn't already present
                if vertex_degrees[u_pop] < 2:
                    if (u_pop, v_pop) not in boundary_set and (v_pop, u_pop) not in boundary_set:
                        # Update all tracking structures
                        new_edge = (u_pop, v_pop)
                        self.boundary_edges.append(new_edge)
                        boundary_set.add(new_edge)
                        vertex_degrees[u_pop] += 1
                        vertex_degrees[v_pop] += 1

        # 3. Execute logic for both heaps
        process_heap(non_boundary_edges_heapq)
        process_heap(boundary_edges_heapq)
        
        # boundary_edges_heapq = [] # Edges connecting boundary nodes to disconnected nodes, prioritized by length
        # non_boundary_edges_heapq = [] # Edges connecting disconnected nodes to each other, prioritized by length
        # for u in disconnected:
        #     for v in self.graph.neighbors(u):
        #         if v in self.boundary_nodes:
        #             heapq.heappush(boundary_edges_heapq, (self.graph[u][v].get('length', math.inf), (u, v)))
        #         else:
        #             heapq.heappush(non_boundary_edges_heapq, (self.graph[u][v].get('length', math.inf), (u, v)))
        
        # while non_boundary_edges_heapq:
        #     _, pop_edge = heapq.heappop(non_boundary_edges_heapq)
        #     degree_count = sum((u, v).count(pop_edge[0]) for u, v in self.boundary_edges)
        #     if degree_count < 2 and ((pop_edge[0],pop_edge[1]) not in self.boundary_edges and (pop_edge[1],pop_edge[0]) not in self.boundary_edges):
        #         self.boundary_edges.append(pop_edge)

        # while boundary_edges_heapq:
        #     _, pop_edge = heapq.heappop(boundary_edges_heapq)
        #     degree_count = sum((u, v).count(pop_edge[0]) for u, v in self.boundary_edges)
        #     if degree_count < 2 and ((pop_edge[0],pop_edge[1]) not in self.boundary_edges and (pop_edge[1],pop_edge[0]) not in self.boundary_edges):
        #         self.boundary_edges.append(pop_edge)


    # --- Phase 2: Steiner Optimization ---

    def phase_2_steiner_optimization(self):
        """
        Phase 2: Steiner optimization using 3-star topological transformations.
        Reduces total repeaters by replacing chains of V-shapes with Y-shapes (3-stars)
        if the cumulative cost is lower.
        """
        if self.verbose: print("Starting Phase 2: Steiner Optimization...")

        # Extract the boundary cycle nodes in traversal order
        boundary_cycle = self._get_boundary_cycle()
        if not boundary_cycle:
            if self.verbose: print("No boundary cycle found for 3-star optimization.")
            return

        n_cycle = len(boundary_cycle)
        if n_cycle < 3:
            return

        # Find a starting point where angle >= 120 to correctly identify chains
        start_idx = 0
        for i in range(n_cycle):
            u = boundary_cycle[i]
            v = boundary_cycle[(i + 1) % n_cycle]
            w = boundary_cycle[(i + 2) % n_cycle]
            if calculate_angle(self.pos[u], self.pos[v], self.pos[w]) >= 120:
                start_idx = (i + 1) % n_cycle
                break

        current_chain = []
        y_chain_cost = 0
        v_chain_cost = 0
        optimize_chain_end = True

        # Iterate through the cycle once (plus wrap around to handle the last chain)
        for i in range(n_cycle + 1):
            idx = (start_idx + i) % n_cycle
            
            u = boundary_cycle[idx]
            v = boundary_cycle[(idx + 1) % n_cycle]
            w = boundary_cycle[(idx + 2) % n_cycle]
            
            angle_v = calculate_angle(self.pos[u], self.pos[v], self.pos[w])
            
            if angle_v < 120:
                p_u, p_v, p_w = Point(self.pos[u]), Point(self.pos[v]), Point(self.pos[w])
                p_f = find_fermat_point(p_u, p_v, p_w)
                if p_f:
                    opt_cost, opt_p = self._three_point_steiner_math(p_u, p_v, p_w, p_f)
                    
                    # Calculate incremental based cost (matches notebook chain costing)
                    new_based_cost = 0
                    if len(current_chain) == 0:
                        dist_uv = math.dist(self.pos[u], self.pos[v])
                        new_based_cost += math.ceil((dist_uv - self.d_max) / self.d_max)
                    
                    dist_vw = math.dist(self.pos[v], self.pos[w])
                    new_based_cost += math.ceil((dist_vw - self.d_max) / self.d_max)
                    
                    # Y-chain and V-chain comparison
                    if (y_chain_cost + opt_cost <= v_chain_cost + new_based_cost and not current_chain): # First chain entry, allow equal cost to start the chain
                        current_chain.append({'nodes': (u, v, w), 'point': opt_p, 'cost': opt_cost})
                        y_chain_cost += opt_cost
                        v_chain_cost += new_based_cost
                        optimize_chain_end = False
                    elif (y_chain_cost + opt_cost < v_chain_cost + new_based_cost and current_chain): # Subsequent chain entry, require strictly less cost to continue the chain
                        current_chain.append({'nodes': (u, v, w), 'point': opt_p, 'cost': opt_cost})
                        y_chain_cost += opt_cost
                        v_chain_cost += new_based_cost
                        optimize_chain_end = False
                    elif (y_chain_cost + opt_cost == v_chain_cost + new_based_cost and current_chain): # If costs are exactly equal, we can still chain but only if it's not the first entry (to avoid starting a chain with no cost benefit)
                        optimize_chain_end = True
                    else: # No cost benefit, end the current chain if it exists
                        optimize_chain_end = True
                else: # No valid Steiner point found, end the current chain if it exists
                    optimize_chain_end = True
            else: # Angle >= 120, end the current chain if it exists
                optimize_chain_end = True


            
            if (optimize_chain_end or i == n_cycle) and len(current_chain) > 1:
                self._apply_steiner_chain(current_chain, y_chain_cost, v_chain_cost)
                
                # Reset for next chain
                current_chain = []
                y_chain_cost = 0 # Reset y_chain_cost
                v_chain_cost = 0
                optimize_chain_end = False
            elif optimize_chain_end and len(current_chain) <= 1:
                
                # Reset for next chain
                current_chain = []
                y_chain_cost = 0 # Reset y_chain_cost
                v_chain_cost = 0
                optimize_chain_end = False
            else:
                pass # Continue accumulating the current chain
            

    def _get_boundary_cycle(self) -> List[str]:
        """Ordered list of nodes along the boundary cycle based on Phase 1 results."""
        if not self.boundary_edges:
            return []
            
        adj = defaultdict(list)
        for u, v in self.boundary_edges:
            adj[u].append(v)
            adj[v].append(u)
            
        if not adj:
            return []
            
        start_node = next(iter(adj))
        cycle = []
        curr = start_node
        prev = None
        
        while True:
            cycle.append(curr)
            # Cycle nodes should have degree 2 in the boundary subgraph
            next_nodes = [n for n in adj[curr] if n != prev]
            if not next_nodes or next_nodes[0] == start_node:
                break
            prev = curr
            curr = next_nodes[0]
            
        return cycle

    def _apply_steiner_chain(self, chain: List[Dict], y_chain_cost: int, v_chain_cost: int):
        """Replace the chain of triangulation edges with Steiner junctions if beneficial."""
        if self.verbose:
            print(f"Applying Steiner chain (len={len(chain)}): Total Steiner Cost {y_chain_cost} vs Based Cost {v_chain_cost}")
            
        for entry in chain:
            u, v, w = entry['nodes']
            opt_p = entry['point']
            
            # Remove direct edges along the cycle path
            if self.graph.has_edge(u, v):
                self.graph.remove_edge(u, v)
                if (u, v) in self.boundary_edges: self.boundary_edges.remove((u, v))
                elif (v, u) in self.boundary_edges: self.boundary_edges.remove((v, u))
            if self.graph.has_edge(v, w):
                self.graph.remove_edge(v, w)
                if (v, w) in self.boundary_edges: self.boundary_edges.remove((v, w))
                elif (w, v) in self.boundary_edges: self.boundary_edges.remove((w, v))
            if self.graph.has_edge(w, u):
                self.graph.remove_edge(w, u)
                if (w, u) in self.boundary_edges: self.boundary_edges.remove((w, u))
                elif (u, w) in self.boundary_edges: self.boundary_edges.remove((u, w))
            
            # Add junction node
            j_node = f"J{self.junction_count}"
            self.junction_count += 1
            self.boundary_nodes.add(j_node)
            self.graph.add_node(j_node, pos=(opt_p.x, opt_p.y), type='junction_node')
            self.pos[j_node] = (opt_p.x, opt_p.y)
            
            # Connect junction to terminals
            for target in [u, v, w]:
                self.boundary_edges.append((j_node, target))
                self.graph.add_edge(j_node, target, length=math.dist(self.pos[j_node], self.pos[target]))

    def _steinerize_all_edges(self):
        """Subdivide any edge exceeding D_max into a chain of segments."""
        for u, v in list(self.graph.edges()):
            self._add_steiner_path(u, v)

    def _find_candidate_triples(self) -> List[Tuple[str, str, str]]:
        """Identify non-obtuse triples suitable for 3-star topological swaps."""
        triples = []
        for v in self.graph.nodes():
            if self.graph.nodes[v].get('type') == 'steiner_node':
                continue
                
            nb = list(self.graph.neighbors(v))
            if len(nb) >= 2:
                for u, w in itertools.combinations(nb, 2):
                    if calculate_angle(self.pos[u], self.pos[v], self.pos[w]) < 120:
                        triples.append((u, v, w))
        return triples

    def _optimize_3star(self, u: str, v: str, w: str):
        """
        Legacy single-triple optimizer. Superseded by chain optimization in Phase 2.
        """
        pass

    def _three_point_steiner_math(self, pa: Point, pb: Point, pc: Point, pf: Point) -> Tuple[int, Point]:
        """
        Solve the Equation (6) optimization problem to find the optimal junction placement.
        
        :param pa: Terminal A Point.
        :param pb: Terminal B Point.
        :param pc: Terminal C Point.
        :param pf: Preliminary Fermat Point.
        :return: Tuple containing the optimized repeater cost and the junction Point.
        """
        def get_ijk(a, b, c, x, r): 
            return math.ceil(x.distance(a)/r), math.ceil(x.distance(b)/r), math.ceil(x.distance(c)/r)
        
        i_f, j_f, k_f = get_ijk(pa, pb, pc, pf, self.d_max)
        t_base = i_f + j_f + k_f - 2
        
        # Trial configurations based on discrete cost offsets
        params = [
            (i_f-2, j_f, k_f), (i_f-3, j_f, k_f+1), (i_f-4, j_f, k_f+2), (i_f-3, j_f+1, k_f),
            (i_f-1, j_f, k_f), (i_f-2, j_f, k_f+1), (i_f-3, j_f, k_f+2), (i_f-2, j_f+1, k_f)
        ]
        
        for i, p in enumerate(params):
            if sum(p) == (t_base + (0 if i < 4 else 1)):
                ri, rj, rk = self._calc_eq6_normalize(pa, pb, pc, p[0], p[1], p[2], t_base)
                if ri is not None:
                    p_j = circle_circle_intersection_nearest(pb, pc, rj*self.d_max, rk*self.d_max, pa)
                    if p_j: 
                        return (t_base + (0 if i < 4 else 1) - 2, p_j)
                        
        return t_base, pf

    def _calc_eq6_normalize(self, pa, pb, pc, i, j, k, t):
        """
        Calculate valid discrete hop counts by solving the quartic derived from Shin & Choi (2023).
        
        :param pa: Terminal A Point.
        :param pb: Terminal B Point.
        :param pc: Terminal C Point.
        :param i, j, k: Target hop counts to terminals A, B, C.
        :param t: Baseline total hop count.
        :return: Tuple of valid hop counts (ci, cj, ck) or (None, None, None).
        """
        pa_n, pb_n, pc_n, r_n = normalize_points((pa.x, pa.y), (pb.x, pb.y), (pc.x, pc.y), self.d_max)
        xa, ya = pa_n[0], pa_n[1]
        
        a = (((j - k) * r_n) + 1) / 2
        b, s, c0, m = a - xa, a * (1 - a) * r_n, r_n * (t + 2) - 1, (2 * a - 1) * r_n
        
        a2, a1, a0 = m**2 + 4*s*r_n - 4*r_n**2, 2*m*b + 4*s + 4*r_n*c0, b**2 + ya**2 - c0**2
        coeffs = [a2**2, 2*a2*a1, a1**2 + 2*a2*a0 - 16*ya**2*s*r_n, 2*a1*a0 - 16*ya**2*s, a0**2]
        
        # Sort roots to establish validity intervals
        roots = sorted([r.real for r in np.roots(coeffs) if abs(r.imag) < 1e-10])
        sub = (j + k) / 2 + 1 / (2 * r_n)
        
        for idx in range(len(roots) - 1):
            mid = (roots[idx] + roots[idx+1]) / 2
            if np.polyval(coeffs, mid) <= 1e-10:
                # Check for integer shifts z in the valid interval
                for z in range(math.ceil(roots[idx] - sub), math.floor(roots[idx+1] - sub) + 1):
                    ci, cj, ck = i - 2*z, j + z, k + z
                    p_j = circle_circle_intersection_nearest(Point(0,0), Point(1,0), cj*r_n, ck*r_n, Point(xa, ya))
                    if p_j and p_j.distance(Point(xa, ya)) <= ci*r_n: 
                        return ci, cj, ck
        return None, None, None

    def _add_steiner_path(self, u: str, v: str):
        """
        Replace a single edge (u, v) with a chain of segments if it exceeds D_max.
        
        :param u: First node ID.
        :param v: Second node ID.
        """
        length = math.dist(self.pos[u], self.pos[v])
        if length <= self.d_max: 
            return
            
        num = math.ceil(length / self.d_max)
        if self.graph.has_edge(u, v):
            self.graph.remove_edge(u, v)
            
        prev = u
        for i in range(1, num):
            frac = i / num
            p = (
                self.pos[u][0] + frac*(self.pos[v][0]-self.pos[u][0]), 
                self.pos[u][1] + frac*(self.pos[v][1]-self.pos[u][1])
            )
            s = f"S{self.steinerized_count}"
            self.steinerized_count += 1
            
            self.graph.add_node(s, pos=p, type='steiner_node')
            self.pos[s] = p
            self.graph.add_edge(prev, s, length=math.dist(self.pos[prev], p))
            prev = s
            
        self.graph.add_edge(prev, v, length=math.dist(self.pos[prev], self.pos[v]))

    # --- Phase 3: Secondary Pruning ---

    def phase_3_pruning(self):
        """
        Phase 3: Pruning redundant junction nodes that do not reduce the repeater count 
        or enhance connectivity.
        """
        junctions = [n for n, d in self.graph.nodes(data=True) if d.get('type') == 'junction_node']
        for s in junctions:
            terminals = self._get_leaf_terminals(s)
            if len(terminals) == 3 and all(self.graph.degree(t) >= 3 for t in terminals):
                if self.verbose: 
                    print(f"Pruning redundant junction {s}")
                
                # Cleanup: collect all intermediate steiner nodes associated with this junction - used if _steinerize_all_edges is called before this phase, to avoid leaving orphaned steiner nodes in the graph
                # paths_to_remove = set()
                # for nb in self.graph.neighbors(s):
                #     curr, visited = nb, {s}
                #     while self.graph.nodes[curr].get('type') == 'steiner_node':
                #         paths_to_remove.add(curr)
                #         visited.add(curr)
                #         nxt = [n for n in self.graph.neighbors(curr) if n not in visited]
                #         if not nxt: break
                #         curr = nxt[0]

                # for p_node in paths_to_remove:
                #     self.graph.remove_node(p_node)
                # self.steinerized_count -= len(paths_to_remove)
                # ----------- Cleanup complete -----------
                
                self.graph.remove_node(s)
                self.junction_count -= 1

    def _get_leaf_terminals(self, start: str) -> List[str]:
        """
        Trace paths from a junction through Steiner nodes to identify ground terminals.
        
        :param start: Starting junction node ID.
        :return: List of ground terminal node IDs reachable from the junction.
        """
        leafs = []
        for nb in list(self.graph.neighbors(start)):
            curr, visited = nb, {start}
            while self.graph.nodes[curr].get('type') == 'steiner_node':
                nxt = [n for n in self.graph.neighbors(curr) if n not in visited]
                if not nxt: break
                visited.add(curr)
                curr = nxt[0]
            leafs.append(curr)
        return leafs

class DTPSPResult(NamedTuple):
    graph: object
    is_hamiltonian: bool
    length: float
    steinerized_count: int
    junction_count: int
    boundary_nodes: list
    boundary_edges: list

def g2con_from_dt(dln_graph: Any, edge_to_faces: Dict, d_max: float, p1: bool = True, ear: bool =True, p2: bool = True, p3: bool = True, st: bool = True, verbose: bool = True):
    """
    Legacy wrapper for the DTPSPHeuristic class to maintain compatibility with existing code.
    
    :param dln: Delaunay graph.
    :param pos: Original node positions.
    :param edge_to_faces: Edge-to-face mapping.
    :param d_max: Distance constraint.
    :param p1: Boolean to enable/disable Phase 1.
    :param p2: Boolean to enable/disable Phase 2.
    :param p3: Boolean to enable/disable Phase 3.
    :param st: Boolean to enable/disable steinerization of all edges.
    :param verbose: Verbose output flag.
    :return: Tuple of (graph, is_hamiltonian, total_length, boundary_nodes, edges).
    """
    h = DTPSPHeuristic(dln_graph, d_max, verbose)
    h.set_edge_faces(edge_to_faces)
    g = h.run(p1=p1, ear=ear, p2=p2, p3=p3, st=st)
    
    is_ham = len(h.boundary_nodes) == len(dln_graph.nodes())
    sol_len = sum(d.get('length', 0) for _, _, d in g.edges(data=True))
    
    return DTPSPResult(g, is_ham, sol_len, h.steinerized_count, h.junction_count, h.boundary_nodes, h.boundary_edges)
