"""
Chapter 5 figures.

5.1 the online scoring path (5.1.1), 5.2 the two-speed graph pattern
(5.1.3), 5.3 labels arrive late (5.2.5), 5.4 thresholds are cost
decisions (5.3.4).

All numbers are the chapter's own: end-to-end budget 100-300 ms with
the fraud layer owning 20-50 ms, single-digit-ms feature lookups,
1-5 ms tree inference (5.1.1); chargebacks at 30-120 days and
investigator dispositions in days (5.2.5). Figure 5.4's curves are
illustrative units, as labelled. Matplotlib and numpy only, fixed
coordinates, so every figure is identical on every run.

Run:  python code/chapter5_figures.py
Writes: images/production-*.png (one PNG per figure)
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ACCOUNT = "#3b6ea5"   # steel blue
DEVICE = "#e08a2e"    # orange
PHONE = "#4c9a6c"     # green
MERCHANT = "#7d5ba6"  # purple
EDGE = "#555555"
LIGHT = "#eef3f8"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def box(ax, x, y, w, h, text, fc, ec="white", tc="white", fs=10):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
        fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            color=tc, fontsize=fs, weight="bold", linespacing=1.35)


def arrow(ax, a, b, color=EDGE):
    ax.add_patch(FancyArrowPatch(
        a, b, arrowstyle="-|>", mutation_scale=14, color=color, lw=1.6,
        shrinkA=2, shrinkB=2))


def diagram(title):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    ax.set_title(title, fontsize=13, weight="bold", loc="left", pad=14)
    return fig, ax


def save(fig, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", path)


def fig_online_path(path="images/production-online-scoring-path.png"):
    fig, ax = diagram("Figure 5.1 — The online scoring path (§5.1.1)")
    steps = [("Event\narrives", ACCOUNT),
             ("Feature store\nsingle-digit ms", DEVICE),
             ("Model inference\n1–5 ms (trees)", PHONE),
             ("Decisioning\nscore + rules", MERCHANT),
             ("Approve /\nchallenge /\ndecline / review", ACCOUNT)]
    for i, (text, color) in enumerate(steps):
        x = 0.15 + i * 1.97
        box(ax, x, 2.5, 1.72, 1.55, text, color, fs=9.5)
        if i < 4:
            arrow(ax, (x + 1.74, 3.28), (x + 1.95, 3.28))
    ax.annotate("", xy=(9.75, 4.55), xytext=(0.15, 4.55),
                arrowprops=dict(arrowstyle="<->", color=EDGE, lw=1.4))
    ax.text(4.95, 4.78,
            "End-to-end budget 100–300 ms  ·  fraud layer owns ~20–50 ms",
            ha="center", fontsize=10.5, weight="bold")
    box(ax, 2.0, 0.55, 6.0, 1.05,
        "Feature store times out?  →  reduced features or rules-only\n"
        "Graceful degradation, never fail the transaction",
        LIGHT, ec=DEVICE, tc="#333333", fs=9.5)
    arrow(ax, (3.0, 2.48), (3.6, 1.65), DEVICE)
    save(fig, path)


def fig_two_speed(path="images/production-two-speed-graph.png"):
    fig, ax = diagram("Figure 5.2 — The two-speed graph pattern (§5.1.3)")
    box(ax, 0.2, 3.15, 2.2, 1.35, "Transaction\nstream", ACCOUNT)
    box(ax, 3.1, 3.75, 3.0, 1.25,
        "FAST: streaming /\nmicro-batch\n1–2 hop aggregates", DEVICE, fs=9.5)
    box(ax, 3.1, 1.85, 3.0, 1.25,
        "SLOW: nightly GNN training\nover the full graph", MERCHANT, fs=9.5)
    box(ax, 6.9, 2.8, 2.7, 1.35, "Feature store\n→ online scorer", PHONE)
    arrow(ax, (2.45, 3.95), (3.05, 4.35))
    arrow(ax, (2.45, 3.55), (3.05, 2.65))
    arrow(ax, (6.15, 4.35), (6.85, 3.75))
    arrow(ax, (6.15, 2.45), (6.85, 3.2))
    ax.text(4.6, 5.25,
            "Slightly stale, cheap to serve — most of the graph signal",
            ha="center", color=DEVICE, weight="bold", fontsize=9.5)
    ax.text(4.6, 1.35,
            "Node embeddings: depth, but not for a brand-new entity",
            ha="center", color=MERCHANT, weight="bold", fontsize=9.5)
    box(ax, 1.7, 0.15, 6.6, 0.75,
        "Cold start → fast-speed features + defaults are the fallback",
        LIGHT, ec=EDGE, tc="#333333")
    save(fig, path)


def fig_label_delay(path="images/production-label-delay.png"):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.set_title("Figure 5.3 — Labels arrive late (§5.2.5)",
                 fontsize=13, weight="bold", loc="left", pad=14)
    items = [("Score distribution\n(proxy)", 0, 1, ACCOUNT, "immediate"),
             ("Alert rate / analyst\nconfirm rate", 1, 10, PHONE, "days"),
             ("Chargebacks", 30, 120, MERCHANT, "30–120 days")]
    for i, (label, a, b, color, note) in enumerate(items):
        y = len(items) - 1 - i
        ax.barh(y, b - a, left=a, height=0.52, color=color, alpha=0.9)
        ax.text(b + 3, y, note, va="center", fontsize=10)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([x[0] for x in reversed(items)])
    ax.set_xlabel("Days after the transaction")
    ax.set_xlim(0, 150)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.text(0, -1.15,
            "Recent weeks are unusable — or only provisionally labelled — "
            "until the outcome window closes.",
            fontsize=9.5, color=EDGE)
    save(fig, path)


def fig_cost_curve(path="images/production-threshold-cost-curve.png"):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    x = np.linspace(0, 1, 300)
    fraud = 100 * np.exp(-3.2 * x) + 4
    friction = 6 + 55 * x ** 2.6
    ops = 18 * np.exp(-((x - 0.35) ** 2) / 0.08) + 5
    total = fraud + friction + ops
    ax.plot(x, fraud, color=MERCHANT, lw=2.2, label="Fraud losses missed")
    ax.plot(x, friction, color=DEVICE, lw=2.2,
            label="Friction: false declines, abandonment")
    ax.plot(x, ops, color=PHONE, lw=2.2, label="Investigation cost")
    ax.plot(x, total, color=ACCOUNT, lw=3, label="Total cost of control")
    i = int(np.argmin(total))
    ax.scatter([x[i]], [total[i]], s=70, color=ACCOUNT, zorder=5)
    ax.annotate("Threshold belongs\nat the cost minimum,\n"
                "not at a round number",
                xy=(x[i], total[i]), xytext=(x[i] + 0.13, total[i] + 28),
                arrowprops=dict(arrowstyle="->", color=EDGE), fontsize=10)
    ax.set_xlabel("Decision threshold  →  stricter")
    ax.set_ylabel("Cost (illustrative units)")
    ax.set_title("Figure 5.4 — Thresholds are cost decisions (§5.3.4)",
                 fontsize=13, weight="bold", loc="left", pad=14)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    ax.grid(alpha=0.25)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    save(fig, path)


if __name__ == "__main__":
    fig_online_path()
    fig_two_speed()
    fig_label_delay()
    fig_cost_curve()
