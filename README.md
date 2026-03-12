# 2-Connected Quantum Networks Optimization

This repository contains Python tools and heuristics for deploying 2-connected quantum networks using drone-based repeaters. The primary goal is to minimize the number of Quantum Repeaters (QRs) while ensuring 2-vertex connectivity and satisfying a maximum distance constraint ($D_{max}$).

The algorithms are based on Graph Theory, Delaunay Triangulations, and Bounded-Edge Length Steiner Tree formulations as introduced in:
- *Deploying 2-connected quantum networks with minimum number of drone-based repeaters* (Sripotchanart et al.)
- *An efficient 3-approximation algorithm for the Steiner tree problem with the minimum number of Steiner points and bounded edge length* (Shin & Choi, 2023)

## Files Overview
- `dt_psp_heuristic.py`: The core implementation of the three-phase DT-PSP heuristic. Includes the `DTPSPHeuristic` class and the optimal 3-terminal Steiner math.
- `delaunay_tools.py`: Utilities for generating Delaunay Triangulations and extracting topological face/edge relationships (`edge_to_faces`, `face_positions`).
- `graph_tools.py`: Visualization tools for drawing networks and helper functions for distance and graph standardization.
- `dt_psp_heuristic_old.py`: Legacy procedural implementation of the pruning heuristic.

## The DT-PSP Heuristic Pipeline
The `DTPSPHeuristic` class implements a three-phase optimization workflow:

1.  **Phase 1: Edge Pruning**: Iteratively removes boundary edges from the Delaunay Triangulation based on apex angles to form a 2-connected cycle.
2.  **Phase 2: Steiner Optimization**: Identifies chains of V-shaped triples along the boundary and replaces them with Y-shaped 3-star junctions using the Shin & Choi Equation (6) optimization. It uses a **cumulative chain costing** logic to ensure net reduction in repeaters.
3.  **Phase 3: Junction Pruning**: Removes redundant Steiner junctions that do not contribute to QR reduction or required connectivity.

## Usage Example

```python
import networkx as nx
from delaunay_tools import init_delaunay_graph_data
from dt_psp_heuristic import DTPSPHeuristic

# 1. Prepare data
DLN, pos, face_positions, face_to_edges, edge_to_faces = init_delaunay_graph_data(points)

# 2. Initialize and run heuristic
d_max = 1.0
heuristic = DTPSPHeuristic(DLN, d_max, verbose=True)
heuristic.set_edge_faces(edge_to_faces)

# 3. Get results
result_graph = heuristic.run()
```

For backward compatibility, the `g2con_from_dt` wrapper is also available:

```python
from dt_psp_heuristic import g2con_from_dt
result = g2con_from_dt(DLN.G, edge_to_faces, d_max)
print(f"Total length: {result.length}, Hamiltonian: {result.is_hamiltonian}")
```

## Algorithm Insights
The optimization logic determines the absolute optimal junction point ($p_J$) for any 3-terminal set in constant time by solving a quartic polynomial. The "chaining" strategy allows the algorithm to overcome local optima by evaluating the cumulative benefit of multiple adjacent 3-star transformations.

### Key Capabilities
- **Fermat Point Initialization**: Uses the Torricelli point as a starting candidate for topology refinement.
- **Bounded-Edge Steinerization**: Automatically subdivides edges into segments $\le D_{max}$.
- **2-Connected Cycle Formation**: Preserves network reliability through robust graph pruning and "Add Ears" connectivity logic.
