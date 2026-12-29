"""
Chapter 2 figures.

2.1 the fraud triangle (2.1.2), 2.2 the attacker's economics worked
example (2.1.3), 2.3 laundering's three stages (2.6.1), 2.4 the
detection stack and alert arithmetic (2.8, 2.8.5).

All numbers are the chapter's own: expected profit $270 baseline,
$20 after a step-up challenge drops success 0.8 to 0.3, and
150 - (30 + 500) = -$380 once capture rises to 10% (2.1.3);
card-fraud alert precision often 1-10%, AML monitoring frequently
below 5% (2.8.5). Matplotlib only, fixed coordinates, so every
figure is identical on every run.

Run:  python code/chapter2_figures.py
Writes: images/fraud-triangle.png, images/attacker-economics.png,
        images/laundering-stages.png, images/detection-stack.png
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

ACCOUNT = "#3b6ea5"   # steel blue
DEVICE = "#e08a2e"    # orange
PHONE = "#4c9a6c"     # green
MERCHANT = "#7d5ba6"  # purple
EDGE = "#555555"
LIGHT = "#eef3f8"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def box(ax, x, y, w, h, text, fc, ec="white", tc="white", fs=9.5):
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


def fig_fraud_triangle(path="images/fraud-triangle.png"):
    fig, ax = diagram("Figure 2.1 — The fraud triangle (§2.1.2)")
    ax.add_patch(Polygon([(5, 5.15), (1.6, 1.55), (8.4, 1.55)], closed=True,
                         fc=LIGHT, ec=EDGE, lw=1.4))
    ax.text(5, 4.35, "Pressure\n(or incentive)", ha="center", va="center",
            fontsize=11, weight="bold", color=ACCOUNT)
    ax.text(3.15, 2.15, "Opportunity", ha="center", fontsize=11,
            weight="bold", color=DEVICE)
    ax.text(3.15, 1.82, "the only leg an\ninstitution directly controls",
            ha="center", fontsize=8.5, color=EDGE)
    ax.text(6.95, 2.15, "Rationalization", ha="center", fontsize=11,
            weight="bold", color=MERCHANT)
    ax.text(6.95, 1.82, "“it's a loan,\nI'll pay it back”",
            ha="center", fontsize=8.5, color=EDGE)
    ax.text(5, 0.85,
            "Fraud occurs when all three coincide (Cressey, 1950s) — "
            "shrink opportunity.",
            ha="center", fontsize=10, weight="bold")
    ax.text(5, 0.45,
            "Certainty of detection deters more than severity of punishment.",
            ha="center", fontsize=9.5, color=EDGE)
    save(fig, path)


def fig_attacker_economics(path="images/attacker-economics.png"):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    labels = ["Baseline\n0.8 × $500 − ($30 + 0.02 × $5,000)",
              "Step-up challenge\nsuccess 0.8 → 0.3",
              "+ better detection\ncapture 2% → 10%"]
    values = [270, 20, -380]
    bars = ax.bar(labels, values, color=[DEVICE, ACCOUNT, PHONE], width=0.55)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2,
                v + (12 if v >= 0 else -28),
                f"${v:,}" if v >= 0 else "−$380",
                ha="center", fontsize=11, weight="bold")
    ax.axhline(0, color=EDGE, lw=1.2)
    ax.set_ylabel("Attacker's expected profit per attempt ($)")
    ax.set_title("Figure 2.2 — Moving the attacker's equation (§2.1.3)",
                 fontsize=13, weight="bold", loc="left", pad=14)
    ax.set_ylim(-430, 350)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="x", labelsize=9)
    ax.text(0.5, -0.22,
            "Worked example from the chapter. Below zero, the rational "
            "attacker\nabandons the channel — and displaces to another "
            "(the balloon effect).",
            transform=ax.transAxes, ha="center", fontsize=9, color=EDGE)
    save(fig, path)


def fig_laundering_stages(path="images/laundering-stages.png"):
    fig, ax = diagram("Figure 2.3 — Laundering's three stages (§2.6.1)")
    box(ax, 0.25, 3.1, 2.9, 1.5,
        "1  Placement\nproceeds enter the\nfinancial system", ACCOUNT)
    box(ax, 3.55, 3.1, 2.9, 1.5,
        "2  Layering\nrapid transfers, shells,\ncross-border hops", DEVICE)
    box(ax, 6.85, 3.1, 2.9, 1.5,
        "3  Integration\nspent as apparently\nlegitimate wealth", PHONE)
    arrow(ax, (3.18, 3.85), (3.5, 3.85))
    arrow(ax, (6.48, 3.85), (6.8, 3.85))
    ax.text(5, 4.95, "Exposure is highest at placement, closest to the origin",
            ha="center", fontsize=10.5, weight="bold")
    box(ax, 1.3, 0.65, 7.4, 1.35,
        "Mule networks do the layering: many unrelated senders converge\n"
        "on one account, then fan out again — funds in and out within hours",
        LIGHT, ec=MERCHANT, tc="#333333")
    arrow(ax, (5, 3.05), (5, 2.05), MERCHANT)
    save(fig, path)


def fig_detection_stack(path="images/detection-stack.png"):
    fig, ax = diagram("Figure 2.4 — The detection stack (§2.8)")
    layers = [("Rules\nengines", ACCOUNT),
              ("Supervised ML\n(boosted trees)", DEVICE),
              ("Anomaly\ndetection", PHONE),
              ("Behavioral\nanalytics", MERCHANT),
              ("Entity\nresolution", ACCOUNT)]
    for i, (text, color) in enumerate(layers):
        box(ax, 0.25 + i * 1.95, 3.3, 1.78, 1.35, text, color, fs=9)
    ax.text(5, 5.15,
            "Not a model — a stack, each layer covering the others' "
            "failure modes",
            ha="center", fontsize=10.5, weight="bold")
    arrow(ax, (5, 3.25), (5, 2.75))
    box(ax, 1.1, 1.55, 7.8, 1.05,
        "Alerts per day  ≤  investigators × cases per investigator per day",
        LIGHT, ec=DEVICE, tc="#333333", fs=10.5)
    ax.text(5, 1.05,
            "That arithmetic — not model AUC — sets the operating "
            "point (§2.8.5).",
            ha="center", fontsize=10, weight="bold")
    ax.text(5, 0.62,
            "Card-fraud alert precision often 1–10%; AML monitoring "
            "frequently below 5%.",
            ha="center", fontsize=9.5, color=EDGE)
    save(fig, path)


if __name__ == "__main__":
    fig_fraud_triangle()
    fig_attacker_economics()
    fig_laundering_stages()
    fig_detection_stack()
