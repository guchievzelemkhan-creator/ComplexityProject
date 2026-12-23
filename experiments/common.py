"""Формат тестов и независимая проверка ответа программы."""
import json
from itertools import combinations
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOLVER = ROOT / "build" / ("steiner.exe" if sys.platform == "win32" else "steiner")


def connected_graph(rng, n, t, p, max_weight=100):
    # Случайное рекурсивное дерево и независимые дополнительные рёбра.
    pairs = {(rng.randrange(v), v) for v in range(1, n)}
    for pair in combinations(range(n), 2):
        if pair not in pairs and rng.random() < p:
            pairs.add(pair)
    return dict(n=n, terminals=sorted(rng.sample(range(n), t)),
                edges=[[u, v, rng.randint(1, max_weight)] for u, v in sorted(pairs)])


def star(t, direct, spoke=100):
    edges = [[u, t, spoke] for u in range(t)]
    edges += [[u, v, direct] for u, v in combinations(range(t), 2)]
    return dict(n=t + 1, terminals=list(range(t)), edges=edges)


def encode(g):
    r, edges = g["terminals"], g["edges"]
    lines = [f"{g['n']} {len(edges)} {len(r)}", " ".join(map(str, r))]
    return "\n".join(lines + [" ".join(map(str, e)) for e in edges]) + "\n"


def valid_tree(g, tree):
    vertices = set(tree["vertices"])
    edges = tree["edges"]
    if (len(vertices) != len(tree["vertices"]) or not set(g["terminals"]) <= vertices
            or len(edges) != len(vertices) - 1):
        return False
    weights = {(min(u, v), max(u, v)): w for u, v, w in g["edges"]}
    adj = {v: [] for v in vertices}
    total = 0
    for u, v, w in edges:
        if u not in adj or v not in adj or weights.get((min(u, v), max(u, v))) != w:
            return False
        adj[u].append(v)
        adj[v].append(u)
        total += w
    reached = {g["terminals"][0]}
    stack = list(reached)
    while stack:
        for v in adj[stack.pop()]:
            if v not in reached:
                reached.add(v)
                stack.append(v)
    # Связный граф на s вершинах с s-1 ребром — дерево.
    return reached == vertices and total == tree["weight"]


def solve(g, method="both", runs=1):
    raw = subprocess.run([str(SOLVER), method, str(runs)], input=encode(g),
                         text=True, capture_output=True, timeout=60)
    if raw.returncode:
        raise ValueError(raw.stderr.strip())
    result = json.loads(raw.stdout)
    expected = {"exact", "approx"} if method == "both" else {method}
    if set(result) != expected or not all(valid_tree(g, tree) for tree in result.values()):
        raise AssertionError(f"Недопустимый ответ: {g}, {result}")
    if method == "both":
        a, b = result["exact"]["weight"], result["approx"]["weight"]
        t = len(g["terminals"])
        if b < a or b*t > 2*(t-1)*a:
            raise AssertionError(f"Нарушена оценка веса: {g}, {result}")
    return result
