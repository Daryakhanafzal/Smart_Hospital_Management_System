"""Simple undirected department graph and BFS traversal."""
from collections import deque

def build_department_graph(departments):
    graph = {name: set() for name in departments}
    # Illustrative links: adjacent listed departments are connected.
    for a, b in zip(departments, departments[1:]):
        graph[a].add(b)
        graph[b].add(a)
    return graph

def bfs_order(graph, start):
    if start not in graph:
        return []
    visited = {start}
    queue = deque([start])
    order = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for neighbor in sorted(graph[node]):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return order
