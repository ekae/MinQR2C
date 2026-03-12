# 2-Connected Quantum Networks Optimization

This repository contains Python tools and heuristics for deploying 2-connected quantum networks using drone-based repeaters, optimizing for the minimum number of Quantum Repeaters (QRs) subject to a maximum distance constraint ($D_{max}$). 

The algorithms presented here rely on Graph Theory, Delaunay Triangulations, and bounded-edge length Steiner Tree formulations as introduced in:
- *Deploying 2-connected quantum networks with minimum number of drone-based repeaters* (Sripotchanart et al.)
- *An efficient 3-approximation algorithm for the Steiner tree problem with the minimum number of Steiner points and bounded edge length* (Shin & Choi, 2023)

## Files Overview
- `two_cest_heu.py`: Implementation of the 3-terminal exact algorithm (AlgB) and geometrical helper functions (e.g., Fermat point calculation, optimal Steiner cell evaluation).
- `graph_tools.py`: Visualization and network generation tools for maintaining and drawing components such as repeater nodes and terminal quantum computers.
- `delaunay_tools.py`: Tools for building the initial 2-connected scaffolds using Delaunay Triangulation.

## Algorithm Insights
The logic minimizes required quantum repeaters by identifying optimal junction points ($p_J$) for any 3-star configuration formed by terminal points ($p_a$, $p_b$, $p_c$), as mathematically modeled by the quartic Equation (6) from Shin & Choi.

### Key Capabilities
- **Fermat Point Initialization**: Generates the classical Torricelli point ($p_F$) for initial topology assessment.
- **Bounded-Edge Steinerization**: Applies segment constraints so that no two quantum elements exceed $D_{max}$ (or $R$) in distance.
- **Convex Cell Junction Localization**: Explores valid geometric convex regions to determine the absolute optimal Steiner deployment for 3 terminals in constant time.