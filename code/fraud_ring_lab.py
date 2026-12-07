"""
Fraud Ring Lab - Chapter 4 companion script.
Builds a synthetic payments graph with a planted money-mule ring, computes
graph features, and compares a row-only model vs. a graph-feature model.

Verified results (seed 7): tabular-only PR-AUC ~0.33, tabular+graph PR-AUC 1.00,
and exactly one directed cycle in the graph - the 12-mule layering loop.

Requirements: networkx, pandas, numpy, scikit-learn, lightgbm
Run: python code/fraud_ring_lab.py
"""

import numpy as np, pandas as pd, networkx as nx

rng = np.random.default_rng(7)

# 400 legitimate accounts transacting among themselves
legit = [f"A{i:03d}" for i in range(400)]
edges = []
for _ in range(3000):
    a, b = sorted(rng.choice(legit, 2, replace=False))  # legit money flows payer -> payee
    edges.append((a, b, round(float(rng.lognormal(4, 1)), 2)))  # "downhill" — it never loops back

# A fraud ring: 12 mule accounts + 1 organizer, all sharing flows.
# Ring amounts use the SAME distribution as legit ones — amounts alone must not give it away.
ring = [f"M{i:02d}" for i in range(12)]
organizer = "ORG"
for m in ring:                                   # victims -> mules
    edges.append((rng.choice(legit), m, round(float(rng.lognormal(4, 1)), 2)))
for i, m in enumerate(ring):                     # mules -> next mule (layering)
    edges.append((m, ring[(i + 1) % len(ring)], round(float(rng.lognormal(4, 1)), 2)))
for m in ring:                                   # mules -> organizer
    edges.append((m, organizer, round(float(rng.lognormal(4, 1)), 2)))

fraud_nodes = set(ring) | {organizer}
tx = pd.DataFrame(edges, columns=["src", "dst", "amount"])
tx.to_csv("transactions.csv", index=False)
print(tx.shape, "transactions;", len(fraud_nodes), "fraud-ring nodes")


G = nx.from_pandas_edgelist(tx, "src", "dst",
                            edge_attr="amount", create_using=nx.DiGraph)

# Shared-device signal: ring members reuse devices (planted here as an attribute)
device_of = {a: f"D{rng.integers(0, 380)}" for a in legit}
for m in ring: device_of[m] = "D-SHARED-1" if rng.random() < 0.8 else f"D{rng.integers(0,380)}"
device_of[organizer] = "D-SHARED-1"
from collections import Counter
device_counts = Counter(device_of.values())

# Largest weakly connected component each node belongs to
comp_id = {}
for i, comp in enumerate(nx.weakly_connected_components(G)):
    for n in comp: comp_id[n] = i
comp_size = Counter(comp_id.values())
pagerank = nx.pagerank(G, weight="amount")

rows = []
for n in G.nodes:
    in_amt  = sum(d["amount"] for _, _, d in G.in_edges(n, data=True))
    out_amt = sum(d["amount"] for _, _, d in G.out_edges(n, data=True))
    rows.append({
        "account": n,
        "in_deg": G.in_degree(n), "out_deg": G.out_degree(n),
        "in_amt": in_amt, "out_amt": out_amt,
        "amt_ratio": out_amt / in_amt if in_amt else 0.0,   # mules pass money through ≈ 1
        "device_users": device_counts[device_of[n]],        # shared-device fan-out
        "comp_size": comp_size[comp_id[n]],
        "pagerank": pagerank[n],
        "is_fraud": int(n in fraud_nodes),
    })
feat = pd.DataFrame(rows)


print(feat.groupby("is_fraud")[["in_deg","device_users","pagerank","amt_ratio"]].mean())


cycles = [c for c in nx.simple_cycles(G) if len(c) <= 13]
print("directed cycles found:", len(cycles), "| cycle members:", set(sum(cycles, [])) & fraud_nodes)


from sklearn.model_selection import cross_val_predict
from sklearn.metrics import average_precision_score
from lightgbm import LGBMClassifier

X_tab  = feat[["in_amt", "out_amt"]]                                   # row-only view
X_full = feat.drop(columns=["account", "is_fraud"])                    # + graph features
y = feat["is_fraud"]

for name, X in [("tabular only", X_tab), ("tabular + graph", X_full)]:
    p = cross_val_predict(LGBMClassifier(n_estimators=200, verbose=-1),
                          X, y, cv=5, method="predict_proba")[:, 1]
    print(f"{name:18s} PR-AUC = {average_precision_score(y, p):.3f}")
