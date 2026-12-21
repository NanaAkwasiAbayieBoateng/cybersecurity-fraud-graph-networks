"""
Chapter 3 figures.

Figure 3.1 - the seven graph flavours of Section 3.1.1, one panel each:
undirected, directed, weighted, multigraph, bipartite, heterogeneous,
temporal. Drawn with matplotlib only, fixed coordinates, so the figure is
identical on every run.

Run:  python code/chapter3_figures.py
Writes: images/graph-types.png
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch

ACCOUNT = "#3b6ea5"   # steel blue
DEVICE = "#e08a2e"    # orange
PHONE = "#4c9a6c"     # green
MERCHANT = "#7d5ba6"  # purple
EDGE = "#555555"


def node(ax, xy, label, color=ACCOUNT, r=0.16, fs=10):
    ax.add_patch(Circle(xy, r, facecolor=color, edgecolor="white",
                        linewidth=1.5, zorder=3))
    ax.text(xy[0], xy[1], label, ha="center", va="center", fontsize=fs,
            color="white", weight="bold", zorder=4)


def edge(ax, p, q, label=None, directed=False, rad=0.0, width=1.6,
         color=EDGE, label_dy=0.13, fs=9):
    shrink = 14
    if directed:
        ax.add_patch(FancyArrowPatch(
            p, q, arrowstyle="-|>", mutation_scale=16, linewidth=width,
            color=color, shrinkA=shrink, shrinkB=shrink, zorder=2,
            connectionstyle=f"arc3,rad={rad}"))
    else:
        ax.add_patch(FancyArrowPatch(
            p, q, arrowstyle="-", linewidth=width, color=color,
            shrinkA=shrink, shrinkB=shrink, zorder=2,
            connectionstyle=f"arc3,rad={rad}"))
    if label:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        # offset perpendicular-ish for curved edges
        mx += rad * (q[1] - p[1]) * 0.9
        my += label_dy - rad * (q[0] - p[0]) * 0.9
        ax.text(mx, my, label, ha="center", va="center", fontsize=fs,
                style="italic", color="#222222",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none",
                          alpha=0.85), zorder=5)


def panel(ax, title):
    ax.set_xlim(-0.1, 2.1)
    ax.set_ylim(-0.55, 1.75)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=12, weight="bold", pad=8)


def fig_graph_types(path="images/graph-types.png"):
    fig, axes = plt.subplots(2, 4, figsize=(15, 7.2))
    axes = axes.ravel()

    # (a) Undirected: A shares a device with B - symmetric, no arrowheads
    ax = axes[0]; panel(ax, "(a) Undirected")
    node(ax, (0.35, 0.9), "A"); node(ax, (1.65, 0.9), "B")
    node(ax, (1.0, 0.15), "dev", DEVICE, r=0.19, fs=9)
    edge(ax, (0.35, 0.9), (1.65, 0.9), "shares device")
    edge(ax, (0.35, 0.9), (1.0, 0.15)); edge(ax, (1.65, 0.9), (1.0, 0.15))
    ax.text(1.0, -0.48, "no orientation: A–B is B–A", ha="center", fontsize=9)

    # (b) Directed: A paid B is not B paid A
    ax = axes[1]; panel(ax, "(b) Directed")
    node(ax, (0.35, 0.9), "A"); node(ax, (1.65, 0.9), "B")
    node(ax, (1.0, 0.15), "C")
    edge(ax, (0.35, 0.9), (1.65, 0.9), "paid", directed=True)
    edge(ax, (1.65, 0.9), (1.0, 0.15), "paid", directed=True)
    ax.text(1.0, -0.48, "source → target matters", ha="center", fontsize=9)

    # (c) Weighted: $5 test vs $50,000 wire (edge width ~ amount)
    ax = axes[2]; panel(ax, "(c) Weighted")
    node(ax, (0.35, 0.9), "A"); node(ax, (1.65, 1.25), "B")
    node(ax, (1.65, 0.45), "C")
    edge(ax, (0.35, 0.9), (1.65, 1.25), "$5 test", directed=True, width=1.0)
    edge(ax, (0.35, 0.9), (1.65, 0.45), "$50,000 wire", directed=True, width=5.0)
    ax.text(1.0, -0.48, "edge carries a number", ha="center", fontsize=9)

    # (d) Multigraph: parallel edges, each payment its own event
    ax = axes[3]; panel(ax, "(d) Multigraph")
    node(ax, (0.35, 0.9), "A"); node(ax, (1.65, 0.9), "B")
    for rad, lab in [(0.35, "$200"), (0.12, "$200"), (-0.12, "$200"),
                     (-0.35, "$200")]:
        edge(ax, (0.35, 0.9), (1.65, 0.9), lab, directed=True, rad=rad, fs=8)
    ax.text(1.0, -0.48, "40 payments = 40 edges", ha="center", fontsize=9)

    # (e) Bipartite: accounts | devices, edges only between types
    ax = axes[4]; panel(ax, "(e) Bipartite")
    for i, y in enumerate([1.35, 0.85, 0.35]):
        node(ax, (0.4, y), f"A{i+1}")
    for j, y in enumerate([1.1, 0.55]):
        node(ax, (1.6, y), f"dev{j+1}", DEVICE, r=0.2, fs=8)
    for p, q in [((0.4, 1.35), (1.6, 1.1)), ((0.4, 0.85), (1.6, 1.1)),
                 ((0.4, 0.85), (1.6, 0.55)), ((0.4, 0.35), (1.6, 0.55))]:
        edge(ax, p, q)
    ax.text(0.4, 1.68, "accounts", ha="center", fontsize=9, style="italic")
    ax.text(1.6, 1.68, "devices", ha="center", fontsize=9, style="italic")
    ax.text(1.0, -0.48, "edges only between types", ha="center", fontsize=9)

    # (f) Heterogeneous: several node types, several relation types
    ax = axes[5]; panel(ax, "(f) Heterogeneous")
    node(ax, (1.0, 0.85), "acct", ACCOUNT, r=0.21, fs=9)
    node(ax, (0.3, 1.45), "dev", DEVICE, r=0.18, fs=9)
    node(ax, (1.7, 1.45), "phone", PHONE, r=0.2, fs=8)
    node(ax, (1.7, 0.25), "shop", MERCHANT, r=0.2, fs=9)
    node(ax, (0.3, 0.25), "acct2", ACCOUNT, r=0.21, fs=8)
    edge(ax, (1.0, 0.85), (0.3, 1.45), "logged in from", fs=8)
    edge(ax, (1.0, 0.85), (1.7, 1.45), "owns", fs=8)
    edge(ax, (1.0, 0.85), (1.7, 0.25), "paid", directed=True, fs=8)
    edge(ax, (0.3, 0.25), (1.0, 0.85), "paid", directed=True, fs=8)
    ax.text(1.0, -0.48, "typed nodes + typed edges", ha="center", fontsize=9)

    # (g) Temporal: edges are timestamped events on a timeline
    ax = axes[6]; panel(ax, "(g) Temporal")
    node(ax, (0.35, 1.15), "A"); node(ax, (1.65, 1.15), "B")
    node(ax, (1.0, 0.55), "C")
    edge(ax, (0.35, 1.15), (1.65, 1.15), "Dec 1", directed=True)
    edge(ax, (1.65, 1.15), (1.0, 0.55), "Dec 5", directed=True)
    edge(ax, (1.0, 0.55), (0.35, 1.15), "Dec 20", directed=True)
    ax.annotate("", xy=(1.95, -0.15), xytext=(0.05, -0.15),
                arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=1.4))
    for x, lab in [(0.35, "Dec 1"), (1.0, "Dec 5"), (1.65, "Dec 20")]:
        ax.plot([x], [-0.15], marker="o", color=ACCOUNT, markersize=5)
        ax.text(x, -0.38, lab, ha="center", fontsize=8)
    ax.text(1.0, -0.55 + 0.02, "", ha="center", fontsize=9)

    # (h) Legend / reading guide
    ax = axes[7]; panel(ax, "Node types")
    items = [("account", ACCOUNT), ("device", DEVICE),
             ("phone", PHONE), ("merchant", MERCHANT)]
    for i, (lab, col) in enumerate(items):
        y = 1.35 - i * 0.42
        node(ax, (0.45, y), "", col, r=0.13)
        ax.text(0.75, y, lab, va="center", fontsize=11)
    ax.text(1.0, -0.48, "colours recur across panels", ha="center", fontsize=9)

    fig.suptitle("Figure 3.1 — The seven graph flavours of §3.1.1",
                 fontsize=15, weight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    print("wrote", path)


if __name__ == "__main__":
    fig_graph_types()
