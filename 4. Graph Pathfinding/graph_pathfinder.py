
import json
import math
import heapq
import random
from typing import Dict, List, Tuple, Optional, Callable, Any, Union
from collections import deque, defaultdict
import networkx as nx
import matplotlib.pyplot as plt
import numpy as np

class Graph:
   
    
    def __init__(self, directed: bool = False):
       
        self.nodes: Dict[str, Dict[str, Any]] = {}  # Node data
        self.edges: Dict[str, Dict[str, float]] = {}  # Adjacency list
        self.directed = directed
    
    def add_node(self, node: str, **attrs) -> None:
      
        if node not in self.nodes:
            self.nodes[node] = {}
            self.edges[node] = {}
        self.nodes[node].update(attrs)
    
    def add_edge(self, node1: str, node2: str, weight: float = 1.0) -> None:
       
        # Add nodes if they don't exist
        self.add_node(node1)
        self.add_node(node2)
        
        # Add edge in both directions for undirected graphs
        self.edges[node1][node2] = weight
        if not self.directed:
            self.edges[node2][node1] = weight
    
    def remove_edge(self, node1: str, node2: str) -> None:
       
        if node1 in self.edges and node2 in self.edges[node1]:
            del self.edges[node1][node2]
            if not self.directed and node2 in self.edges and node1 in self.edges[node2]:
                del self.edges[node2][node1]
    
    def get_neighbors(self, node: str) -> Dict[str, float]:
        
        return self.edges.get(node, {})
    
    def get_edge_weight(self, node1: str, node2: str) -> float:
       
        return self.edges.get(node1, {}).get(node2, float('inf'))
    
    def get_nodes(self) -> List[str]:
       
        return list(self.nodes.keys())
    
    def get_edges(self) -> List[Tuple[str, str, float]]:
        
        edges = []
        for node1, neighbors in self.edges.items():
            for node2, weight in neighbors.items():
                if not self.directed and (node2, node1, weight) not in edges:
                    edges.append((node1, node2, weight))
                elif self.directed:
                    edges.append((node1, node2, weight))
        return edges
    
    def to_networkx(self) -> nx.Graph:
        
        G = nx.DiGraph() if self.directed else nx.Graph()
        
        # Add nodes with attributes
        for node, attrs in self.nodes.items():
            G.add_node(node, **attrs)
        
        # Add edges with weights
        for node1, neighbors in self.edges.items():
            for node2, weight in neighbors.items():
                G.add_edge(node1, node2, weight=weight)
        
        return G
    
    def save_to_file(self, filename: str) -> None:
        
        data = {
            "directed": self.directed,
            "nodes": [{"id": node, **attrs} for node, attrs in self.nodes.items()],
            "edges": [
                {"from": node1, "to": node2, "weight": weight}
                for node1, neighbors in self.edges.items()
                for node2, weight in neighbors.items()
            ]
        }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
    
    @classmethod
    def load_from_file(cls, filename: str) -> 'Graph':
       
        with open(filename, 'r') as f:
            data = json.load(f)
        
        graph = cls(directed=data.get("directed", False))
        
        # Add nodes with attributes
        for node_data in data["nodes"]:
            node_id = node_data.pop("id")
            graph.add_node(node_id, **node_data)
        
        # Add edges
        for edge in data["edges"]:
            graph.add_edge(edge["from"], edge["to"], edge["weight"])
        
        return graph
    
    def generate_random(self, num_nodes: int, edge_prob: float = 0.3, 
                       min_weight: float = 1.0, max_weight: float = 10.0) -> None:
        
        self.nodes = {}
        self.edges = {}
        
        # Create nodes
        for i in range(num_nodes):
            node_name = chr(65 + i)  # A, B, C, ...
            self.add_node(node_name, pos=(random.random(), random.random()))
        
        # Create edges
        nodes = list(self.nodes.keys())
        for i, node1 in enumerate(nodes):
            for node2 in nodes[i+1:]:
                if random.random() < edge_prob:
                    weight = random.uniform(min_weight, max_weight)
                    self.add_edge(node1, node2, weight)


class PathFinder:
    
    
    def __init__(self, graph: Graph):
        
        self.graph = graph
    
    def bfs(self, start: str, goal: str) -> Tuple[List[str], float]:
       
        if start == goal:
            return [start], 0
        
        queue = deque([(start, [start])])
        visited = {start}
        
        while queue:
            current, path = queue.popleft()
            
            for neighbor in self.graph.get_neighbors(current):
                if neighbor not in visited:
                    if neighbor == goal:
                        return path + [neighbor], len(path)  # Number of edges
                    
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        
        return [], float('inf')
    
    def dijkstra(self, start: str, goal: str) -> Tuple[List[str], float]:
      
        if start == goal:
            return [start], 0
        
        # Priority queue: (distance, current_node, path)
        heap = [(0, start, [start])]
        distances = {node: float('inf') for node in self.graph.get_nodes()}
        distances[start] = 0
        
        while heap:
            current_dist, current, path = heapq.heappop(heap)
            
            if current == goal:
                return path, current_dist
            
            if current_dist > distances[current]:
                continue
            
            for neighbor, weight in self.graph.get_neighbors(current).items():
                distance = current_dist + weight
                
                if distance < distances[neighbor]:
                    distances[neighbor] = distance
                    heapq.heappush(heap, (distance, neighbor, path + [neighbor]))
        
        return [], float('inf')
    
    def astar(self, start: str, goal: str, 
             heuristic: Optional[Callable[[str, str], float]] = None) -> Tuple[List[str], float]:
        
        if start == goal:
            return [start], 0
        
        # Default heuristic: Euclidean distance if node positions are available
        if heuristic is None:
            def default_heuristic(a: str, b: str) -> float:
                pos_a = self.graph.nodes[a].get('pos')
                pos_b = self.graph.nodes[b].get('pos')
                if pos_a and pos_b:
                    return math.sqrt((pos_a[0] - pos_b[0])**2 + (pos_a[1] - pos_b[1])**2)
                return 0  # Fall back to Dijkstra's if no positions
            
            heuristic = default_heuristic
        
        # Priority queue: (f_score, g_score, current_node, path)
        heap = [(0, 0, start, [start])]
        g_scores = {node: float('inf') for node in self.graph.get_nodes()}
        g_scores[start] = 0
        
        while heap:
            _, g_score, current, path = heapq.heappop(heap)
            
            if current == goal:
                return path, g_score
            
            if g_score > g_scores[current]:
                continue
            
            for neighbor, weight in self.graph.get_neighbors(current).items():
                tentative_g_score = g_score + weight
                
                if tentative_g_score < g_scores[neighbor]:
                    g_scores[neighbor] = tentative_g_score
                    f_score = tentative_g_score + heuristic(neighbor, goal)
                    heapq.heappush(heap, (f_score, tentative_g_score, neighbor, path + [neighbor]))
        
        return [], float('inf')
    
    def find_path(self, start: str, goal: str, algorithm: str = "a_star", 
                 **kwargs) -> Tuple[List[str], float]:
       
        if algorithm == "bfs":
            return self.bfs(start, goal)
        elif algorithm == "dijkstra":
            return self.dijkstra(start, goal)
        elif algorithm == "a_star":
            return self.astar(start, goal, **kwargs)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
    
    def visualize(self, path: Optional[List[str]] = None, title: str = "Graph Visualization") -> None:
      
        G = self.graph.to_networkx()
        
        # Get node positions if available, otherwise use spring layout
        pos = {}
        for node in G.nodes():
            if 'pos' in G.nodes[node]:
                pos[node] = G.nodes[node]['pos']
        
        if not pos:
            pos = nx.spring_layout(G)
        
        plt.figure(figsize=(10, 8))
        
        # Draw the graph
        nx.draw_networkx_nodes(G, pos, node_size=500, node_color='lightblue')
        nx.draw_networkx_labels(G, pos, font_size=10, font_weight='bold')
        
        # Draw edges with weights
        edge_labels = {(u, v): f"{d['weight']:.1f}" for u, v, d in G.edges(data=True)}
        nx.draw_networkx_edges(G, pos, edge_color='gray')
        nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)
        
        # Highlight the path if provided
        if path and len(path) > 1:
            path_edges = list(zip(path[:-1], path[1:]))
            nx.draw_networkx_edges(G, pos, edgelist=path_edges, 
                                 edge_color='red', width=2)
            nx.draw_networkx_nodes(G, pos, nodelist=path, 
                                 node_color='red', node_size=500)
        
        plt.title(title)
        plt.axis('off')
        plt.tight_layout()
        plt.show()


def interactive_demo():
    
    print("=== Graph Pathfinding Demo ===\n")
    
    # Create a sample graph
    graph = Graph()
    
    # Add some nodes with positions for visualization
    cities = {
        'Tehran': (0, 0),
        'Shiraz': (2, 1),
        'Isfahan': (1, 1),
        'Mashhad': (3, 0.5),
        'Tabriz': (-1, 1),
        'Yazd': (1, -1),
        'Kerman': (2, -1)
    }
    
    for city, pos in cities.items():
        graph.add_node(city, pos=pos)
    
    # Add some edges with weights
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
    
    # Create pathfinder
    pathfinder = PathFinder(graph)
    
    # Interactive loop
    while True:
        print("\n=== Menu ===")
        print("1. Show graph")
        print("2. Find path (BFS)")
        print("3. Find path (Dijkstra)")
        print("4. Find path (A*)")
        print("5. Generate random graph")
        print("6. Exit")
        
        choice = input("\nEnter your choice (1-6): ").strip()
        
        if choice == '1':
            pathfinder.visualize(title="City Connections")
            
        elif choice in ['2', '3', '4']:
            print("\nAvailable cities:", ", ".join(sorted(cities.keys())))
            start = input("Enter start city: ").strip()
            goal = input("Enter destination city: ").strip()
            
            if start not in cities or goal not in cities:
                print("Invalid city name!")
                continue
                
            if choice == '2':
                path, cost = pathfinder.bfs(start, goal)
                algo_name = "BFS"
            elif choice == '3':
                path, cost = pathfinder.dijkstra(start, goal)
                algo_name = "Dijkstra's"
            else:  # choice == '4'
                path, cost = pathfinder.astar(start, goal)
                algo_name = "A*"
            
            if path:
                print(f"\n{algo_name} Path from {start} to {goal}:")
                print(" -> ".join(path))
                print(f"Total distance: {cost} km")
                pathfinder.visualize(path, f"{algo_name} Path: {' -> '.join(path)}")
            else:
                print(f"No path found from {start} to {goal}")
                
        elif choice == '5':
            num_nodes = int(input("Enter number of nodes (3-15): "))
            num_nodes = max(3, min(15, num_nodes))  # Clamp between 3 and 15
            
            graph = Graph()
            graph.generate_random(num_nodes, edge_prob=0.3, min_weight=1, max_weight=10)
            pathfinder = PathFinder(graph)
            
            print(f"Generated random graph with {num_nodes} nodes.")
            pathfinder.visualize(title=f"Random Graph ({num_nodes} nodes)")
            
        elif choice == '6':
            print("Goodbye!")
            break
            
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    interactive_demo()
