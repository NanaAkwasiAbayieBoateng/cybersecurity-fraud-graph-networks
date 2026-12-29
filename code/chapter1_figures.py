"""
Chapter 1 figures.

1.1 the security properties (1.1.1), 1.2 defense in depth (1.1.3),
1.3 the cyber kill chain (1.2.2), 1.4 the TLS handshake (1.5.4).

All content is the chapter's own: the CIA triad plus authenticity and
non-repudiation (1.1.1); the five layers a phishing email must defeat
(1.1.3); Lockheed Martin's seven stages (1.2.2); TLS 1.3's one round
trip and ephemeral-DH forward secrecy (1.5.4). Matplotlib only, fixed
coordinates, so every figure is identical on every run.

Run:  python code/chapter1_figures.py
Writes: images/security-properties.png, images/defense-in-depth.png,
        images/kill-chain.png, images/tls-handshake.png
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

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


def fig_security_properties(path="images/security-properties.png"):
    fig, ax = diagram("Figure 1.1 — The security properties (§1.1.1)")
    box(ax, 3.4, 3.9, 3.2, 1.15,
        "Confidentiality\nonly the authorized see it", ACCOUNT)
    box(ax, 0.4, 2.15, 3.2, 1.15,
        "Integrity\nonly authorized change,\ndetectable otherwise", DEVICE)
    box(ax, 6.4, 2.15, 3.2, 1.15,
        "Availability\nthere when authorized\nusers need it", PHONE)
    ax.text(5, 3.55, "the CIA triad", ha="center", fontsize=10,
            style="italic", color=EDGE)
    box(ax, 0.4, 0.45, 4.45, 1.15,
        "+ Authenticity\nclaimed identity / origin is genuine", MERCHANT)
    box(ax, 5.15, 0.45, 4.45, 1.15,
        "+ Non-repudiation\ncannot plausibly deny the action", ACCOUNT)
    ax.text(5, 1.78, "where transactions and accountability are involved",
            ha="center", fontsize=9.5, color=EDGE)
    save(fig, path)


def fig_defense_in_depth(path="images/defense-in-depth.png"):
    fig, ax = diagram("Figure 1.2 — Defense in depth (§1.1.3)")
    layers = [("Mail filter", ACCOUNT), ("Endpoint agent", DEVICE),
              ("User training", PHONE), ("Egress controls", MERCHANT),
              ("Least privilege", ACCOUNT)]
    for i, (text, color) in enumerate(layers):
        box(ax, 0.3 + i * 1.92, 2.6, 1.72, 1.5, text, color)
        if i < 4:
            arrow(ax, (2.04 + i * 1.92, 3.35), (2.2 + i * 1.92, 3.35))
    ax.text(0.3, 4.55, "A phishing email must defeat every layer —",
            fontsize=11, weight="bold")
    ax.text(0.3, 4.22, "no single control is load-bearing",
            fontsize=11, weight="bold")
    box(ax, 1.6, 0.7, 6.8, 1.05,
        "Assume each layer will sometimes fail:\n"
        "design so failures are detected and contained",
        LIGHT, ec=DEVICE, tc="#333333")
    arrow(ax, (9.0, 2.55), (7.6, 1.8), DEVICE)
    save(fig, path)


def fig_kill_chain(path="images/kill-chain.png"):
    fig, ax = diagram("Figure 1.3 — The cyber kill chain (§1.2.2)")
    stages = ["1\nRecon-\nnaissance", "2\nWeaponi-\nzation", "3\nDelivery",
              "4\nExploit-\nation", "5\nInstall-\nation",
              "6\nCommand\n& control", "7\nActions on\nobjectives"]
    colors = [ACCOUNT, DEVICE, PHONE, MERCHANT, ACCOUNT, DEVICE, PHONE]
    for i, (text, color) in enumerate(zip(stages, colors)):
        box(ax, 0.12 + i * 1.4, 2.7, 1.24, 1.55, text, color, fs=8.5)
        if i < 6:
            arrow(ax, (1.38 + i * 1.4, 3.48), (1.5 + i * 1.4, 3.48))
    ax.text(5, 4.75, "Seven stages of an intrusion (Lockheed Martin)",
            ha="center", fontsize=11, weight="bold")
    box(ax, 1.4, 0.75, 7.2, 1.1,
        "Its defensive value: every stage is an opportunity\n"
        "to detect and break the chain",
        LIGHT, ec=ACCOUNT, tc="#333333")
    save(fig, path)


def fig_tls_handshake(path="images/tls-handshake.png"):
    fig, ax = diagram("Figure 1.4 — The TLS handshake, conceptually (§1.5.4)")
    box(ax, 0.3, 4.0, 2.0, 0.95, "Client\n(browser)", ACCOUNT)
    box(ax, 7.7, 4.0, 2.0, 0.95, "Server", MERCHANT)
    steps = [(3.55, "1  versions + cipher suites + key-exchange material →",
              ACCOUNT),
             (2.95, "←  2  choices + certificate chain + key-exchange material",
              MERCHANT),
             (2.35, "3  validate certificate · both derive session keys",
              PHONE)]
    for y, text, color in steps:
        ax.text(5, y, text, ha="center", fontsize=9.5, color=color,
                weight="bold")
    box(ax, 1.5, 0.55, 7.0, 1.25,
        "4  Application data: symmetric encryption + integrity\n"
        "TLS 1.3 = one round trip · ephemeral DH → forward secrecy",
        LIGHT, ec=PHONE, tc="#333333")
    save(fig, path)


if __name__ == "__main__":
    fig_security_properties()
    fig_defense_in_depth()
    fig_kill_chain()
    fig_tls_handshake()
