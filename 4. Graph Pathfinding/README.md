# Graph Pathfinding Project

A Python implementation of various pathfinding algorithms for graphs, including BFS, Dijkstra's, and A* search. This project provides tools to find the shortest path between nodes in a graph with support for weighted and unweighted edges.

## Features

- Multiple pathfinding algorithms:
  - Breadth-First Search (BFS) - for unweighted graphs
  - Dijkstra's Algorithm - for weighted graphs with non-negative edges
  - A* Search - for weighted graphs with heuristics
- Support for both directed and undirected graphs
- Visualization of the graph and found paths
- Interactive command-line interface
- Load/save graph from/to JSON files
- Support for custom heuristics in A* search

## Requirements

- Python 3.6+
- Required packages:
  - networkx (for graph visualization)
  - matplotlib (for plotting)
  - numpy (for some calculations)

## Installation

1. Clone the repository
2. Install the required packages:
   ```
   pip install networkx matplotlib numpy
   ```

## Usage

### Basic Usage

```python
from graph_pathfinder import Graph, PathFinder

# Create a graph
graph = Graph()
graph.add_edge("A", "B", 1)
graph.add_edge("B", "C", 2)
graph.add_edge("A", "C", 4)

# Find shortest path using BFS
pathfinder = PathFinder(graph)
path, cost = pathfinder.find_path("A", "C", algorithm="bfs")
print(f"Path: {path}, Cost: {cost}")

# Find shortest path using Dijkstra's algorithm
path, cost = pathfinder.find_path("A", "C", algorithm="dijkstra")
print(f"Path: {path}, Cost: {cost}")

# Visualize the graph
pathfinder.visualize()
```

### Interactive Mode

Run the interactive mode:

```bash
python graph_pathfinder.py
```

### Graph File Format

Graphs can be loaded from and saved to JSON files with the following format:

```json
{
    "directed": false,
    "nodes": ["A", "B", "C", "D"],
    "edges": [
        {"from": "A", "to": "B", "weight": 1},
        {"from": "B", "to": "C", "weight": 2},
        {"from": "A", "to": "C", "weight": 4},
        {"from": "C", "to": "D", "weight": 1}
    ]
}
```

## Algorithms

### Breadth-First Search (BFS)
- **Type**: Unweighted
- **Guarantees**: Shortest path in terms of number of edges
- **Time Complexity**: O(V + E)
- **Space Complexity**: O(V)

### Dijkstra's Algorithm
- **Type**: Weighted (non-negative weights)
- **Guarantees**: Shortest path in terms of total weight
- **Time Complexity**: O((V + E) log V) with binary heap
- **Space Complexity**: O(V)

### A* Search
- **Type**: Weighted with heuristics
- **Guarantees**: Optimal with admissible heuristic
- **Time Complexity**: Depends on heuristic
- **Space Complexity**: O(V)

## Examples

### Creating a Graph Programmatically

```python
from graph_pathfinder import Graph, PathFinder

# Create a graph
graph = Graph(directed=False)

# Add nodes
graph.add_node("A", pos=(0, 0))
graph.add_node("B", pos=(1, 1))
graph.add_node("C", pos=(2, 0))
graph.add_node("D", pos=(1, -1))

# Add edges with weights
graph.add_edge("A", "B", 1)
graph.add_edge("B", "C", 2)
graph.add_edge("A", "C", 4)
graph.add_edge("C", "D", 1)

# Save graph to file
graph.save_to_file("example_graph.json")
```

### Loading a Graph from File

```python
from graph_pathfinder import Graph, PathFinder

# Load graph from file
graph = Graph.load_from_file("example_graph.json")

# Find and visualize path
pathfinder = PathFinder(graph)
path, cost = pathfinder.find_path("A", "D", algorithm="a_star")
pathfinder.visualize(path=path)
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
