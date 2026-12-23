import itertools
import json
import random
import subprocess
import unittest

from experiments.common import ROOT, SOLVER, connected_graph, solve, star, valid_tree


def edge_oracle(g):
    """Перебор рёбер вместо перебора вершин и Краскала. Только для малых графов."""
    r = set(g["terminals"])
    best = float("inf")
    for size in range(len(r) - 1, g["n"]):
        for edges in itertools.combinations(g["edges"], size):
            reached = {min(r)}
            while True:
                old = len(reached)
                for u, v, _ in edges:
                    if u in reached or v in reached:
                        reached.update((u, v))
                if len(reached) == old:
                    break
            if r <= reached:
                best = min(best, sum(w for _, _, w in edges))
    return best


class Tests(unittest.TestCase):
    def test_examples(self):
        for name, a, b in [("sharing", 6, 6), ("gap", 40, 57)]:
            data = (ROOT / "examples" / (name + ".txt")).read_text()
            res = json.loads(subprocess.check_output([str(SOLVER)], text=True, input=data))
            self.assertEqual((res["exact"]["weight"], res["approx"]["weight"]), (a, b))

    def test_singleton(self):
        for n in (1, 5):
            result = solve(connected_graph(random.Random(2), n, 1, 0.5))
            for tree in result.values():
                self.assertEqual(tree["weight"], 0)

    def test_shared_path(self):
        g = dict(n=5, terminals=[0, 1, 2], edges=[
            [0, 3, 5], [3, 4, 1], [4, 1, 10], [4, 2, 10]])
        self.assertEqual(solve(g)["approx"]["weight"], 26)

    def test_two_terminals(self):
        g = dict(n=3, terminals=[0, 2], edges=[[0, 2, 12], [0, 1, 4], [1, 2, 3]])
        self.assertEqual(solve(g)["approx"]["weight"], 7)

    def test_all_terminals(self):
        g = dict(n=4, terminals=[0, 1, 2, 3],
                 edges=[[0, 1, 2], [1, 2, 3], [0, 2, 6], [2, 3, 1]])
        self.assertEqual(solve(g)["approx"]["weight"], 6)

    def test_zero_and_large_weights(self):
        for w in [0, 10**12]:
            g = dict(n=4, terminals=[1, 2, 3],
                     edges=[[0, 1, w], [0, 2, w], [0, 3, w]])
            self.assertEqual(solve(g)["approx"]["weight"], 3*w)

    def test_star_boundary(self):
        for t in (3, 4, 10, 20, 50):
            for direct in (199, 201):
                result = solve(star(t, direct))
                self.assertEqual(result["exact"]["weight"], 100*t)
                expected = 199*(t-1) if direct == 199 else 100*t
                self.assertEqual(result["approx"]["weight"], expected)

    def test_ties_and_permutations(self):
        g = star(5, 200)
        a = solve(g)
        g["edges"] = [[v, u, w] for u, v, w in reversed(g["edges"])]
        g["terminals"].reverse()
        b = solve(g)
        for key in a:
            self.assertEqual(a[key]["edges"], b[key]["edges"])

    def test_small_random_against_independent_oracle(self):
        rng = random.Random(90)
        for case in range(60):
            n = rng.randint(2, 6)
            g = connected_graph(rng, n, rng.randint(1, n), 0.4, 5)
            with self.subTest(case=case):
                self.assertEqual(solve(g)["exact"]["weight"], edge_oracle(g))

    def test_exact_limit_and_approx_only(self):
        g = connected_graph(random.Random(9), 25, 2, 0.1)
        with self.assertRaisesRegex(ValueError, "22 nonterminals"):
            solve(g, "exact")
        self.assertEqual(set(solve(g, "approx")), {"approx"})

    def test_resource_limit(self):
        n = 4500
        g = dict(n=n, terminals=list(range(n)), edges=[[i-1, i, 1] for i in range(1, n)])
        with self.assertRaisesRegex(ValueError, "20000000"):
            solve(g, "approx")

    def test_invalid_inputs(self):
        for data in ("0 0 0", "1 0 0", "2 1 2 0 0 0 1 1", "2 1 1 2 0 1 1",
                     "2 1 1 0 0 2 1", "2 1 1 0 1 1 2", "2 1 1 0 0 1 -3",
                     "2 1 1 0 0 1 1000000000001", "3 2 1 0 0 1 1 1 0 2",
                     "4 3 1 0 0 1 2 1 2 3 0 2 4", "1 0 1 0 extra", "2 1 1 0"):
            with self.subTest(data=data):
                p = subprocess.run([str(SOLVER)], input=data, text=True, capture_output=True)
                self.assertEqual(p.returncode, 1)
                self.assertIn("Error:", p.stderr)

    def test_validator(self):
        g = star(3, 199)
        for tree in (dict(vertices=[0, 1, 2], edges=[[0, 1, 199]]*2, weight=398),
                     dict(vertices=[0, 1], edges=[[0, 1, 199]], weight=199),
                     dict(vertices=[0, 1, 2], edges=[[0, 1, 199], [1, 2, 199]], weight=3)):
            self.assertFalse(valid_tree(g, tree))
