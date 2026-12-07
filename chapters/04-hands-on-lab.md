# Chapter 4 — Hands-On Lab: Building a Fraud-Ring Detector

## Learning objectives

After completing this lab you will be able to:

- Construct a directed, weighted payments graph from a transaction table
- Engineer structural graph features (degree, shared-attribute fan-out, PageRank, pass-through ratio)
- Detect a layering cycle in a payments graph and explain why it is anomalous
- Measure, with a proper metric, how much graph features add over a row-only model
- Recognize how an adversary adapts to each signal you deploy (Chapter 2's adversarial drift, made concrete)

**Companion code:** `code/fraud_ring_lab.py` in this repository contains the complete lab as a single runnable script. Every output shown below was produced by actually running it (seed 7).

```bash
pip install -r code/requirements.txt
python code/fraud_ring_lab.py
```

---

## 4.1 The scenario

A payments network has 400 legitimate accounts. Hidden among them is a **money-mule ring**: 12 mule accounts and 1 organizer. Victims send money to mules; the mules pass it around a loop (layering, Chapter 2) and on to the organizer. Most mules also share a single device — the ring operator's machine.

Your job: find the ring. The catch, and the point of the lab: **ring transaction amounts are drawn from the same distribution as legitimate amounts.** A model that only reads transaction rows should fail. A model that can see the network should not.

## 4.2 Generating the data

```python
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
```

Output:

```
(3036, 3) transactions; 13 fraud-ring nodes
```

Two design decisions deserve attention:

1. **Legitimate flows are "downhill."** Each legitimate payment goes from a lower-indexed to a higher-indexed account — a stylized version of a real pattern (wages flow in, spending flows out to merchants and bills). Legitimate money in this world never loops back, which is what will make cycles meaningful in §4.4.
2. **The labels (`fraud_nodes`) exist only for evaluation.** Nothing in the feature code below reads them. Keep it that way — the moment a feature peeks at the label, your metrics become fiction (Chapter 3, §3.6 on leakage).

## 4.3 Building the graph and engineering features

```python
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
```

Feature-by-feature, mapped to Chapter 3:

| Feature | Type | What it catches |
|---|---|---|
| `in_deg`, `out_deg` | Degree | Mules have few, focused counterparties compared with ordinary accounts |
| `in_amt`, `out_amt` | Tabular baseline | The row-only view — deliberately weak here |
| `amt_ratio` | Flow behavior | A mule's out/in ratio sits near 1 (money passes through); savers and spenders don't |
| `device_users` | Shared attribute | One device behind many accounts is the classic farm/ring signature |
| `comp_size` | Component | Ring members hide in the giant component here — a reminder that no single feature is magic |
| `pagerank` | Centrality | The organizer accumulates flow from every mule |

## 4.4 What the graph sees that the table doesn't

```python
print(feat.groupby("is_fraud")[["in_deg","device_users","pagerank","amt_ratio"]].mean())
```

```
            in_deg  device_users  pagerank  amt_ratio
is_fraud
0             7.40          2.03    0.0024       4.01
1             2.77          6.85    0.0032       1.33
```

Read the fraud row: fewer counterparties (2.77 vs 7.40), far more accounts per device (6.85 vs 2.03), and a pass-through ratio much closer to 1. None of these facts exist in any single transaction row — they are properties of the *network position*.

Now the cycle. Layering means money leaves and eventually returns; in a downhill legitimate world, a directed cycle should not exist at all:

```python
cycles = [c for c in nx.simple_cycles(G) if len(c) <= 13]
print("directed cycles found:", len(cycles), "| cycle members:", set(sum(cycles, [])) & fraud_nodes)
```

```
directed cycles found: 1 | cycle members: {'M01', 'M08', 'M02', 'M11', 'M09', 'M10',
                                            'M04', 'M07', 'M05', 'M06', 'M00', 'M03'}
```

Exactly one directed cycle in 3,036 transactions — and it is precisely the 12 mules. Two warnings from experience:

- **Cycle enumeration explodes.** `nx.simple_cycles` is exponential in the worst case. It is fast here only because this graph is nearly acyclic. On a dense real graph, never enumerate all cycles — search bounded neighborhoods around already-suspicious nodes.
- **Real payment graphs are not this clean.** Legitimate cycles exist (refunds, corrections, circular trade credit). The production version of this signal is "unusually many/short cycles relative to a baseline," not "a cycle exists." Choosing the null model *is* the modeling work.

## 4.5 The payoff: with vs. without graph features

```python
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
```

```
tabular only       PR-AUC = 0.331
tabular + graph    PR-AUC = 1.000
```

**PR-AUC 0.33 → 1.00.** The row-only model is barely better than chance at ranking the ring, because the ring was built to look normal row by row. The graph model separates it perfectly. This gap — not any single technique — is the argument of this entire book in one experiment.

A methodological note: this lab uses random cross-validation because the synthetic graph is static. With real data you must switch to the point-in-time discipline of Chapter 3, §3.6: build the graph as of each transaction's time, use only labels confirmed before that time, and split by time. Exercise 2 makes you confront why.

## 4.6 Exercises

1. **Ablation.** Remove `device_users` and rerun §4.5. How much performance survives on pure structure? Then remove everything except `device_users`. Which single signal is doing the most work, and what does that imply about where a real ring would attack first?
2. **Label propagation and leakage.** Add the feature "fraction of 1-hop neighbors that are fraud." Watch PR-AUC — then explain, in writing, exactly why this feature would be invalid in production and how the point-in-time rules of Chapter 3 fix it.
3. **Community detection.** Run `nx.community.louvain_communities` on the undirected version of `G`. Does any single community recover the ring? Report precision and recall of the best community against `fraud_nodes`.
4. **Break it (adversarial adaptation).** Make the ring smarter: give every mule its own device, and replace the layering loop with a star (every mule pays the organizer directly). Rerun everything. Which features still catch the ring? Which are now useless? This is Chapter 2's adversarial drift, experienced first-hand.
5. **Threshold economics.** At a review capacity of 15 alerts, what precision does the graph model achieve (use `precision_score` on the top-15 scores)? What does the row-only model's top-15 contain?

## 4.7 Taking it to real data: the Elliptic dataset

Everything in this lab transfers to the **Elliptic** Bitcoin dataset: nodes are transactions, edges are payment flows, labels are licit/illicit, and timestamps are real — which means you can (and must) apply the time-split discipline. Suggested project: rebuild §4.3's feature table on Elliptic, add 1-hop neighborhood aggregations computed point-in-time, and compare a GBM with and without them. It is the standard portfolio project for graph-fraud work, and it will teach you more than any synthetic dataset — including this one.

## Summary

- Relational signals (shared devices, pass-through ratios, centrality, cycles) expose fraud that is deliberately invisible at the row level.
- In this verified lab, graph features moved PR-AUC from 0.33 to 1.00 on a ring designed to defeat row-only detection.
- Cycle and motif signals need a realistic null model; enumeration does not scale naively.
- Labels are for evaluation. The instant a feature reads them, your metrics stop meaning anything.
- Every signal you deploy invites adaptation — Exercise 4 is the most important one in the chapter.

## Review questions

1. Why were ring amounts drawn from the legitimate distribution, and what would the lab have failed to demonstrate otherwise?
2. Which feature in §4.3 is a *shared-attribute* signal rather than a *structural* one, and why does the distinction matter for adversarial adaptation?
3. Explain why `comp_size` did not separate the ring in this graph. Under what real-world conditions would it?
4. State the three point-in-time rules for graph features and give a concrete failure story for each.
5. Your cycle detector fires 40 times a day in production, mostly on legitimate businesses. What are three hypotheses you would test before tuning the threshold?
