"""
Chapter 3 figures.

One figure per concept in the chapter: 3.1 graph flavours (3.1.1),
3.2 representations (3.1.2), 3.3 paths/walks/cycles (3.1.3),
3.4 degree distributions (3.1.4), 3.5 graph design (3.2),
3.6 centrality (3.3), 3.7 communities (3.4), 3.8 link prediction (3.5),
3.9 graph features and leakage (3.6), 3.10 embeddings (3.7),
3.11 GNN message passing (3.8), 3.12 anomaly patterns (3.9),
3.13 scale (3.10), 3.14 ethics audit (3.11).

Drawn with matplotlib (and numpy) only, fixed coordinates and fixed
seeds, so every figure is identical on every run.

Run:  python code/chapter3_figures.py
Writes: images/*.png (one PNG per figure)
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


# ---------------------------------------------------------------------------
# Figures 3.2-3.14. Same palette and conventions as Figure 3.1; matplotlib
# and numpy only, fixed coordinates / fixed seeds, deterministic output.
# ---------------------------------------------------------------------------

import numpy as np
from matplotlib.patches import Ellipse, FancyBboxPatch, Rectangle

HIGHLIGHT = "#c0392b"  # traced routes / the node under discussion
FAINT = "#b9c4ce"      # background nodes and edges


def save(fig, path, title):
    fig.suptitle(title, fontsize=15, weight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path)


def caption(ax, text, y=-0.48, x=1.0, fs=9):
    ax.text(x, y, text, ha="center", va="center", fontsize=fs)


def badge(ax, xy, text, color=HIGHLIGHT):
    """Small numbered step marker offset from a node."""
    ax.add_patch(Circle(xy, 0.085, facecolor=color, edgecolor="white",
                        linewidth=1.2, zorder=6))
    ax.text(xy[0], xy[1], text, ha="center", va="center", fontsize=8,
            color="white", weight="bold", zorder=7)


def fig_representations(path="images/adjacency-matrix-vs-list.png"):
    """Figure 3.2 (3.1.2): worked example A->B->C->A, D->E, three ways."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))

    ax = axes[0]; panel(ax, "(a) The graph")
    pos = {"A": (0.45, 1.35), "B": (1.55, 1.35), "C": (1.0, 0.55),
           "D": (0.35, 0.1), "E": (1.65, 0.1)}
    for u, v in [("A", "B"), ("B", "C"), ("C", "A"), ("D", "E")]:
        edge(ax, pos[u], pos[v], directed=True)
    for lab, xy in pos.items():
        node(ax, xy, lab)
    caption(ax, "payments A→B→C→A and D→E")

    ax = axes[1]
    ax.set_title("(b) Adjacency matrix  $A_{ij}$", fontsize=12,
                 weight="bold", pad=8)
    labels = ["A", "B", "C", "D", "E"]
    mat = np.zeros((5, 5), dtype=int)
    for u, v in [(0, 1), (1, 2), (2, 0), (3, 4)]:
        mat[u, v] = 1
    for i in range(5):
        for j in range(5):
            fc = ACCOUNT if mat[i, j] else "#eef2f5"
            ax.add_patch(Rectangle((j, 4 - i), 1, 1, facecolor=fc,
                                   edgecolor="white", linewidth=2))
            ax.text(j + 0.5, 4 - i + 0.5, str(mat[i, j]), ha="center",
                    va="center", fontsize=13, weight="bold",
                    color="white" if mat[i, j] else "#8a97a3")
    ax.set_xticks(np.arange(5) + 0.5, labels)
    ax.set_yticks(np.arange(5) + 0.5, labels[::-1])
    ax.set_xlabel("to →", fontsize=10)
    ax.set_ylabel("from →", fontsize=10)
    ax.tick_params(length=0, labelsize=11)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlim(0, 5); ax.set_ylim(-0.75, 5)
    ax.set_aspect("equal")
    ax.text(2.5, -0.62, "25 cells for 4 edges — mostly zeros: $O(n^2)$ memory",
            ha="center", fontsize=9)

    ax = axes[2]; panel(ax, "(c) Adjacency list")
    lines = ["A: [B]", "B: [C]", "C: [A]", "D: [E]", "E: [ ]"]
    for i, line in enumerate(lines):
        ax.text(0.45, 1.45 - i * 0.32, line, fontsize=14,
                family="monospace", va="center",
                bbox=dict(boxstyle="round,pad=0.32", fc="#eef2f5",
                          ec=FAINT))
    caption(ax, "stores only what exists: $O(n+m)$ memory")

    save(fig, path, "Figure 3.2 — Representing a graph (§3.1.2)")


def fig_paths_walks_cycles(path="images/paths-walks-cycles.png"):
    """Figure 3.3 (3.1.3): walk vs path vs cycle, components, tree, DAG."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 8.4))
    axes = axes.ravel()

    # (a) Walk: A-B-C-B-D revisits B
    ax = axes[0]; panel(ax, "(a) Walk — revisits allowed")
    pos = {"A": (0.25, 0.55), "B": (0.85, 1.25), "C": (1.55, 0.55),
           "D": (1.8, 1.35)}
    for u, v in [("A", "B"), ("B", "C"), ("B", "D")]:
        edge(ax, pos[u], pos[v], color=FAINT, width=2.2)
    route = ["A", "B", "C", "B", "D"]
    for i, (u, v) in enumerate(zip(route, route[1:])):
        edge(ax, pos[u], pos[v], directed=True, color=HIGHLIGHT, width=2.6,
             rad=0.18 if (u, v) == ("C", "B") else 0.0)
    for lab, xy in pos.items():
        node(ax, xy, lab)
    offsets = [(0.17, 0.17), (0.02, 0.26), (0.17, 0.17), (-0.22, 0.1),
               (0.17, 0.17)]
    for i, (lab, (dx, dy)) in enumerate(zip(route, offsets)):
        x, y = pos[lab]
        badge(ax, (x + dx, y + dy), str(i + 1))
    caption(ax, "A→B→C→B→D: B appears twice (steps 2 and 4)")

    # (b) Path: A-B-C-D, no repeats (layering)
    ax = axes[1]; panel(ax, "(b) Path — no repeated nodes")
    pos = {"A": (0.2, 1.3), "B": (0.75, 0.55), "C": (1.3, 1.3),
           "D": (1.85, 0.55)}
    route = ["A", "B", "C", "D"]
    for u, v in zip(route, route[1:]):
        edge(ax, pos[u], pos[v], directed=True, color=HIGHLIGHT, width=2.6)
    for lab, xy in pos.items():
        node(ax, xy, lab)
    for i, lab in enumerate(route):
        x, y = pos[lab]
        badge(ax, (x + 0.16, y + 0.16), str(i + 1))
    caption(ax, "long paths = laundering layering")

    # (c) Cycle: round-tripping A-B-C-A
    ax = axes[2]; panel(ax, "(c) Cycle — returns to start")
    pos = {"A": (1.0, 1.4), "B": (1.7, 0.4), "C": (0.3, 0.4)}
    for u, v in [("A", "B"), ("B", "C"), ("C", "A")]:
        edge(ax, pos[u], pos[v], directed=True, color=HIGHLIGHT, width=2.6)
    for lab, xy in pos.items():
        node(ax, xy, lab)
    badge(ax, (1.18, 1.56), "1"); badge(ax, (1.88, 0.56), "2")
    badge(ax, (0.12, 0.56), "3")
    caption(ax, "A→B→C→A: round-tripping")

    # (d) Connected components {A,B,C} vs {D,E}
    ax = axes[3]; panel(ax, "(d) Connected components")
    ax.add_patch(Ellipse((0.62, 0.85), 1.25, 1.55, facecolor="#eef2f5",
                         edgecolor=ACCOUNT, linestyle="--", linewidth=1.4,
                         zorder=1))
    ax.add_patch(Ellipse((1.68, 0.85), 0.72, 1.15, facecolor="#fdf3e7",
                         edgecolor=DEVICE, linestyle="--", linewidth=1.4,
                         zorder=1))
    pos = {"A": (0.35, 1.3), "B": (0.92, 1.3), "C": (0.62, 0.45),
           "D": (1.68, 1.2), "E": (1.68, 0.5)}
    for u, v in [("A", "B"), ("B", "C"), ("C", "A"), ("D", "E")]:
        edge(ax, pos[u], pos[v], directed=True)
    for lab, xy in pos.items():
        node(ax, xy, lab)
    ax.text(0.62, 1.72, "{A, B, C}", ha="center", fontsize=10,
            weight="bold", color=ACCOUNT)
    ax.text(1.68, 1.56, "{D, E}", ha="center", fontsize=10,
            weight="bold", color=DEVICE)
    caption(ax, "no path joins the two sets")

    # (e) Tree: connected, no cycles
    ax = axes[4]; panel(ax, "(e) Tree — connected, acyclic")
    pos = {"R": (1.0, 1.45), "A": (0.45, 0.85), "B": (1.55, 0.85),
           "C": (0.2, 0.2), "D": (0.72, 0.2), "E": (1.55, 0.2)}
    for u, v in [("R", "A"), ("R", "B"), ("A", "C"), ("A", "D"),
                 ("B", "E")]:
        edge(ax, pos[u], pos[v])
    for lab, xy in pos.items():
        node(ax, xy, lab, r=0.14, fs=9)
    caption(ax, "exactly one path between any two nodes")

    # (f) DAG: directed, no directed cycles (provenance / attack tree)
    ax = axes[5]; panel(ax, "(f) DAG — directed, no cycles")
    pos = {"S": (1.0, 1.45), "A": (0.4, 0.85), "B": (1.6, 0.85),
           "T": (1.0, 0.2)}
    for u, v in [("S", "A"), ("S", "B"), ("A", "T"), ("B", "T")]:
        edge(ax, pos[u], pos[v], directed=True)
    for lab, xy in pos.items():
        node(ax, xy, lab, r=0.14, fs=9)
    ax.annotate("", xy=(1.98, 0.15), xytext=(1.98, 1.5),
                arrowprops=dict(arrowstyle="-|>", color=FAINT, lw=1.6))
    ax.text(1.9, 0.82, "time", rotation=90, va="center", fontsize=9,
            style="italic", color="#666666")
    caption(ax, "attack trees, provenance chains")

    save(fig, path, "Figure 3.3 — Paths, walks, cycles, connectivity (§3.1.3)")


def _ba_degrees(n=2000, m=2, seed=7):
    """Barabasi-Albert degrees via preferential attachment (numpy only)."""
    rng = np.random.default_rng(seed)
    deg = np.zeros(n, dtype=int)
    targets = list(range(m))
    deg[:m] = m
    repeated = list(range(m)) * m
    for new in range(m, n):
        chosen = set()
        while len(chosen) < m:
            chosen.add(repeated[rng.integers(len(repeated))])
        for t in chosen:
            deg[t] += 1
            repeated.append(t)
        deg[new] = m
        repeated.extend([new] * m)
    return deg


def fig_degree_distributions(path="images/degree-distributions.png"):
    """Figure 3.4 (3.1.4): in/out-degree of a mule; Poisson vs heavy tail."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9))

    ax = axes[0]; panel(ax, "(a) In-degree vs out-degree")
    mule = (1.0, 0.85)
    for i, y in enumerate([1.45, 1.1, 0.75, 0.4, 0.08]):
        p = (0.22, y)
        node(ax, p, f"V{i+1}", r=0.12, fs=8)
        edge(ax, p, mule, directed=True, width=1.3)
    for i, y in enumerate([1.25, 0.5]):
        p = (1.8, y)
        node(ax, p, f"C{i+1}", MERCHANT, r=0.12, fs=8)
        edge(ax, mule, p, directed=True, width=3.2)
    node(ax, mule, "M", HIGHLIGHT, r=0.19)
    ax.text(0.38, 1.7, "5 victims pay in", ha="center", fontsize=9,
            style="italic")
    ax.text(1.8, 1.52, "2 collectors", ha="center", fontsize=9,
            style="italic")
    caption(ax, "mule M: in-degree 5, out-degree 2")

    rng = np.random.default_rng(7)
    pois = rng.poisson(4.0, 2000)
    ba = _ba_degrees()
    ks = np.arange(1, 101)

    def pk(degs):
        counts = np.bincount(degs, minlength=101)[:101]
        return counts / counts.sum()

    ax = axes[1]
    ax.set_title("(b) Degree distribution $P(k)$", fontsize=12,
                 weight="bold", pad=8)
    ax.plot(ks, pk(pois)[1:], "o-", color=PHONE, ms=4, lw=1.6,
            label="classical random (Poisson)")
    ax.plot(ks, pk(ba)[1:], "o-", color=HIGHLIGHT, ms=4, lw=1.6,
            label="preferential attachment")
    ax.set_xlim(0, 30); ax.set_ylim(0, 0.52)
    ax.set_xlabel("degree $k$"); ax.set_ylabel("$P(k)$")
    ax.legend(fontsize=9, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(15.5, 0.30, "Poisson: concentrated\nnear the mean (4)",
            fontsize=9, color=PHONE)
    ax.text(15.5, 0.16, "heavy tail: most nodes\nsmall, a few hubs",
            fontsize=9, color=HIGHLIGHT)

    ax = axes[2]
    ax.set_title("(c) Same data, log–log", fontsize=12, weight="bold", pad=8)
    for degs, col, lab in [(pois, PHONE, "Poisson — tail dies fast"),
                           (ba, HIGHLIGHT, "power law $P(k)\\propto k^{-\\gamma}$")]:
        p = pk(degs)
        ok = p[1:] > 0
        ax.plot(ks[ok], p[1:][ok], "o", color=col, ms=5, label=lab)
    kk = np.array([3, 90.0])
    ax.plot(kk, 2.2 * kk ** -2.4, "--", color=HIGHLIGHT, lw=1.2)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("degree $k$ (log)"); ax.set_ylabel("$P(k)$ (log)")
    ax.legend(fontsize=9, frameon=False, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.annotate(f"hub: degree {ba.max()}", xy=(ba.max(), 1 / 2000),
                xytext=(14, 0.004), fontsize=9, color=HIGHLIGHT,
                arrowprops=dict(arrowstyle="->", color=HIGHLIGHT))
    ax.text(1.15, 2.2e-4,
            f"BA graph: mean {ba.mean():.1f}, median {np.median(ba):.0f}\n"
            "— the mean describes almost no node", fontsize=9)

    save(fig, path, "Figure 3.4 — Degree and degree distributions (§3.1.4)")


def fig_graph_design(path="images/graph-design-projection-trap.png"):
    """Figure 3.5 (3.2): schema, projection trap, entity resolution."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0))

    ax = axes[0]; panel(ax, "(a) Heterogeneous schema")
    acct = (0.95, 0.8)
    node(ax, acct, "acct", ACCOUNT, r=0.2, fs=9)
    others = [((0.25, 1.45), "dev", DEVICE, "logged in from"),
              ((1.7, 1.45), "phone", PHONE, "owns"),
              ((1.7, 0.2), "shop", MERCHANT, "paid"),
              ((0.25, 0.2), "acct2", ACCOUNT, "paid")]
    for xy, lab, col, rel in others:
        node(ax, xy, lab, col, r=0.19, fs=8)
        if rel == "paid" and lab == "shop":
            edge(ax, acct, xy, rel, directed=True, fs=8)
        elif rel == "paid":
            edge(ax, xy, acct, rel, directed=True, fs=8)
        else:
            edge(ax, acct, xy, rel, fs=8)
    caption(ax, "keep the device as a node")

    ax = axes[1]; panel(ax, "(b) The projection trap")
    n = 8
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / 2
    ring = [(0.55 + 0.42 * np.cos(a), 0.85 + 0.62 * np.sin(a)) for a in ang]
    dev = (0.55, 0.85)
    for p in ring:
        edge(ax, p, dev, color=FAINT, width=1.1)
    node(ax, dev, "dev", DEVICE, r=0.15, fs=8)
    for p in ring:
        node(ax, p, "", ACCOUNT, r=0.07)
    ax.text(0.55, 1.68, "bipartite: 8 edges", ha="center", fontsize=9,
            weight="bold")
    clique = [(1.62 + 0.34 * np.cos(a), 0.85 + 0.62 * np.sin(a))
              for a in ang]
    for i in range(n):
        for j in range(i + 1, n):
            ax.plot([clique[i][0], clique[j][0]],
                    [clique[i][1], clique[j][1]], color=HIGHLIGHT,
                    lw=0.7, alpha=0.55, zorder=1)
    for p in clique:
        node(ax, p, "", ACCOUNT, r=0.07)
    ax.text(1.62, 1.68, "projected: 28 edges", ha="center", fontsize=9,
            weight="bold", color=HIGHLIGHT)
    ax.annotate("", xy=(1.18, 0.85), xytext=(1.02, 0.85),
                arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=2))
    caption(ax, "50 accounts on one device: 50 edges → 1,225 clique edges",
            fs=8.5)

    ax = axes[2]; panel(ax, "(c) Entity resolution")
    recs = [(1.5, '"J. Smith"\n555-0101'), (1.02, '"John Smith"\n555-0101'),
            (0.54, '"Jane Smith"\n555-0199')]
    for y, txt in recs:
        ax.add_patch(FancyBboxPatch((0.02, y - 0.17), 0.78, 0.34,
                                    boxstyle="round,pad=0.02",
                                    facecolor="#eef2f5", edgecolor=FAINT))
        ax.text(0.41, y, txt, ha="center", va="center", fontsize=8)
    edge(ax, (0.82, 1.5), (1.45, 1.26), color=PHONE, width=2)
    edge(ax, (0.82, 1.02), (1.45, 1.26), color=PHONE, width=2)
    ax.text(1.12, 1.47, "score 0.70\nmerge", ha="center", fontsize=8,
            color=PHONE, weight="bold")
    node(ax, (1.68, 1.26), "person", ACCOUNT, r=0.21, fs=8)
    edge(ax, (0.82, 0.54), (1.45, 0.54), color=HIGHLIGHT, width=1.6)
    ax.plot([1.13], [0.54], marker="x", color=HIGHLIGHT, ms=11, mew=2.4)
    ax.text(1.13, 0.72, "0.20 — no merge", ha="center", fontsize=8,
            color=HIGHLIGHT)
    node(ax, (1.68, 0.54), "Jane", ACCOUNT, r=0.17, fs=8)
    caption(ax, "missed merge splits; false merge fuses a fake hub", fs=8.5)

    save(fig, path, "Figure 3.5 — Designing the graph (§3.2)")


def _centralities(names, directed_edges):
    """Degree, closeness, betweenness (undirected), PageRank — numpy only."""
    n = len(names)
    idx = {s: i for i, s in enumerate(names)}
    A = np.zeros((n, n))
    for u, v in directed_edges:
        A[idx[u], idx[v]] = 1
    U = ((A + A.T) > 0).astype(float)
    degree = U.sum(axis=1)
    # all-pairs shortest paths (BFS by repeated relaxation, n is tiny)
    D = np.where(U > 0, 1.0, np.inf)
    np.fill_diagonal(D, 0)
    for k in range(n):
        D = np.minimum(D, D[:, [k]] + D[[k], :])
    closeness = (n - 1) / D.sum(axis=1)
    # betweenness: fraction of shortest s-t paths through each node
    betw = np.zeros(n)
    for s in range(n):
        for t in range(n):
            if s == t:
                continue
            for v in range(n):
                if v in (s, t):
                    continue
                if D[s, v] + D[v, t] == D[s, t]:
                    # count shortest paths s->t and those via v
                    def npaths(a, b):
                        cnt = np.zeros(n); cnt[a] = 1
                        for d in range(1, int(D[a, b]) + 1):
                            for x in range(n):
                                if D[a, x] == d:
                                    cnt[x] = sum(cnt[y] for y in range(n)
                                                 if U[y, x] and D[a, y] == d - 1)
                        return cnt[b]
                    betw[v] += npaths(s, v) * npaths(v, t) / npaths(s, t)
    betw /= (n - 1) * (n - 2)
    # PageRank on the directed graph, d = 0.85
    out = A.sum(axis=1)
    M = np.where(out[:, None] > 0, A / np.maximum(out, 1)[:, None], 1.0 / n)
    pr = np.ones(n) / n
    for _ in range(200):
        pr = 0.15 / n + 0.85 * (M.T @ pr)
    return degree, closeness, betw, pr


def fig_centrality(path="images/centrality.png"):
    """Figure 3.6 (3.3): one laundering network, four notions of importance."""
    names = ["V1", "V2", "V3", "V4", "M1", "V5", "M2", "BROKER",
             "COLLECTOR", "S1", "S2", "S3"]
    pos = {"V1": (0.12, 1.5), "V2": (0.12, 1.12), "V3": (0.12, 0.74),
           "V4": (0.12, 0.36), "M1": (0.62, 0.93), "V5": (0.62, 0.18),
           "M2": (1.02, 0.18), "BROKER": (1.12, 0.93),
           "COLLECTOR": (1.72, 1.35), "S1": (1.62, 0.78),
           "S2": (1.78, 0.45), "S3": (1.9, 0.14)}
    edges = [("V1", "M1"), ("V2", "M1"), ("V3", "M1"), ("V4", "M1"),
             ("M1", "BROKER"), ("V5", "M2"), ("M2", "BROKER"),
             ("BROKER", "COLLECTOR"), ("BROKER", "S1"), ("S1", "S2"),
             ("S2", "S3")]
    degree, closeness, betw, pr = _centralities(names, edges)
    panels = [("(a) Degree — most connections", degree, "M1 collects"),
              ("(b) Closeness — reaches everyone fast", closeness,
               "BROKER is central"),
              ("(c) Betweenness — the broker/bridge", betw,
               "remove BROKER, graph fragments"),
              ("(d) PageRank — important neighbours", pr,
               "score pools downstream")]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.6))
    for ax, (title, scores, note) in zip(axes.ravel(), panels):
        panel(ax, title)
        for u, v in edges:
            edge(ax, pos[u], pos[v], directed=True, color=FAINT, width=1.2)
        smax = scores.max()
        for name, s in zip(names, scores):
            r = 0.04 + 0.175 * (s / smax) ** 2
            col = HIGHLIGHT if s == smax else ACCOUNT
            label = "COLL." if name == "COLLECTOR" else name
            node(ax, pos[name], label if r > 0.1 else "", col, r=r,
                 fs=6.2 if len(label) > 4 else 7.5)
        caption(ax, note + "  (node size ∝ score)")
    save(fig, path, "Figure 3.6 — Centrality: who matters (§3.3)")


def fig_communities(path="images/communities-modularity.png"):
    """Figure 3.7 (3.4): dense inside, sparse between; modularity intuition."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2),
                             gridspec_kw={"width_ratios": [1.9, 1]})
    rng = np.random.default_rng(7)
    centres = [(0.42, 1.02), (1.62, 1.1), (1.02, 0.3)]
    cols = [ACCOUNT, DEVICE, PHONE]
    groups = []
    for c in centres:
        pts = [(c[0] + rng.normal(0, 0.2), c[1] + rng.normal(0, 0.19))
               for _ in range(9)]
        groups.append(pts)
    ax = axes[0]; panel(ax, "(a) Communities in a shared-device graph")
    ax.set_xlim(-0.15, 2.2)
    ax.set_ylim(-0.55, 1.95)
    for pts, col in zip(groups, cols):
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                if rng.random() < 0.42:
                    ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]],
                            color=col, lw=0.9, alpha=0.5, zorder=1)
    bridges = [(groups[0][2], groups[1][5]), (groups[0][7], groups[2][3]),
               (groups[1][1], groups[2][6])]
    for p, q in bridges:
        ax.plot([p[0], q[0]], [p[1], q[1]], color=HIGHLIGHT, lw=1.8,
                linestyle="--", zorder=2)
    for pts, col in zip(groups, cols):
        for p in pts:
            node(ax, p, "", col, r=0.055)
    ax.text(0.42, 1.58, "ring A", ha="center", fontsize=10, weight="bold",
            color=ACCOUNT)
    ax.text(1.62, 1.64, "ring B", ha="center", fontsize=10, weight="bold",
            color=DEVICE)
    ax.text(1.05, -0.08, "households", ha="center", fontsize=10,
            weight="bold", color=PHONE)
    ax.annotate("few edges between", xy=(1.02, 1.08), xytext=(1.02, 1.72),
                fontsize=9, color=HIGHLIGHT, ha="center",
                arrowprops=dict(arrowstyle="->", color=HIGHLIGHT))
    caption(ax, "dense inside, sparse between", y=-0.42)

    ax = axes[1]
    ax.set_title("(b) Modularity $Q$: actual vs chance", fontsize=12,
                 weight="bold", pad=8)
    cats = ["edges inside\ncommunities", "expected if rewired\nat random"]
    vals = [0.82, 0.37]
    bars = ax.bar(cats, vals, color=[ACCOUNT, FAINT], width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.0%}",
                ha="center", fontsize=12, weight="bold")
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("fraction of edges")
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(0.5, 0.93, "$Q$ = excess over chance ≈ 0.45\n"
            "(0.3–0.7 = substantial structure)",
            ha="center", fontsize=10,
            bbox=dict(boxstyle="round,pad=0.4", fc="#eef2f5", ec=FAINT))
    save(fig, path, "Figure 3.7 — Community structure (§3.4)")


def fig_link_prediction(path="images/link-prediction-adamic-adar.png"):
    """Figure 3.8 (3.5): rare shared device vs giant merchant (Adamic-Adar)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    ax = axes[0]; panel(ax, "(a) Share a rare device (degree 3)")
    dev = (1.0, 0.95)
    accts = {"A": (0.3, 0.35), "B": (1.7, 0.35), "C": (1.0, 1.55)}
    for xy in accts.values():
        edge(ax, xy, dev)
    node(ax, dev, "dev", DEVICE, r=0.18, fs=9)
    for lab, xy in accts.items():
        node(ax, xy, lab)
    ax.add_patch(FancyArrowPatch(accts["A"], accts["B"], arrowstyle="-",
                                 linestyle=(0, (4, 3)), linewidth=2.2,
                                 color=HIGHLIGHT, shrinkA=16, shrinkB=16,
                                 connectionstyle="arc3,rad=-0.25", zorder=2))
    ax.text(1.0, 0.02, "predicted link A–B ?", ha="center", fontsize=10,
            color=HIGHLIGHT, weight="bold")
    caption(ax, "Adamic–Adar $1/\\log 3 \\approx 0.91$ — strong evidence",
            y=-0.42)

    ax = axes[1]; panel(ax, "(b) Share a giant merchant (degree 10,000)")
    shop = (1.0, 0.95)
    rng = np.random.default_rng(3)
    for _ in range(46):
        a = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.45, 0.85)
        p = (1.0 + r * np.cos(a) * 1.05, 0.95 + r * np.sin(a) * 0.78)
        if 0.02 < p[0] < 1.98 and 0.02 < p[1] < 1.68:
            ax.plot([p[0], shop[0]], [p[1], shop[1]], color=FAINT, lw=0.7,
                    zorder=1)
            node(ax, p, "", FAINT, r=0.035)
    X, Y = (0.3, 0.3), (1.7, 0.3)
    edge(ax, X, shop); edge(ax, Y, shop)
    node(ax, shop, "shop", MERCHANT, r=0.2, fs=9)
    node(ax, X, "X"); node(ax, Y, "Y")
    ax.add_patch(FancyArrowPatch(X, Y, arrowstyle="-",
                                 linestyle=(0, (4, 3)), linewidth=2.2,
                                 color=HIGHLIGHT, shrinkA=16, shrinkB=16,
                                 connectionstyle="arc3,rad=-0.25", zorder=2))
    ax.text(1.0, 0.02, "predicted link X–Y ?", ha="center", fontsize=10,
            color=HIGHLIGHT, weight="bold")
    caption(ax, "Adamic–Adar $1/\\log 10000 \\approx 0.11$ — weak evidence",
            y=-0.42)

    save(fig, path, "Figure 3.8 — Link prediction (§3.5)")


def fig_graph_features(path="images/graph-features-leakage.png"):
    """Figure 3.9 (3.6): ego features, label propagation, leakage timeline."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0))

    ax = axes[0]; panel(ax, "(a) Ego-network features")
    ego = (1.0, 0.85)
    nbrs = [(0.35, 1.4), (1.0, 1.5), (1.65, 1.4), (0.35, 0.3),
            (1.65, 0.3)]
    for p in nbrs:
        edge(ax, ego, p, directed=True, color=FAINT, width=1.4)
    edge(ax, nbrs[0], nbrs[1]); edge(ax, nbrs[1], nbrs[2])
    edge(ax, nbrs[3], nbrs[4], color=HIGHLIGHT, width=2)
    for p in nbrs:
        node(ax, p, "", ACCOUNT, r=0.12)
    node(ax, ego, "ego", HIGHLIGHT, r=0.19, fs=9)
    ax.text(1.0, 1.72, "triangles through ego", ha="center", fontsize=9,
            style="italic")
    caption(ax, "degree, clustering, motifs, neighbour labels", fs=8.5)

    ax = axes[1]; panel(ax, "(b) Label propagation")
    ax.set_ylim(-0.55, 2.05)
    layers = [[(0.25, 0.85)], [(0.8, 1.35), (0.8, 0.85), (0.8, 0.35)],
              [(1.4, 1.5), (1.4, 1.05), (1.4, 0.6), (1.4, 0.18)],
              [(1.9, 1.3), (1.9, 0.85), (1.9, 0.4)]]
    shades = ["#c0392b", "#e07a5f", "#f2b8a0", "#fbe3d9"]
    scores = ["1.0", "0.6", "0.35", "0.2"]
    for li in range(3):
        for p in layers[li]:
            for q in layers[li + 1]:
                if abs(p[1] - q[1]) < 0.62:
                    ax.plot([p[0], q[0]], [p[1], q[1]], color=FAINT,
                            lw=1.1, zorder=1)
    for li, pts in enumerate(layers):
        for p in pts:
            node(ax, p, "", shades[li], r=0.13)
        ax.text(pts[0][0], 1.74, scores[li], ha="center", fontsize=10,
                weight="bold", color=HIGHLIGHT)
    ax.text(0.25, 0.5, "confirmed\nfraud", ha="center", fontsize=8.5)
    caption(ax, "risk diffuses outward, decaying with distance", fs=8.5)

    ax = axes[2]; panel(ax, "(c) Point-in-time leakage")
    ax.annotate("", xy=(1.95, 0.55), xytext=(0.05, 0.55),
                arrowprops=dict(arrowstyle="-|>", color=EDGE, lw=1.6))
    events = [(0.35, "edge\nDec 2", PHONE, True),
              (0.85, "edge\nDec 5", PHONE, True),
              (1.7, "edge\nDec 20", HIGHLIGHT, False)]
    for x, lab, col, ok in events:
        ax.plot([x, x], [0.55, 1.05], color=col, lw=2)
        ax.plot([x], [0.55], marker="o", color=col, markersize=7)
        ax.text(x, 1.22, lab, ha="center", fontsize=9, color=col,
                weight="bold")
        if not ok:
            ax.plot([x], [0.85], marker="x", color=HIGHLIGHT, ms=16,
                    mew=3)
    ax.plot([1.28, 1.28], [0.15, 1.5], color=HIGHLIGHT, lw=2.2,
            linestyle="--")
    ax.text(1.28, 1.62, "decision time t\n(Dec 10)", ha="center",
            fontsize=9, weight="bold", color=HIGHLIGHT)
    ax.text(0.62, 0.22, "visible: use ✓", ha="center", fontsize=9,
            color=PHONE)
    ax.text(1.7, 0.22, "future: leak ✗", ha="center", fontsize=9,
            color=HIGHLIGHT)
    caption(ax, "features may use only edges with timestamp ≤ t", fs=8.5)

    save(fig, path, "Figure 3.9 — Graph features and leakage (§3.6)")


def fig_embeddings(path="images/embeddings-random-walks.png"):
    """Figure 3.10 (3.7): random walk as sentence; embedding space clusters."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    ax = axes[0]; panel(ax, "(a) Random walks (DeepWalk / node2vec)")
    pos = {"M1": (0.3, 1.35), "dev": (0.85, 1.45), "M2": (1.45, 1.35),
           "ORG": (1.8, 0.7), "M3": (1.15, 0.55), "V1": (0.35, 0.45),
           "shop": (0.75, 0.95)}
    cols = {"dev": DEVICE, "shop": MERCHANT, "ORG": HIGHLIGHT}
    for u, v in [("M1", "dev"), ("M2", "dev"), ("M3", "dev"),
                 ("M1", "shop"), ("V1", "shop"), ("M2", "ORG"),
                 ("M3", "ORG"), ("M1", "M3")]:
        edge(ax, pos[u], pos[v], color=FAINT, width=1.3)
    route = ["M1", "dev", "M2", "ORG", "M3", "dev", "M1"]
    for u, v in zip(route, route[1:]):
        edge(ax, pos[u], pos[v], directed=True, color=HIGHLIGHT, width=2.4,
             rad=0.22)
    for lab, xy in pos.items():
        node(ax, xy, lab, cols.get(lab, ACCOUNT), r=0.15, fs=8)
    offsets = [(0.16, 0.15), (0.18, 0.18), (0.16, 0.15), (0.16, 0.15),
               (0.16, 0.15), (-0.2, 0.16)]
    for i, (lab, (dx, dy)) in enumerate(zip(route[:-1], offsets)):
        x, y = pos[lab]
        badge(ax, (x + dx, y + dy), str(i + 1))
    caption(ax, "walk = \"sentence\": M1 dev M2 ORG M3 dev M1 …", fs=8.5)

    ax = axes[1]
    ax.set_title("(b) Embedding space: proximity = similarity",
                 fontsize=12, weight="bold", pad=8)
    rng = np.random.default_rng(7)
    legit = rng.normal([0, 0], [1.15, 0.95], (140, 2))
    ring = rng.normal([3.1, 2.2], [0.42, 0.38], (16, 2))
    ax.scatter(legit[:, 0], legit[:, 1], s=22, color=FAINT, alpha=0.8,
               label="ordinary accounts")
    ax.scatter(ring[:, 0], ring[:, 1], s=55, color=HIGHLIGHT, alpha=0.75,
               label="ring members (unlabelled)")
    ax.scatter([3.05], [2.25], s=320, marker="*", color=HIGHLIGHT,
               edgecolor="white", linewidth=1.2, zorder=5,
               label="confirmed mule")
    circ = Circle((3.08, 2.22), 1.05, facecolor="none",
                  edgecolor=HIGHLIGHT, linestyle="--", linewidth=1.6)
    ax.add_patch(circ)
    ax.text(3.08, 3.45, "nearest neighbours = leads", ha="center",
            fontsize=9, color=HIGHLIGHT, weight="bold")
    ax.set_xlabel("embedding dim 1 (of 32–256)")
    ax.set_ylabel("embedding dim 2")
    ax.legend(fontsize=9, frameon=False, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_aspect("equal")

    save(fig, path, "Figure 3.10 — Node embeddings (§3.7)")


def fig_gnn(path="images/gnn-message-passing.png"):
    """Figure 3.11 (3.8): 1-hop and 2-hop message passing into a target."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0))
    target = (1.0, 0.85)
    hop1 = [(0.35, 1.45), (1.0, 1.55), (1.65, 1.45), (0.35, 0.25),
            (1.65, 0.25)]
    hop2 = [(0.12, 1.62), (0.62, 1.68), (1.42, 1.68), (1.9, 1.6),
            (0.12, 0.08), (0.7, 0.05), (1.35, 0.05), (1.9, 0.1)]

    ax = axes[0]; panel(ax, "(a) Layer 0: raw features")
    for p in hop1:
        edge(ax, target, p, color=FAINT, width=1.3)
        node(ax, p, "", ACCOUNT, r=0.12)
    node(ax, target, "M", HIGHLIGHT, r=0.18)
    ax.text(1.0, 0.42, "features:\n[amount, age,\nnew device]", ha="center",
            fontsize=8.5, style="italic")
    caption(ax, "target account M and its neighbours")

    ax = axes[1]; panel(ax, "(b) Layer 1: aggregate 1-hop")
    for p in hop1:
        ax.add_patch(FancyArrowPatch(
            p, target, arrowstyle="-|>", mutation_scale=20, linewidth=2.2,
            color=DEVICE, shrinkA=26, shrinkB=44, zorder=2))
        node(ax, p, "", ACCOUNT, r=0.12)
    node(ax, target, "M¹", HIGHLIGHT, r=0.2, fs=10)
    ax.text(1.0, 0.38, "mean / sum / attention\nof neighbour vectors",
            ha="center", fontsize=8.5, style="italic")
    caption(ax, "M¹ summarises M + 1-hop neighbourhood")

    ax = axes[2]; panel(ax, "(c) Layer 2: reach 2-hop")
    for p in hop2:
        q = min(hop1, key=lambda h: (h[0] - p[0]) ** 2 + (h[1] - p[1]) ** 2)
        edge(ax, p, q, directed=True, color=FAINT, width=1.2)
        node(ax, p, "", FAINT, r=0.085)
    for p in hop1:
        ax.add_patch(FancyArrowPatch(
            p, target, arrowstyle="-|>", mutation_scale=20, linewidth=2.2,
            color=DEVICE, shrinkA=26, shrinkB=44, zorder=2))
        node(ax, p, "", ACCOUNT, r=0.12)
    node(ax, target, "M²", HIGHLIGHT, r=0.2, fs=10)
    caption(ax, "after k layers: k-hop summary (2–3 is usually enough)",
            fs=8.5)

    save(fig, path, "Figure 3.11 — GNN message passing (§3.8)")


def fig_anomaly_patterns(path="images/anomaly-patterns.png"):
    """Figure 3.12 (3.9): bipartite core, mule pass-through, burst."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0))

    ax = axes[0]; panel(ax, "(a) Dense bipartite core (farm)")
    ids = [(0.3, y) for y in np.linspace(0.12, 1.42, 6)]
    attrs = [(1.7, y) for y in [1.35, 0.85, 0.35]]
    attr_lab = ["addr", "phone", "email"]
    attr_col = [DEVICE, PHONE, MERCHANT]
    rng = np.random.default_rng(5)
    for p in ids:
        for q in attrs:
            if rng.random() < 0.78:
                ax.plot([p[0], q[0]], [p[1], q[1]], color=HIGHLIGHT,
                        lw=1.0, alpha=0.55, zorder=1)
    for i, p in enumerate(ids):
        node(ax, p, f"ID{i+1}", ACCOUNT, r=0.13, fs=8)
    for q, lab, col in zip(attrs, attr_lab, attr_col):
        node(ax, q, lab, col, r=0.19, fs=8)
    ax.text(0.3, 1.64, "identities", ha="center", fontsize=9,
            style="italic")
    ax.text(1.7, 1.64, "shared attributes", ha="center", fontsize=9,
            style="italic")
    caption(ax, "20 identities × 3 addresses is no family", fs=8.5)

    ax = axes[1]; panel(ax, "(b) Mule pass-through motif")
    mule = (1.0, 0.9)
    for i, y in enumerate([1.45, 1.05, 0.65, 0.25]):
        p = (0.22, y)
        node(ax, p, f"V{i+1}", ACCOUNT, r=0.12, fs=8)
        edge(ax, p, mule, directed=True, width=1.6)
    node(ax, mule, "M", HIGHLIGHT, r=0.19)
    edge(ax, mule, (1.8, 0.9), directed=True, width=4.2)
    node(ax, (1.8, 0.9), "ORG", MERCHANT, r=0.19, fs=8)
    ax.text(0.55, 1.68, "in: $9,800", ha="center", fontsize=10,
            weight="bold", color=ACCOUNT)
    ax.text(1.45, 1.32, "out: $9,700", ha="center", fontsize=10,
            weight="bold", color=MERCHANT)
    ax.text(1.0, 0.38, "held 3 hours\nout/in ≈ 0.99", ha="center",
            fontsize=9, style="italic")
    caption(ax, "amounts in ≈ out, minimal retention")

    ax = axes[2]
    ax.set_title("(c) Burst: new counterparties / day", fontsize=12,
                 weight="bold", pad=8)
    days = np.arange(1, 31)
    rng = np.random.default_rng(11)
    counts = rng.poisson(2.0, 30)
    counts[23] = 47
    cols = [HIGHLIGHT if c > 10 else ACCOUNT for c in counts]
    ax.bar(days, counts, color=cols, width=0.8)
    ax.axhline(2.0, color=PHONE, linestyle="--", lw=1.6)
    ax.text(2, 6, "baseline ≈ 2/day", fontsize=9, color=PHONE)
    ax.annotate("47 in one day\n(scan statistic flags it)",
                xy=(24, 47), xytext=(10, 38), fontsize=9,
                color=HIGHLIGHT, weight="bold",
                arrowprops=dict(arrowstyle="->", color=HIGHLIGHT))
    ax.set_xlabel("day"); ax.set_ylabel("new counterparties")
    ax.spines[["top", "right"]].set_visible(False)

    save(fig, path, "Figure 3.12 — Structural anomaly patterns (§3.9)")


def fig_scale(path="images/scale-sparse-vs-dense.png"):
    """Figure 3.13 (3.10): sparse vs dense memory; algorithm cost ladder."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))

    ax = axes[0]
    ax.set_title("(a) Adjacency memory vs graph size", fontsize=12,
                 weight="bold", pad=8)
    n = np.logspace(3, 8, 60)
    dense_gb = 8 * n ** 2 / 1e9          # float64 matrix
    sparse_gb = 16 * 10 * n / 1e9        # ~10 edges/node, 16 B per edge
    ax.plot(n, dense_gb, color=HIGHLIGHT, lw=2.4,
            label="dense matrix $O(n^2)$")
    ax.plot(n, sparse_gb, color=PHONE, lw=2.4,
            label="sparse / adjacency list $O(n+m)$")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("nodes $n$"); ax.set_ylabel("memory (GB)")
    ax.legend(fontsize=9, frameon=False, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.annotate("$n=10^5$: dense = 80 GB", xy=(1e5, 80), xytext=(2e3, 3e3),
                fontsize=9, color=HIGHLIGHT,
                arrowprops=dict(arrowstyle="->", color=HIGHLIGHT))
    ax.annotate("$n=10^7$: sparse ≈ 1.6 GB", xy=(1e7, 1.6),
                xytext=(3e5, 0.02), fontsize=9, color=PHONE,
                arrowprops=dict(arrowstyle="->", color=PHONE))

    ax = axes[1]
    ax.set_title("(b) Algorithm cost is the escalation ladder",
                 fontsize=12, weight="bold", pad=8)
    algos = ["degree", "label\npropagation", "Louvain\ncommunities",
             "PageRank", "exact\nbetweenness"]
    cost = [1, 8, 25, 60, 4000]  # schematic relative cost at fixed n, m
    cols = [PHONE, PHONE, ACCOUNT, ACCOUNT, HIGHLIGHT]
    bars = ax.bar(algos, cost, color=cols, width=0.62)
    ax.set_yscale("log")
    ax.set_ylabel("relative cost (log scale, schematic)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=9)
    for b, c in zip(bars, cost):
        ax.text(b.get_x() + b.get_width() / 2, c * 1.35, f"×{c:,}",
                ha="center", fontsize=10, weight="bold")
    ax.text(2.45, 320, "$O(nm)$: sample\nk pivots instead", ha="center",
            fontsize=9, color=HIGHLIGHT, weight="bold")
    ax.set_ylim(0.6, 30000)

    save(fig, path, "Figure 3.13 — Scale: sparse beats dense (§3.10)")


def fig_ethics_audit(path="images/ethics-rule-audit.png"):
    """Figure 3.14 (3.11): who a guilt-by-association rule actually hits.

    Numbers are the chapter's own worked audit (Applied Python - 3.11):
    flagged rate 0.5% vs 6.4%, precision 0.0% vs 0.8%.
    """
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), sharey=True)
    groups = ["own device\n(80% of applicants)",
              "shared household\n(20% of applicants)"]
    panels = [("(a) Flagged by the rule", [0.5, 6.4],
               "shared-household applicants flagged ~12× as often"),
              ("(b) Of those flagged, actually fraud", [0.0, 0.8],
               "precision stays near the 1% base rate")]
    for ax, (title, vals, note) in zip(axes, panels):
        ax.set_title(title, fontsize=12, weight="bold", pad=8)
        bars = ax.bar(groups, vals, color=[ACCOUNT, HIGHLIGHT], width=0.55)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.18, f"{v:.1f}%",
                    ha="center", fontsize=13, weight="bold")
        ax.set_ylim(0, 7.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.text(0.5, 7.05, note, ha="center", fontsize=9.5, style="italic")
    axes[0].set_ylabel("% of group")
    fig.text(0.5, -0.035,
             "Rule: \"decline anyone sharing a device with confirmed fraud\" "
             "— it punishes proximity, not conduct.",
             ha="center", fontsize=10.5, weight="bold", color=HIGHLIGHT)
    save(fig, path, "Figure 3.14 — Auditing a guilt-by-association rule (§3.11)")


if __name__ == "__main__":
    fig_graph_types()            # Figure 3.1  (3.1.1)
    fig_representations()        # Figure 3.2  (3.1.2)
    fig_paths_walks_cycles()     # Figure 3.3  (3.1.3)
    fig_degree_distributions()   # Figure 3.4  (3.1.4)
    fig_graph_design()           # Figure 3.5  (3.2)
    fig_centrality()             # Figure 3.6  (3.3)
    fig_communities()            # Figure 3.7  (3.4)
    fig_link_prediction()        # Figure 3.8  (3.5)
    fig_graph_features()         # Figure 3.9  (3.6)
    fig_embeddings()             # Figure 3.10 (3.7)
    fig_gnn()                    # Figure 3.11 (3.8)
    fig_anomaly_patterns()       # Figure 3.12 (3.9)
    fig_scale()                  # Figure 3.13 (3.10)
    fig_ethics_audit()           # Figure 3.14 (3.11)
