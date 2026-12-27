"""
Chapter 4 figures.

4.1 the planted ring (4.1), 4.2 amount distributions overlap (4.2),
4.3 feature means, legitimate vs ring (4.4), 4.4 the PR-AUC payoff (4.5).

Figures 4.2 and 4.3 are computed from the lab data regenerated exactly as
in Section 4.2 (seed 7); PageRank is by power iteration, so the script
needs matplotlib and numpy only. Figure 4.4 plots the PR-AUC values
verified in Section 4.5 (tabular only 0.331, tabular + graph 1.000).
Fixed coordinates and a fixed seed, so every figure is identical on
every run.

Run:  python code/chapter4_figures.py
Writes: images/lab-*.png (one PNG per figure)
"""

import os
from decimal import Decimal, ROUND_HALF_UP
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch

ACCOUNT = "#3b6ea5"   # steel blue
DEVICE = "#e08a2e"    # orange
PHONE = "#4c9a6c"     # green
MERCHANT = "#7d5ba6"  # purple
RING = "#c0392b"      # red, the fraud ring
EDGE = "#555555"


def node(ax, xy, label, color=ACCOUNT, r=0.16, fs=10):
    ax.add_patch(Circle(xy, r, facecolor=color, edgecolor="white",
                        linewidth=1.5, zorder=3))
    ax.text(xy[0], xy[1], label, ha="center", va="center", fontsize=fs,
            color="white", weight="bold", zorder=4)


def arrow(ax, p, q, color=EDGE, rad=0.0, width=1.6, shrink_b=14):
    ax.add_patch(FancyArrowPatch(
        p, q, arrowstyle="-|>", mutation_scale=16, linewidth=width,
        color=color, shrinkA=14, shrinkB=shrink_b, zorder=2,
        connectionstyle=f"arc3,rad={rad}"))


def save(fig, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path)


def lab_data():
    """Regenerate the Section 4.2 lab data (seed 7) and the Section 4.3
    features the figures need, without pandas/networkx."""
    rng = np.random.default_rng(7)
    legit = [f"A{i:03d}" for i in range(400)]
    edges = []
    for _ in range(3000):
        a, b = sorted(rng.choice(legit, 2, replace=False))
        edges.append((a, b, round(float(rng.lognormal(4, 1)), 2)))
    ring = [f"M{i:02d}" for i in range(12)]
    organizer = "ORG"
    for m in ring:                                   # victims -> mules
        edges.append((rng.choice(legit), m,
                      round(float(rng.lognormal(4, 1)), 2)))
    for i, m in enumerate(ring):                     # layering loop
        edges.append((m, ring[(i + 1) % len(ring)],
                      round(float(rng.lognormal(4, 1)), 2)))
    for m in ring:                                   # mules -> organizer
        edges.append((m, organizer, round(float(rng.lognormal(4, 1)), 2)))
    fraud_nodes = set(ring) | {organizer}

    device_of = {a: f"D{rng.integers(0, 380)}" for a in legit}
    for m in ring:
        device_of[m] = ("D-SHARED-1" if rng.random() < 0.8
                        else f"D{rng.integers(0, 380)}")
    device_of[organizer] = "D-SHARED-1"
    device_counts = Counter(device_of.values())

    nodes = list(dict.fromkeys([s for s, _, _ in edges]
                               + [d for _, d, _ in edges]))
    idx = {n: i for i, n in enumerate(nodes)}
    # Aggregate parallel edges like nx.DiGraph (last amount wins).
    agg = {}
    for s, d, amt in edges:
        agg[(s, d)] = amt
    in_deg = Counter(d for _, d in agg)
    in_amt, out_amt = Counter(), Counter()
    for (s, d), amt in agg.items():
        out_amt[s] += amt
        in_amt[d] += amt

    # Weighted PageRank (alpha 0.85) by power iteration, as nx.pagerank.
    n = len(nodes)
    pr = np.ones(n) / n
    out_w = np.zeros(n)
    for (s, _), amt in agg.items():
        out_w[idx[s]] += amt
    for _ in range(200):
        new = np.full(n, 0.15 / n)
        dangling = sum(pr[idx[v]] for v in nodes if out_w[idx[v]] == 0)
        new += 0.85 * dangling / n
        for (s, d), amt in agg.items():
            new[idx[d]] += 0.85 * pr[idx[s]] * amt / out_w[idx[s]]
        if np.abs(new - pr).sum() < 1e-12:
            pr = new
            break
        pr = new

    rows = [{
        "in_deg": in_deg[v],
        "device_users": device_counts[device_of[v]],
        "pagerank": pr[idx[v]],
        "amt_ratio": out_amt[v] / in_amt[v] if in_amt[v] else 0.0,
        "is_fraud": int(v in fraud_nodes),
    } for v in nodes]
    return edges, fraud_nodes, rows


def fig_ring_scenario(path="images/lab-ring-scenario.png"):
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.set_xlim(-0.2, 4.2)
    ax.set_ylim(-0.65, 3.35)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Figure 4.1 — The planted ring (§4.1)",
                 fontsize=13, weight="bold")
    victims = [(0.3, 2.4), (0.3, 1.3), (0.3, 0.2)]
    mules = [(1.7, 2.4), (1.7, 1.3), (1.7, 0.2)]
    for v, m in zip(victims, mules):
        node(ax, v, "A", ACCOUNT)
        node(ax, m, "M", RING)
        arrow(ax, v, m)
    arrow(ax, mules[0], mules[1], RING)
    arrow(ax, mules[1], mules[2], RING)
    arrow(ax, mules[2], mules[0], RING, rad=0.45)
    for m in mules:
        arrow(ax, m, (3.4, 1.3), MERCHANT, rad=0.12, shrink_b=38)
    node(ax, (3.4, 1.3), "ORG", MERCHANT, r=0.24, fs=10)
    node(ax, (1.7, -0.35), "dev", DEVICE, r=0.2, fs=9)
    for m in mules:
        # Offset so the dashed device links are not hidden behind the
        # vertically stacked mule nodes.
        ax.plot([m[0] - 0.14, 1.58], [m[1] - 0.08, -0.28], color=DEVICE,
                lw=1.2, ls="--", zorder=1)
    ax.text(0.3, 2.85, "victims /\nlegit accounts", ha="center", fontsize=10)
    ax.text(1.7, 2.85, "12 mules: layering loop\n(one directed cycle)",
            ha="center", fontsize=10)
    ax.text(3.4, 2.85, "organizer", ha="center", fontsize=10)
    ax.text(2.55, -0.35, "most mules share\none device", fontsize=10,
            va="center")
    fig.tight_layout()
    save(fig, path)


def fig_amounts_overlap(edges, fraud_nodes,
                        path="images/lab-amounts-overlap.png"):
    legit_amt = [amt for s, d, amt in edges
                 if s not in fraud_nodes and d not in fraud_nodes]
    ring_amt = [amt for s, d, amt in edges
                if s in fraud_nodes or d in fraud_nodes]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    bins = np.logspace(0, 3.4, 36)
    ax.hist(legit_amt, bins=bins, density=True, alpha=0.65, color=ACCOUNT,
            label=f"legitimate ({len(legit_amt):,} tx)")
    ax.hist(ring_amt, bins=bins, density=True, alpha=0.75, color=RING,
            label=f"ring-touching ({len(ring_amt)} tx)")
    ax.set_xscale("log")
    ax.set_xlabel("transaction amount ($)")
    ax.set_ylabel("density")
    ax.set_title("Figure 4.2 — Amounts give nothing away (§4.2)\n"
                 "Same lognormal distribution by design",
                 fontsize=13, weight="bold")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, path)


def fig_feature_means(rows, path="images/lab-feature-means.png"):
    panels = [("in_deg", "in-degree", "{:.2f}"),
              ("device_users", "accounts per device", "{:.2f}"),
              ("amt_ratio", "pass-through ratio out/in", "{:.2f}"),
              ("pagerank", "PageRank", "{:.4f}")]
    means = {col: [np.mean([r[col] for r in rows if r["is_fraud"] == k])
                   for k in (0, 1)] for col, _, _ in panels}
    print("feature means (legit, ring):",
          {c: [round(float(v), 4) for v in vals]
           for c, vals in means.items()})
    fig, axes = plt.subplots(1, 4, figsize=(11, 4.6))
    fig.suptitle("Figure 4.3 — What the graph sees (§4.4): "
                 "mean feature, legitimate vs ring",
                 fontsize=13, weight="bold")
    for ax, (col, title, fmt) in zip(axes, panels):
        vals = means[col]
        ax.bar(["legit", "ring"], vals, color=[ACCOUNT, RING], width=0.62)
        for i, v in enumerate(vals):
            # Round half up so labels match the chapter's table (2.025 -> 2.03).
            places = Decimal("0.0001") if fmt.endswith("4f}") else Decimal("0.01")
            label = str(Decimal(repr(float(v))).quantize(
                places, rounding=ROUND_HALF_UP))
            ax.text(i, v, label, ha="center", va="bottom",
                    fontsize=10, weight="bold")
        ax.set_title(title, fontsize=11)
        ax.set_ylim(0, max(vals) * 1.22)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", labelsize=9)
    fig.tight_layout()
    save(fig, path)


def fig_payoff(path="images/lab-pr-auc-payoff.png"):
    # PR-AUC values verified in Section 4.5.
    vals = [0.331, 1.000]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.bar(["tabular only\n(in_amt, out_amt)", "tabular + graph features"],
           vals, color=[EDGE, PHONE], width=0.55)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.03, f"PR-AUC {v:.3f}", ha="center", fontsize=12,
                weight="bold")
    ax.set_ylim(0, 1.18)
    ax.set_ylabel("PR-AUC (5-fold CV, seed 7)")
    ax.set_title("Figure 4.4 — The payoff (§4.5)\n"
                 "Exactly one directed cycle in 3,036 transactions: "
                 "the 12 mules", fontsize=13, weight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, path)


if __name__ == "__main__":
    edges, fraud_nodes, rows = lab_data()
    print(len(edges), "transactions;", len(fraud_nodes), "fraud-ring nodes")
    fig_ring_scenario()
    fig_amounts_overlap(edges, fraud_nodes)
    fig_feature_means(rows)
    fig_payoff()
