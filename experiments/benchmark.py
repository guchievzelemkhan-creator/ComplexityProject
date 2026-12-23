"""Два воспроизводимых эксперимента. Запуск из корня: python3 run.py experiment."""
import csv
from itertools import product
import json
import random
from statistics import mean, median
from .common import ROOT, connected_graph, solve, star

OUT = ROOT / "build" / "results"
REF = ROOT / "results"
RUNS = 7


def generate():
    for group, (n, t, p) in enumerate(product((10, 15), (3, 6), (0.15, 0.65))):
        for j in range(25):
            seed = 2026000 + group * 25 + j
            yield dict(seed=seed, p=p, **connected_graph(random.Random(seed), n, t, p))


def write_csv(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(g):
    t = len(g["terminals"])
    answer = solve(g, runs=RUNS)
    a, b = answer["exact"], answer["approx"]
    return dict(n=g["n"], m=len(g["edges"]), t=t, opt=a["weight"], approx=b["weight"],
                ratio=round(b["weight"]/a["weight"], 8), bound=round(2*(t-1)/t, 8),
                exact_ns=a["median_ns"], approx_ns=b["median_ns"])


def check(name, rows):
    # Время зависит от оборудования, проверяем все остальные поля.
    def stable(row):
        return {k: str(v) for k, v in row.items() if not k.endswith("_ns")}
    with (REF / name).open(encoding="utf-8") as f:
        baseline = list(csv.DictReader(f))
    if len(baseline) != len(rows):
        raise AssertionError(f"{name}: неверное число строк")
    for number, (a, b) in enumerate(zip(baseline, rows), 2):
        if stable(a) != stable(b):
            raise AssertionError(f"{name}, строка {number}: {a} != {b}")


def reproduce():
    OUT.mkdir(parents=True, exist_ok=True)
    records, groups = [], {}
    cases = [json.loads(s) for s in (ROOT / "experiments/cases.jsonl").read_text().splitlines()]
    if len(cases) != 200:
        raise ValueError("Ожидалось 200 входных графов")
    if cases != list(generate()):
        print("Генератор отличается от эталона; используем сохранённые графы.")
    for g in cases:
        row = dict(seed=g["seed"], p=g["p"], **run(g))
        groups.setdefault((row["n"], row["t"], row["p"]), []).append(row)
        records.append(row)
    summary = []
    for (n, t, p), rows in groups.items():
        ratios = [r["approx"]/r["opt"] for r in rows]
        summary.append(dict(n=n, t=t, p=p, count=len(rows), hits=ratios.count(1),
                            mean_ratio=round(mean(ratios), 6), max_ratio=round(max(ratios), 6),
                            exact_ns=median(r["exact_ns"] for r in rows),
                            approx_ns=median(r["approx_ns"] for r in rows)))
    stars = []
    for t, direct in product((3, 4, 10, 20, 50), (199, 201)):
        row = dict(direct=direct, **run(star(t, direct)))
        if row["opt"] != 100*t or row["approx"] != (100*t if direct > 200 else direct*(t-1)):
            raise AssertionError(row)
        stars.append(row)
    for name, rows in (("random.csv", records), ("summary.csv", summary), ("stars.csv", stars)):
        write_csv(name, rows)
        check(name, rows)
    print(f"Оптимум достигнут на {sum(r['hits'] for r in summary)} из {len(records)} случайных графов.")
    print("Все веса и показатели качества совпали с эталоном. Новые измерения: build/results/")
