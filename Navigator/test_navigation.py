import json
import unittest
from pathlib import Path
from navigation import NavigationGraph

BASE = Path(__file__).resolve().parent

class GraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = NavigationGraph(BASE / 'routes.json', 0.05485)
        cls.points = json.loads((BASE / 'points.json').read_text(encoding='utf-8'))['points']

    def test_all_point_nodes_exist(self):
        for point in self.points:
            self.assertIn(point['node'], self.graph.nodes, point['label'])

    def test_all_points_reachable_from_each_other(self):
        for a in self.points:
            for b in self.points:
                self.assertIsNotNone(self.graph.shortest_path(a['node'], b['node']),
                                     f"{a['label']} -> {b['label']}")

    def test_same_point(self):
        path, distance = self.graph.shortest_path('D617', 'D617')
        self.assertEqual(path, ['D617'])
        self.assertEqual(distance, 0)

    def test_disabled_edge(self):
        self.graph.set_edge_enabled('C01', 'L01', False)
        self.assertIsNone(self.graph.shortest_path('D601', 'D501'))
        self.graph.set_edge_enabled('C01', 'L01', True)
        self.assertIsNotNone(self.graph.shortest_path('D601', 'D501'))

if __name__ == '__main__':
    unittest.main()
