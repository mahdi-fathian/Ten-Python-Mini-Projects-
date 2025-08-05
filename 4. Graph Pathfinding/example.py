

from graph_pathfinder import Graph, PathFinder

def main():
    # Create a new graph
    graph = Graph()
    
    # Add some cities with their coordinates (for A* heuristic)
    cities = {
        'Tehran': (0, 0),
        'Shiraz': (2, 1),
        'Isfahan': (1, 1),
        'Mashhad': (3, 0.5),
        'Tabriz': (-1, 1),
        'Yazd': (1, -1),
        'Kerman': (2, -1)
    }
    
    # Add nodes to the graph
    for city, pos in cities.items():
        graph.add_node(city, pos=pos)
    
    # Add edges with distances (weights)
    edges = [
        ('Tehran', 'Tabriz', 600),
        ('Tehran', 'Isfahan', 400),
        ('Tehran', 'Mashhad', 900),
        ('Isfahan', 'Shiraz', 500),
        ('Isfahan', 'Yazd', 300),
        ('Shiraz', 'Kerman', 600),
        ('Yazd', 'Kerman', 400),
        ('Mashhad', 'Shiraz', 1200),
        ('Tabriz', 'Isfahan', 800)
    ]
    
    for city1, city2, dist in edges:
        graph.add_edge(city1, city2, dist)
    
    # Create a pathfinder instance
    pathfinder = PathFinder(graph)
    
    # Example 1: Find path using BFS (unweighted)
    print("\n=== Example 1: BFS (unweighted) ===")
    path, cost = pathfinder.bfs('Tehran', 'Kerman')
    if path:
        print(f"Path: {' -> '.join(path)}")
        print(f"Number of hops: {cost}")
    else:
        print("No path found!")
    
    # Example 2: Find path using Dijkstra's algorithm (weighted)
    print("\n=== Example 2: Dijkstra's Algorithm (weighted) ===")
    path, cost = pathfinder.dijkstra('Tehran', 'Kerman')
    if path:
        print(f"Path: {' -> '.join(path)}")
        print(f"Total distance: {cost} km")
    else:
        print("No path found!")
    
    # Example 3: Find path using A* algorithm (weighted with heuristic)
    print("\n=== Example 3: A* Search (with heuristic) ===")
    path, cost = pathfinder.astar('Tehran', 'Kerman')
    if path:
        print(f"Path: {' -> '.join(path)}")
        print(f"Total distance: {cost} km")
    else:
        print("No path found!")
    
    # Visualize the final path
    if path:
        print("\nVisualizing the path...")
        pathfinder.visualize(path, "Shortest Path from Tehran to Kerman")
    
    # Example 4: Save and load graph
    print("\n=== Example 4: Saving and Loading Graph ===")
    graph.save_to_file("iran_cities.json")
    loaded_graph = Graph.load_from_file("iran_cities.json")
    print(f"Graph saved and loaded successfully. Nodes: {len(loaded_graph.get_nodes())}, "
          f"Edges: {len(loaded_graph.get_edges())}")
    
    # Example 5: Interactive demo
    print("\n=== Example 5: Interactive Demo ===")
    print("Launching interactive demo...")
    from graph_pathfinder import interactive_demo
    interactive_demo()

if __name__ == "__main__":
    main()
