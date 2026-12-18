"""Shortest-path routing for the sixth-floor indoor map."""
from __future__ import annotations

import heapq
import json
import math
from pathlib import Path


class NavigationGraph:
    def __init__(self, graph_path: str | Path, meters_per_pixel: float):
        self.path = Path(graph_path)
        self.meters_per_pixel = float(meters_per_pixel)
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.nodes = data["nodes"]
        self.edges = data["edges"]
        self.adjacency: dict[str, list[tuple[str, float]]] = {n: [] for n in self.nodes}
        self.disabled_edges: set[frozenset[str]] = set()
        for edge in self.edges:
            a, b = edge["from"], edge["to"]
            if a not in self.nodes or b not in self.nodes:
                raise ValueError(f"Ребро ссылается на неизвестный узел: {a} -> {b}")
            self._add_edge(a, b)
            if edge.get("bidirectional", True):
                self._add_edge(b, a)

    def _add_edge(self, a: str, b: str) -> None:
        p, q = self.nodes[a], self.nodes[b]
        px = math.hypot(float(p["x"]) - float(q["x"]), float(p["y"]) - float(q["y"]))
        self.adjacency[a].append((b, px * self.meters_per_pixel))

    def set_edge_enabled(self, a: str, b: str, enabled: bool) -> None:
        """Temporarily enable/disable a connection in both directions."""
        key = frozenset((a, b))
        if enabled:
            self.disabled_edges.discard(key)
        else:
            self.disabled_edges.add(key)

    def shortest_path(self, start: str, finish: str):
        if start not in self.nodes or finish not in self.nodes:
            return None
        if start == finish:
            return [start], 0.0
        dist = {start: 0.0}
        prev: dict[str, str] = {}
        queue = [(0.0, start)]
        while queue:
            cost, node = heapq.heappop(queue)
            if cost != dist.get(node):
                continue
            if node == finish:
                break
            for nxt, weight in self.adjacency[node]:
                if frozenset((node, nxt)) in self.disabled_edges:
                    continue
                new_cost = cost + weight
                if new_cost < dist.get(nxt, float("inf")):
                    dist[nxt] = new_cost
                    prev[nxt] = node
                    heapq.heappush(queue, (new_cost, nxt))
        if finish not in dist:
            return None
        path = [finish]
        while path[-1] != start:
            path.append(prev[path[-1]])
        path.reverse()
        return path, dist[finish]

    def path_coordinates(self, path: list[str]):
        return [(float(self.nodes[n]["x"]), float(self.nodes[n]["y"])) for n in path]
