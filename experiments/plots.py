"""Два графика из локальных CSV. Требуется matplotlib."""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter
from .benchmark import OUT

NAVY, TEAL, ORANGE = "#182C48", "#00776E", "#C34F1A"


def read_rows(name):
    with (OUT / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def plot():
    plt.rcParams.update({"text.color": NAVY, "axes.labelcolor": NAVY,
                         "xtick.color": NAVY, "ytick.color": NAVY, "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.spines.bottom": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5))
    fig.subplots_adjust(left=.06, right=.985, bottom=.26, top=.78, wspace=.23)
    for ax in (a, b):
        ax.grid(axis="y", color="#DCE3EB", linewidth=.9)
        ax.tick_params(length=0, pad=7)
        ax.set_axisbelow(True)

    stars = read_rows("stars.csv")
    hard = [r for r in stars if r["direct"] == "199"]
    easy = [r for r in stars if r["direct"] == "201"]
    a.set_title("Вес дерева / оптимум", loc="left", size=16, weight="bold", pad=36)
    a.text(0, 1.07, "Звезда со спицами веса 100 и прямыми рёбрами", transform=a.transAxes)
    x = range(len(hard))
    a.plot(x, [float(r["bound"]) for r in hard], "--", color=NAVY, lw=2, label="Граница")
    a.plot(x, [float(r["ratio"]) for r in hard], "o-", color=ORANGE, lw=2, label="Вес 199")
    a.plot(x, [float(r["ratio"]) for r in easy], "o-", color=TEAL, lw=2, label="Вес 201")
    a.set_xticks(list(x), [r["t"] for r in hard])
    a.set_xlabel("Число терминалов", labelpad=8)
    a.set_ylim(.94, 2.04)
    a.legend(loc="upper left", bbox_to_anchor=(-.02, -.28), ncol=3, frameon=False)
    rows = read_rows("summary.csv")
    b.set_title("Время решения, мкс", loc="left", size=16, weight="bold", pad=36)
    b.text(0, 1.07, "Медианы по 25 графам, логарифмическая шкала", transform=b.transAxes)
    b.set_yscale("log")
    for key, color, label in [("exact_ns", ORANGE, "Точный"), ("approx_ns", TEAL, "Приближённый")]:
        for i, p in enumerate(("0.15", "0.65")):
            values = {int(r["n"])-int(r["t"]): float(r[key])/1000 for r in rows if r["p"] == p}
            x = sorted(values)
            b.plot(x, [values[j] for j in x], "o-" if not i else "s--",
                   lw=1.9, color=color, label=f"{label}, p = {p}")
    b.yaxis.set_major_locator(FixedLocator([1, 10, 100, 1000]))
    b.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}"))
    b.minorticks_off()
    b.set_xticks(x)
    b.set_xlabel("Число нетерминальных вершин", labelpad=8)
    b.legend(loc="upper left", bbox_to_anchor=(-.02, -.28), ncol=2, frameon=False, fontsize=10)
    fig.savefig(OUT / "comparison.png", dpi=170, bbox_inches="tight", pad_inches=.18)
    plt.close(fig)
