# Chapter 3 — Graph Networks for Security and Fraud

## Learning Objectives

After completing this chapter, you will be able to:

1. Define the core vocabulary of graph theory — nodes, edges, paths, components, degree distributions — and recognize which graph model (directed, weighted, bipartite, heterogeneous, temporal) fits a given problem.
2. Design a fraud or security graph from payments, identity, device, and login data, including the entity-resolution decisions that determine whether the graph is useful.
3. Compute and interpret the centrality measures — degree, closeness, betweenness, eigenvector, PageRank, Katz — and explain what each reveals about brokers, collectors, hubs, and critical infrastructure.
4. Describe how community detection (Louvain, Leiden, label propagation) exposes rings, mule herds, and botnets, and how to evaluate communities without ground truth.
5. Apply link-analysis heuristics (common neighbors, Jaccard, Adamic–Adar, preferential attachment) to predict hidden relationships, and state the limits of guilt-by-association reasoning.
6. Engineer graph features for tabular models while obeying the point-in-time rules that prevent label leakage.
7. Explain how node embeddings and GNNs learn from structure — message passing, GraphSAGE's inductive learning — and the characteristic GNN failure modes on fraud graphs.
8. Recognize the structural signatures of mule rings, synthetic identity farms, ATO clusters, botnets, and lateral movement, and match each to a detection method.
9. Choose tooling at the right scale — from NetworkX to graph databases, distributed frameworks, and streaming systems — and articulate the ethical limits of graph-based decisions.


**Companion code:** `code/chapter3_examples.py` in this repository contains a runnable Python example for every topic in this chapter (§3.1–§3.11), using only the lab requirements (`networkx`, `pandas`, `numpy`, `scikit-learn`) plus the standard library. Each section below shows its example and the output it actually produces (seed 7). Sections 3.4–3.9 share a synthetic world — 300 legitimate accounts plus a planted 12-mule ring and organizer sharing a device, mirroring Chapter 4's lab at teaching scale — built by the script's `build_world()` helper. Where the chapter discusses production systems (Neo4j, PyTorch Geometric, Spark), the example implements the underlying idea directly so the mechanics stay visible.

```bash
pip install -r code/requirements.txt
python code/chapter3_examples.py
```

---

## 3.1 Graph Fundamentals

### 3.1.1 What a graph is

A **graph** is a mathematical structure $G = (V, E)$ consisting of a set $V$ of **nodes** (also called vertices) and a set $E$ of **edges** (also called links) connecting pairs of nodes. In security and fraud work, nodes represent *entities* — accounts, customers, devices, IP addresses, merchants, domains, hosts — and edges represent *relationships or events* between them: a payment, a login, a shared phone number, a DNS resolution.

A tabular dataset treats each row as independent; a graph treats the *connections* as first-class data. In fraud and security the connections are often where the signal lives, because attackers must coordinate — sharing infrastructure, moving money through chains of accounts, reusing devices — and coordination creates structure.

Edges come in several flavors, and choosing among them is a modeling decision, not a formality:

- An **undirected graph** has edges with no orientation: "account A shares a device with account B" is symmetric.
- A **directed graph** (digraph) gives each edge a source and a target: "A paid B" is not "B paid A." Money flow, authentication flow, and network traffic are inherently directed.
- A **weighted graph** attaches a number to each edge: a payment amount, a login count. Weights distinguish a $5 test transaction from a $50,000 wire.
- A **multigraph** allows multiple edges between the same pair of nodes — essential when A pays B forty times and each payment is a separate event.
- A **bipartite graph** has nodes of two types, with edges only *between* types: accounts on one side, devices on the other. Bipartite structure is the natural model for shared-attribute data (Sections 3.2, 3.9).
- A **heterogeneous graph** (also called a typed or multi-relational graph) has several node types and several edge types: accounts, devices, phones, merchants, joined by *owns*, *uses*, *paid*, *logged in from* relations. Real fraud graphs are heterogeneous; most classical algorithms assume homogeneous graphs, and adapting them is a recurring theme here.
- A **temporal graph** attaches timestamps to edges. An edge is an *event*: it exists at a moment, not forever. Temporal structure is not optional in fraud work — a relationship formed *after* a transaction cannot explain it (Section 3.6).

![Figure 3.1 — The seven graph flavours: (a) undirected, (b) directed, (c) weighted, (d) multigraph, (e) bipartite, (f) heterogeneous, (g) temporal. Node colours denote entity type — account, device, phone, merchant — and recur across panels.](../images/graph-types.png)

*Figure 3.1 — The seven graph flavours. (a) Undirected: "shares a device" is symmetric. (b) Directed: "paid" has a source and a target. (c) Weighted: a $5 test transaction and a $50,000 wire are different edges. (d) Multigraph: each of A's forty payments to B is its own edge. (e) Bipartite: accounts connect only to devices, never to each other. (f) Heterogeneous: typed nodes joined by typed relations — owns, uses, paid, logged in from. (g) Temporal: every edge is a timestamped event. Generated by `code/chapter3_figures.py`.*

### 3.1.2 Representing a graph

Two representations dominate. The **adjacency matrix** $A$ is an $n \times n$ matrix with $A_{ij}$ nonzero when an edge runs from $i$ to $j$ (holding the weight, in a weighted graph). It makes some computations algebraically clean (matrix powers count walks) but costs $O(n^2)$ memory, prohibitive beyond roughly a hundred thousand nodes because real graphs are **sparse**: edges grow roughly linearly with nodes. The **adjacency list** stores each node's neighbors at $O(n + m)$ memory for $m$ edges, and is what practical systems use.

![Figure 3.2 — Representing a graph: the worked-example payments A→B→C→A and D→E as (a) a graph, (b) an adjacency matrix, (c) an adjacency list.](../images/adjacency-matrix-vs-list.png)

*Figure 3.2 — Representing a graph (§3.1.2). (a) The worked-example payments. (b) The adjacency matrix $A_{ij}$: 25 cells hold 4 edges — real graphs are sparse, so most of the $O(n^2)$ memory is zeros. (c) The adjacency list stores only what exists, at $O(n+m)$ memory. Generated by `code/chapter3_figures.py`.*

### 3.1.3 Paths, walks, cycles, and connectivity

A **walk** is a sequence of nodes in which consecutive nodes are joined by an edge; walks may revisit nodes. A **path** is a walk with no repeated nodes. A **cycle** is a walk of length at least three returning to its start without repeating intermediate nodes. These distinctions matter operationally: laundering's *layering* stage constructs long paths to obscure provenance, and round-tripping constructs cycles — comparatively rare in legitimate retail flows, which makes cycle and path statistics diagnostic (Section 3.6).

Two nodes are **connected** if a path joins them (in directed graphs one usually uses *weak* connectivity, ignoring direction, or *strong* connectivity, requiring directed paths both ways). A **connected component** is a maximal set of mutually connected nodes A connected graph with no cycles is a **tree**; a directed graph with no directed cycles is a **directed acyclic graph (DAG)** — the shape of attack trees and provenance chains.

![Figure 3.3 — Paths, walks, cycles, and connectivity: (a) a walk revisiting a node, (b) a path, (c) a cycle, (d) connected components, (e) a tree, (f) a DAG.](../images/paths-walks-cycles.png)

*Figure 3.3 — Paths, walks, cycles, connectivity (§3.1.3). (a) A walk may revisit nodes: A→B→C→B→D passes through B twice (steps 2 and 4). (b) A path repeats nothing — laundering's layering stage builds long ones. (c) A cycle returns to its start: round-tripping. (d) Connected components {A, B, C} and {D, E}: no path joins the two sets. (e) A tree is connected and acyclic. (f) A DAG is directed with no directed cycles — attack trees and provenance chains. Generated by `code/chapter3_figures.py`.*

### 3.1.4 Degree and degree distributions

The **degree** of a node is the number of edges incident to it. In directed graphs we distinguish **in-degree** (edges arriving) and **out-degree** (edges leaving) — for a money mule, the balance between the two is itself a feature. The **degree distribution** $P(k)$ is the probability that a randomly chosen node has degree $k$.

Real-world graphs — payment networks, login graphs, the web, DNS — are almost never like classical random graphs, whose degree distributions are Poisson and concentrated around the mean. Instead they are **heavy-tailed**: most nodes have small degree, and a few **hubs** have enormous degree. When the tail follows a power law, $P(k) \propto k^{-\gamma}$ (typically $2 < \gamma < 3$), the graph is called **scale-free**. One generative story is **preferential attachment** — new nodes attach preferentially to well-connected nodes ("rich get richer"). In fraud data the same shape also arises mundanely: a popular merchant legitimately has millions of counterparties, a NAT gateway thousands of users, a fraud farm's shared device hundreds of accounts.

Consequences: means mislead (the "average degree" describes almost no actual node); hubs dominate algorithms (one payment processor or shared hosting IP can glue unrelated communities together unless down-weighted); and degree is evidence, never proof — a phone used by 40 accounts is a strong fraud signal, while an IP used by 40,000 accounts is a carrier-grade NAT. What a hub *means* depends on entity type.

**Worked example 3.1 (degree and components).** Consider accounts with payments A→B, B→C, C→A, D→E. The cycle A→B→C→A makes {A, B, C} one weakly connected component; {D, E} is another. In-degrees: A = 1, B = 1, C = 1, D = 0, E = 1; out-degrees: A = 1, B = 1, C = 1, D = 1, E = 0. A, B, and C each have total degree 2 — unremarkable — yet their component contains the graph's only directed cycle, a fact no per-account statistic reveals: node-level numbers look normal; the *pattern of connection* is the anomaly.

![Figure 3.4 — Degree and degree distributions: (a) in-degree vs out-degree of a mule, (b) Poisson vs heavy-tailed degree distribution P(k), (c) the same data on log–log axes.](../images/degree-distributions.png)

*Figure 3.4 — Degree and degree distributions (§3.1.4). (a) A mule's in-degree (5 victims paying in) vs out-degree (2 collectors) — the balance is itself a feature. (b) Classical random graphs have Poisson degree distributions concentrated near the mean; preferential attachment (and real payment, login, and web graphs) gives a heavy tail: most nodes small, a few hubs enormous. (c) On log–log axes the power law $P(k) \propto k^{-\gamma}$ is a straight line while the Poisson tail dies fast; the hub reaches degree 100 while the mean (4.0) describes almost no node. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.1

Building the graph, both representations, components/cycles/paths, and a heavy-tailed degree distribution:

```python
import networkx as nx
import numpy as np

print("\n== 3.1 Graph fundamentals ==")
# Worked example 3.1: A->B->C->A cycle plus D->E
G = nx.DiGraph([("A", "B"), ("B", "C"), ("C", "A"), ("D", "E")])
print("weakly connected components:",
      [sorted(c) for c in nx.weakly_connected_components(G)])
print("in-degree :", dict(G.in_degree()))
print("out-degree:", dict(G.out_degree()))
print("directed cycles:", list(nx.simple_cycles(G)))
print("shortest path A->C:", nx.shortest_path(G, "A", "C"))

# Adjacency matrix vs adjacency list (sparse is the point)
A = nx.to_numpy_array(G, nodelist=sorted(G.nodes))
print("adjacency matrix (rows/cols A..E):\n", A.astype(int))
print("adjacency list:", {n: list(G.successors(n)) for n in sorted(G.nodes)})

# Heavy-tailed degree distribution: preferential attachment (Barabasi-Albert)
ba = nx.barabasi_albert_graph(2000, 2, seed=7)
degs = np.array([d for _, d in ba.degree()])
print(f"BA graph: mean degree {degs.mean():.1f}, median {np.median(degs):.0f}, "
      f"max {degs.max()}  <- the mean describes almost no node")
print("top hubs:", sorted(ba.degree(), key=lambda x: -x[1])[:3])
```

Output:

```text
weakly connected components: [['A', 'B', 'C'], ['D', 'E']]
in-degree : {'A': 1, 'B': 1, 'C': 1, 'D': 0, 'E': 1}
out-degree: {'A': 1, 'B': 1, 'C': 1, 'D': 1, 'E': 0}
directed cycles: [['A', 'B', 'C']]
shortest path A->C: ['A', 'B', 'C']
adjacency matrix (rows/cols A..E):
 [[0 1 0 0 0]
 [0 0 1 0 0]
 [1 0 0 0 0]
 [0 0 0 0 1]
 [0 0 0 0 0]]
adjacency list: {'A': ['B'], 'B': ['C'], 'C': ['A'], 'D': ['E'], 'E': []}
BA graph: mean degree 4.0, median 2, max 93  <- the mean describes almost no node
top hubs: [(1, 93), (5, 83), (3, 57)]
```

The adjacency matrix is built directly from the directed edges shown in the adjacency list:

```python
adjacency_list = {
    'A': ['B'],  # edge A -> B
    'B': ['C'],  # edge B -> C
    'C': ['A'],  # edge C -> A
    'D': ['E'],  # edge D -> E
    'E': []      # no outgoing edges
}
```

**1. Define the row and column order.** The rows represent the source node ("from") and the columns represent the destination node ("to"), both ordered `['A', 'B', 'C', 'D', 'E']` (indices 0 to 4). For every pair of nodes $(i, j)$: place a 1 at `matrix[i][j]` if there is a directed edge from node $i$ to node $j$; place a 0 otherwise.

**2. Fill it row by row.**

| From \ To | A (0) | B (1) | C (2) | D (3) | E (4) | Outgoing edge(s) |
|---|---|---|---|---|---|---|
| **A (0)** | 0 | 1 | 0 | 0 | 0 | A -> B |
| **B (1)** | 0 | 0 | 1 | 0 | 0 | B -> C |
| **C (2)** | 1 | 0 | 0 | 0 | 0 | C -> A |
| **D (3)** | 0 | 0 | 0 | 0 | 1 | D -> E |
| **E (4)** | 0 | 0 | 0 | 0 | 0 | (none) |

### Tools — graph fundamentals

| Tool | What it is for |
|---|---|
| **NetworkX** (Python) | Default teaching/prototyping library: construction, components, paths, centrality, communities. Pure Python; comfortable to roughly $10^5$–$10^6$ edges. |
| **igraph** (Python/R/C) | Far faster classical algorithms (C core); the next step when NetworkX slows down. |
| **SNAP** (Stanford) | Large-scale network analysis (C++/Python); strong on huge static graphs. |
| **Graphviz / DOT** | Layout and rendering of small graphs for reports and case files. |

---

## 3.2 Designing a Fraud or Security Graph

Algorithms are interchangeable; graph design is not. The same raw data can yield a graph in which a fraud ring is a visible dense cluster — or one in which it is smeared invisibly across the data.

### 3.2.1 Choosing node and edge types

Start from the questions the graph must answer, then inventory the entity types in your data. For payments fraud, a typical schema draws on four data families:

- **Payments data.** Accounts and cards as nodes; transactions as directed, weighted, timestamped edges — the money-flow backbone.
- **Identity data.** Customers, applications, national IDs, emails, phone numbers, addresses. Edges: *applied with*, *shares phone with*.
- **Device data.** Device fingerprints, cookies, IP addresses. Edges: *logged in from*, *transacted from*. Devices are the classic shared infrastructure of fraud farms — and of families and offices.
- **Login and session data.** Authentication events joining users, devices, IPs, and hosts.

Two design principles recur. First, **prefer bipartite or heterogeneous representations over projections**. Collapsing "accounts that share a device" into direct account–account edges (a **projection** of the bipartite account–device graph) destroys information — you can no longer tell whether two accounts are linked by one device or five, and one popular device manufactures a clique among all its accounts. Keep the device as a node. Second, **make edges carry their evidence**: timestamps, amounts, counts, the observing system. An edge that cannot say when it was observed cannot serve a point-in-time-correct model.

### 3.2.2 Entity resolution is graph construction

Real data does not arrive with clean entity keys: the same person appears as "J. Smith," "John Smith," and "jsmith88"; the same device presents rotating fingerprints. **Entity resolution** — deciding which records refer to the same entity — is therefore not preprocessing before graph construction; it *is* graph construction. Every missed merge splits one entity's activity across two nodes, diluting its degree and hiding its patterns; every false merge fuses two entities into a hub that looks like a fraud aggregator.

Treat resolution as probabilistic and reversible: store match scores, keep source records addressable, and, where stakes justify it, run detection under both conservative and aggressive resolutions to see which conclusions are stable. Attackers exploit the reverse — **identity fragmentation**, splitting activity across near-duplicate identities.

### 3.2.3 Time semantics

In a temporal graph, an edge is an event with a timestamp, and most analytic questions are implicitly time-bounded: "which accounts were connected to this device *in the 30 days before* the disputed transaction?" Three rules follow (Section 3.6): features computed **as of** the decision time, using only earlier edges; labels used only once actually knowable (a chargeback confirmed on day 90 is not a label on day 1); time-respecting train/test splits. A subtler point is **windows**: a device shared yesterday and one shared three years ago are different evidence, so production graphs materialize features over several windows (1 hour, 24 hours, 30 days).

### 3.2.4 Storage models

Where the graph lives determines what questions are cheap:

- **Adjacency in a relational database.** An edge table `(src, dst, ts, weight, type)` answers 1-hop queries with an index and 2-hop queries with a self-join — often sufficient for feature engineering at moderate scale. Multi-hop traversals degrade quickly.
- **Property-graph databases** (Neo4j, TigerGraph, Amazon Neptune) store nodes and edges as first-class objects, optimized for traversal (Section 3.10).
- **In-memory / library representations** for batch analytics: load an edge list into NetworkX, igraph, or a distributed framework, compute, and write features back to a feature store. Most production pipelines look like this.

![Figure 3.5 — Designing the graph: (a) a heterogeneous schema with typed nodes and edges, (b) the projection trap turning a bipartite star into a clique, (c) entity resolution merging records by match score.](../images/graph-design-projection-trap.png)

*Figure 3.5 — Designing the graph (§3.2). (a) A heterogeneous schema: keep the device as a node, with typed relations (logged in from, owns, paid). (b) The projection trap: 8 accounts sharing one device are 8 bipartite edges but 28 projected account–account edges; at 50 accounts it is 50 edges manufactured into a 1,225-edge clique. (c) Entity resolution: "J. Smith" and "John Smith" merge at match score 0.70, Jane Smith does not — a missed merge splits one entity, a false merge fuses a fake hub. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.2

A typed heterogeneous schema with the device kept as a node, the projection trap measured, miniature entity resolution, as-of time filtering, and 2-hop queries over an edge table:

```python
import sqlite3
from collections import Counter

import networkx as nx
import pandas as pd

print("\n== 3.2 Designing a fraud graph ==")
# Heterogeneous graph: typed nodes, typed timestamped edges.
# Keep the device as a node - do NOT project to account-account edges.
G = nx.MultiDiGraph()
accounts = [f"acct{i}" for i in range(6)]
for a in accounts:
    G.add_node(a, type="account")
G.add_node("dev-1", type="device")          # shared by 3 accounts
G.add_node("dev-2", type="device")
G.add_node("phone-1", type="phone")
for a in accounts[:3]:
    G.add_edge(a, "dev-1", type="logged_in_from", ts="2026-12-01")
G.add_edge("acct3", "dev-2", type="logged_in_from", ts="2026-12-01")
G.add_edge("acct0", "phone-1", type="owns", ts="2026-11-15")
G.add_edge("acct1", "acct4", type="paid", amount=4500, ts="2026-12-02")
print("node types:", Counter(d["type"] for _, d in G.nodes(data=True)))
print("accounts on dev-1:", [u for u, v, d in G.edges(data=True)
                              if v == "dev-1" and d["type"] == "logged_in_from"])

# The projection trap: one device with 50 accounts becomes a 50-clique
B = nx.Graph()
B.add_edges_from([(f"a{i}", "popular-device") for i in range(50)])
proj = nx.bipartite.projected_graph(B, [f"a{i}" for i in range(50)])
print(f"bipartite edges: {B.number_of_edges()}  ->  projected account-account "
      f"edges: {proj.number_of_edges()} (a manufactured clique)")

# Entity resolution, miniature: block on a key, score pairs, merge above
# a threshold - and keep the score, because merges must be reversible.
records = pd.DataFrame([
    {"id": 1, "full_name": "J. Smith",  "phone": "555-0101", "email": "jsmith88@mail.com"},
    {"id": 2, "full_name": "John Smith", "phone": "555-0101", "email": "john.s@mail.com"},
    {"id": 3, "full_name": "Jane Smith", "phone": "555-0199", "email": "jane@mail.com"},
])
for i, r1 in records.iterrows():
    for _, r2 in records.iloc[i + 1:].iterrows():
        score = (0.5 * (r1.phone == r2.phone)
                 + 0.3 * (r1.email.split("@")[0][:4] == r2.email.split("@")[0][:4])
                 + 0.2 * (r1.full_name.split()[-1] == r2.full_name.split()[-1]))
        print(f"match score {r1.id}-{r2.id}: {score:.2f}",
              "-> merge candidate" if score >= 0.7 else "")

# Time semantics: features as of a decision time use only earlier edges
edges = pd.DataFrame([
    ("acct1", "acct4", "2026-12-02"), ("acct4", "acct5", "2026-12-05"),
    ("acct5", "acct1", "2026-12-20"),   # after the decision - must not count
], columns=["src", "dst", "ts"])
asof = edges[edges.ts <= "2026-12-10"]
print("edges visible as of 2026-12-10:", len(asof), "of", len(edges))

# Storage model: edge table in SQL, 2-hop query with a self-join
con = sqlite3.connect(":memory:")
edges.to_sql("edges", con, index=False)
two_hop = pd.read_sql(
    "SELECT e1.dst AS hop1, e2.dst AS hop2 FROM edges e1 "
    "JOIN edges e2 ON e1.dst = e2.src WHERE e1.src = 'acct1'", con)
print("2-hop from acct1 via SQL self-join:\n", two_hop.to_string(index=False))
```

Output:

```text
node types: Counter({'account': 6, 'device': 2, 'phone': 1})
accounts on dev-1: ['acct0', 'acct1', 'acct2']
bipartite edges: 50  ->  projected account-account edges: 1225 (a manufactured clique)
match score 1-2: 0.70 -> merge candidate
match score 1-3: 0.20 
match score 2-3: 0.20 
edges visible as of 2026-12-10: 2 of 3
2-hop from acct1 via SQL self-join:
  hop1  hop2
acct4 acct5
```

This snippet walks through five core design principles for a fraud-detection graph — showing both how to model entities/relationships and the traps that cause false positives, leakage, or unmaintainable merges.

**1. Heterogeneous MultiDiGraph (keep entities as nodes).** *What it builds:* a directed multigraph (`nx.MultiDiGraph`) with typed nodes (account, device, phone) and typed, timestamped edges (`logged_in_from`, `owns`, `paid`). Because it is a multigraph, two nodes can have more than one edge between them (e.g., repeated payments or logins over time). *Why it matters:* keeping `dev-1` as a node preserves degree and fan-out semantics (3 accounts share `dev-1`, 1 account uses `dev-2`), whereas collapsing everything into account-to-account edges loses how accounts are connected.

**2. The bipartite projection trap.** *What happens:* projecting a bipartite graph of $n$ accounts connected to a single popular device into an account-account graph creates a complete clique of $\binom{n}{2} = \frac{n(n-1)}{2}$ edges. For $n = 50$, 50 bipartite edges explode into 1,225 synthetic edges. *Why it matters in fraud:* shared infrastructure like carrier NAT gateways, corporate VPNs, kiosks, or public Wi-Fi routers naturally attaches to many accounts. Projecting them turns normal hub traffic into fake "fraud rings" and wrecks community detection, centrality, and GNN message passing.

**3. Reversible entity resolution (score and threshold, don't blindly merge).** *How the toy scorer works:* for each unique pair $(r_1, r_2)$, it sums weighted signals: 0.5 for exact phone match, 0.3 for matching first 4 chars of the email local part, 0.2 for matching last name. Pair 1-2 scores 0.70 (0.5 + 0.2, since `jsmi` $\neq$ `john`), crossing a 0.7 merge-candidate threshold; pairs 1-3 and 2-3 score 0.20 (last name only). *Why it matters:* hard-merging records destroys provenance. Storing match scores/evidence lets analysts audit false links, tune thresholds, and split clusters later without rebuilding history.

**4. Point-in-time ("as-of") time semantics.** *What it does:* filters edges to `ts <= "2026-12-10"`, keeping 2 of 3 edges and dropping `acct5 -> acct1` (2026-12-20). *Why it matters:* graph features computed from future edges leak post-decision behavior (such as mule cash-out or chargeback rings) into training labels. In production, use strict causal windows (< or <= depending on whether same-event attributes are allowed, with deterministic tie-breaking on identical timestamps).

**5. Relational storage and multi-hop SQL self-joins.** *What it does:* loads the edge table into an in-memory SQLite database and runs a self-join (`e1.dst = e2.src`) starting from `acct1` to find hop1 = `acct4` and hop2 = `acct5`. *Why it matters:* for shallow, bounded traversals (1–3 hops) on partitioned tables, SQL/columnar joins are often simpler to govern and audit than a separate graph store. The trade-off is query complexity and cost growth as hop depth rises or cycles/fan-out expand — where recursive CTEs, precomputed aggregates, or a dedicated graph engine become necessary.

### Tools — graph design and storage

| Tool | What it is for |
|---|---|
| **PostgreSQL** (edge tables + recursive CTEs) | Adjacency storage and 1–2 hop feature queries in the SQL ecosystem. |
| **Neo4j / Cypher** | Native property-graph storage and pattern-matching queries; the common choice for investigator-facing graphs. |
| **Splink** (Python) | Probabilistic record linkage / entity resolution at scale (Fellegi–Sunter models). |
| **Zingg / dedupe** | Open-source entity resolution for identity graphs from messy records. |

---

## 3.3 Centrality: Who Matters in the Graph

**Centrality** measures assign each node a score capturing its structural importance. There is no single "true" centrality — each measure encodes a different notion of importance, and choosing one is choosing a question.

### 3.3.1 Degree centrality

**Degree centrality** is simply the node's degree (often normalized by $n-1$): "who is directly connected to the most others?" In fraud graphs, high in-degree identifies **collectors** (accounts receiving from many sources — mule aggregators, proceeds concentrators), high out-degree **distributors**. In identity graphs, high degree on an *attribute* node (a phone, an address) is the shared-attribute signal itself.

### 3.3.2 Closeness centrality

**Closeness centrality** is the reciprocal of the sum of shortest-path distances from a node to all others: nodes that can *reach* everyone quickly score high. It needs the harmonic variant on disconnected graphs, and is rarely most informative on payment graphs.

### 3.3.3 Betweenness centrality

**Betweenness centrality** counts how often a node lies on shortest paths between other pairs of nodes: it measures *brokerage*. A high-betweenness node is a bridge — remove it and the graph fragments. In laundering networks, such accounts are the intermediaries connecting otherwise separate clusters; disrupting them has outsized effect. In enterprise security, a workstation or service account with high betweenness in the authentication graph is a lateral-movement pivot and a hardening priority. Betweenness is expensive ($O(nm)$ with Brandes' algorithm), but it is the most "investigative" measure.

### 3.3.4 Eigenvector centrality and PageRank

**Eigenvector centrality** scores a node by the scores of its neighbors: a node is important if connected to important nodes. Formally it is the leading eigenvector of the adjacency matrix, $Ax = \lambda x$, so $x_i \propto \sum_j A_{ij} x_j$. The idea is right for risk ("connected to risky entities") but the raw version misbehaves on directed graphs — nodes with no in-edges get zero, and score pools in closed subgraphs.


**PageRank** fixes this with a behavioral model. Imagine a **random surfer** who follows a random out-edge from the current node with probability $d$ (the **damping factor**, conventionally 0.85) and, with probability $1 - d$, teleports to a uniformly random node. A node's PageRank is the long-run fraction of time the surfer spends there:

$$PR(u) = \frac{1-d}{n} + d \sum_{v \to u} \frac{PR(v)}{\text{outdeg}(v)}$$

The fraud interpretation is direct: score flows along transaction edges, so accounts downstream of many active accounts accumulate it — and with the teleport distribution (**personalization vector**) concentrated on *known fraud* instead of uniform, PageRank becomes a principled guilt-by-association engine: risk diffuses from confirmed bad nodes, decaying with distance (Section 3.5).

**Worked example 3.2 (one PageRank step).** Take the cycle A→B, B→C, C→A and add D→A. Start uniform: every node has score 0.25, and every out-degree is 1, so each node passes its full score to its single target. With $d = 0.85$ and $n = 4$, the teleport term is $0.15/4 = 0.0375$. After one iteration: A receives from C and D: $0.0375 + 0.85 \times (0.25 + 0.25) = 0.4625$; B receives from A: $0.0375 + 0.85 \times 0.25 = 0.25$; C likewise gets $0.25$; a node receiving from nobody gets only $0.0375$. A, fed by two sources, already dominates — and *who* points to you matters, not just how many. Iterating to convergence sharpens the ranking.

### 3.3.5 Katz centrality

**Katz centrality** counts all walks into a node, weighting walks of length $k$ by $\alpha^k$: $x = \alpha A x + \beta \mathbf{1}$. It sits between degree (length-1 walks only) and eigenvector centrality (the limiting case), and suits risk diffusion because the analyst controls the horizon: small $\alpha$ keeps influence local; larger $\alpha$ lets it travel along laundering chains.

![Figure 3.6 — Centrality: one laundering network (victims → mules → broker → collector) drawn four times with node size proportional to (a) degree, (b) closeness, (c) betweenness, (d) PageRank.](../images/centrality.png)

*Figure 3.6 — Centrality: who matters (§3.3). The same laundering network four ways, node size ∝ score, the top node in red. (a) Degree crowns M1, the collector of four victims. (b) Closeness crowns the BROKER, who reaches everyone fastest. (c) Betweenness also crowns the BROKER — remove it and the graph fragments; it is the bridge. (d) PageRank pools downstream of important neighbours, again favouring the BROKER, with score accumulating toward the collector and the side chain. Each measure answers a different question. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.3

Every measure in this section on one small laundering network, Worked Example 3.2 verified, and personalized PageRank as risk diffusion from a confirmed collector:

```python
import networkx as nx

print("\n== 3.3 Centrality ==")
# A laundering-flavoured network: victims -> mules -> broker -> collector,
# plus a side cluster only reachable through the broker.
G = nx.DiGraph()
for v in ["V1", "V2", "V3", "V4"]:
    G.add_edge(v, "M1")
G.add_edges_from([("M1", "BROKER"), ("M2", "BROKER"), ("V5", "M2"),
                  ("BROKER", "COLLECTOR"), ("BROKER", "S1"),
                  ("S1", "S2"), ("S2", "S3")])
print("in-degree (collectors):",
      sorted(G.in_degree(), key=lambda x: -x[1])[:3])
print("betweenness (brokers) :",
      [(n, round(s, 3)) for n, s in
       sorted(nx.betweenness_centrality(G).items(), key=lambda x: -x[1])[:3]])
print("closeness (reach)     :",
      [(n, round(s, 3)) for n, s in
       sorted(nx.closeness_centrality(G).items(), key=lambda x: -x[1])[:3]])
print("PageRank              :",
      [(n, round(s, 3)) for n, s in
       sorted(nx.pagerank(G, alpha=0.85).items(), key=lambda x: -x[1])[:3]])
print("Katz                  :",
      [(n, round(s, 3)) for n, s in
       sorted(nx.katz_centrality(G, alpha=0.1).items(), key=lambda x: -x[1])[:3]])

# Worked example 3.2 verified: cycle A->B->C->A plus D->A, one iteration
H = nx.DiGraph([("A", "B"), ("B", "C"), ("C", "A"), ("D", "A")])
print("worked example 3.2, PageRank converged:",
      {n: round(s, 3) for n, s in nx.pagerank(H, alpha=0.85).items()})

# Personalized PageRank: teleport only to known fraud -> risk diffusion
# Reverse the edges: risk flows from the confirmed collector back to
# the accounts that fed it (on the forward graph it would pool in the sink)
risk = nx.pagerank(G.reverse(), alpha=0.85,
                   personalization={"COLLECTOR": 1.0})
print("personalized PR seeded at COLLECTOR (guilt by association):",
      [(n, round(s, 3)) for n, s in sorted(risk.items(), key=lambda x: -x[1])[:4]])
```

Output:

```text
in-degree (collectors): [('M1', 4), ('BROKER', 2), ('M2', 1)]
betweenness (brokers) : [('BROKER', 0.255), ('M1', 0.182), ('S1', 0.145)]
closeness (reach)     : [('BROKER', 0.371), ('M1', 0.364), ('COLLECTOR', 0.291)]
PageRank              : [('BROKER', 0.188), ('S3', 0.134), ('M1', 0.131)]
Katz                  : [('M1', 0.365), ('BROKER', 0.326), ('COLLECTOR', 0.293)]
worked example 3.2, PageRank converged: {'A': 0.333, 'B': 0.32, 'C': 0.31, 'D': 0.038}
personalized PR seeded at COLLECTOR (guilt by association): [('COLLECTOR', 0.314), ('BROKER', 0.267), ('M1', 0.113), ('M2', 0.113)]
```

### Tools — centrality

| Tool | What it is for |
|---|---|
| **NetworkX** `centrality` module | Reference implementations of all measures above, Brandes betweenness included. |
| **igraph** | Betweenness and PageRank on graphs too large for NetworkX. |
| **Neo4j Graph Data Science (GDS)** | PageRank, betweenness, and personalized PageRank run natively in the database. |
| **cuGraph** (NVIDIA RAPIDS) | GPU-accelerated centrality and traversal at large scale. |

---

## 3.4 Community Structure

### 3.4.1 Communities and modularity

A **community** is a set of nodes with denser connections among themselves than to the rest of the graph. Fraud is a team sport — rings share infrastructure, mules report to handlers, bots take orders from the same controller — so communities are the natural unit of investigation.

The standard quality function is **modularity** $Q$, comparing the fraction of edges inside communities against the fraction expected if edges were rewired randomly while preserving degrees:

$$Q = \frac{1}{2m} \sum_{ij} \left[ A_{ij} - \frac{k_i k_j}{2m} \right] \delta(c_i, c_j)$$

$Q$ near 0 means the partition is no better than chance; 0.3–0.7 indicates substantial structure. Modularity has a known **resolution limit**: it can merge small, real communities into larger ones — a problem when the target is a 10-account ring inside a million-account graph.

### 3.4.2 Algorithms

- **Louvain** greedily moves nodes between communities to increase modularity, then aggregates communities into super-nodes and repeats. Fast, widely implemented, the default first pass.
- **Leiden** adds a refinement phase guaranteeing internally connected communities (Louvain can return disconnected ones) and generally finds better partitions at similar speed. Prefer it when available.
- **Label propagation** is nearly linear-time: each node iteratively adopts the most common label among its neighbors until stability. Less accurate, but scales to enormous graphs.
- **Overlapping communities** acknowledge that an account can belong to several groups — a mule may serve two rings. Methods range from clique percolation to mixed-membership models; in practice, analysts often run detection on separate edge-type subgraphs (money flow vs. shared devices) and intersect results.

### 3.4.3 Evaluating communities without ground truth

Usually nobody hands you the true partition. Evaluate by triangulation: (1) *internal quality* — modularity, conductance, density versus a degree-preserving null model; (2) *stability* — do the same communities recur under bootstrap resampling of edges, across time windows, and across algorithms (Louvain vs. Leiden vs. label propagation)? (3) *investigative yield* — what fraction of surfaced communities, when worked, confirm as fraud?

![Figure 3.7 — Community structure: (a) three coloured communities, dense inside with few dashed edges between, (b) modularity as the excess of within-community edges over chance.](../images/communities-modularity.png)

*Figure 3.7 — Community structure (§3.4). (a) Communities are dense inside and sparse between — two rings and a household cluster joined by only a few bridge edges (dashed). (b) Modularity $Q$ compares the fraction of edges inside communities against the fraction expected if edges were rewired at random preserving degrees; the excess is $Q$, and 0.3–0.7 indicates substantial structure. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.4

Louvain and label propagation on a shared-attribute graph with a planted ring, modularity, and the bootstrap-stability evaluation of §3.4.3:

```python
import sys

import networkx as nx
import numpy as np

sys.path.insert(0, "code")  # run from the repo root: companion script lives in code/
from chapter3_examples import build_world

print("\n== 3.4 Community structure ==")
G, legit, ring, device_of = build_world()
# Community detection on the shared-device bipartite graph, projected
# only for this algorithm - with the 3.2 caveat in mind.
r = np.random.default_rng(11)
B = nx.Graph()
B.add_edges_from([(a, d) for a, d in device_of.items()])
for a in legit:      # legit accounts share phones/emails at family scale
    B.add_edge(a, f"phone-{r.integers(0, 120)}")
    B.add_edge(a, f"email-{r.integers(0, 150)}")
for m in ring:       # the ring shares infrastructure across all three
    B.add_edge(m, "phone-SHARED")
    B.add_edge(m, f"email-{r.integers(0, 150)}")
B.add_edge("ORG", "phone-SHARED")
accounts = legit + ring + ["ORG"]
proj = nx.bipartite.projected_graph(B, accounts)

louvain = nx.community.louvain_communities(proj, seed=7)
print(f"Louvain: {len(louvain)} communities, "
      f"modularity Q = {nx.community.modularity(proj, louvain):.3f}")
ring_set = set(ring) | {"ORG"}
best = max(louvain, key=lambda c: len(c & ring_set))
print(f"community containing the ring: {len(best)} accounts, "
      f"{len(best & ring_set)} of {len(ring_set)} ring members inside")

lp = list(nx.community.label_propagation_communities(proj))
print(f"label propagation: {len(lp)} communities, "
      f"Q = {nx.community.modularity(proj, lp):.3f}")

# Stability check (3.4.3): bootstrap-resample edges, does the ring
# community recur? Report mean ring co-membership across resamples.
proj_edges = list(proj.edges())
scores = []
for trial in range(10):
    r = np.random.default_rng(trial)
    sample = [proj_edges[i] for i in r.integers(0, len(proj_edges), len(proj_edges))]
    H = nx.Graph(sample)
    comms = nx.community.louvain_communities(H, seed=trial)
    together = sum(1 for c in comms for x in c & ring_set for y in c & ring_set if x < y)
    scores.append(together / (len(ring_set) * (len(ring_set) - 1) / 2))
print(f"ring co-membership across 10 bootstrap resamples: "
      f"mean {np.mean(scores):.2f} (1.0 = perfectly stable)")
```

Output:

```text
Louvain: 16 communities, modularity Q = 0.640
community containing the ring: 19 accounts, 13 of 13 ring members inside
label propagation: 48 communities, Q = 0.573
ring co-membership across 10 bootstrap resamples: mean 1.00 (1.0 = perfectly stable)
```

### Tools — community detection

| Tool | What it is for |
|---|---|
| **python-louvain / igraph `community_multilevel`** | Louvain in a few lines for prototyping. |
| **leidenalg** (with igraph) | The Leiden algorithm; the quality default. |
| **Neo4j GDS** | Louvain, Leiden, and label propagation at database scale. |
| **GraphFrames** (Spark) | Label propagation and components over very large edge lists. |

---

## 3.5 Link Analysis and Link Prediction

### 3.5.1 Scoring unconnected pairs

**Link prediction** asks: given the current graph, which *non-edges* are most likely to be real relationships — observed or not? The classical heuristics score a pair $(u, v)$ by the overlap of their neighborhoods $\Gamma(u), \Gamma(v)$:

- **Common neighbors:** $|\Gamma(u) \cap \Gamma(v)|$ — the raw count of shared contacts.
- **Jaccard coefficient:** $|\Gamma(u) \cap \Gamma(v)| \,/\, |\Gamma(u) \cup \Gamma(v)|$ — the count normalized by total neighborhood size.
- **Adamic–Adar:** $\sum_{w \in \Gamma(u) \cap \Gamma(v)} 1 / \log |\Gamma(w)|$ — shared neighbors count more when *rare*. Sharing a device of degree 3 contributes $1/\log 3 \approx 0.91$; sharing a merchant of degree 10,000 contributes $1/\log 10000 \approx 0.11$. Rare shared neighbors are worth many times the evidence of popular ones — why degree-weighted measures are standard in entity linkage.
- **Preferential attachment:** $|\Gamma(u)| \cdot |\Gamma(v)|$ — high-degree nodes are likely to connect to everything; a useful baseline, and a warning that naive heuristics mostly rediscover hubs.


### 3.5.2 Uses and limits

Link prediction supports **undisclosed-link discovery** (sanctions and PEP screening, where a hidden relationship to a listed party is itself the violation), **entity resolution** (high-scoring pairs are merge candidates), and **ring expansion** (given two confirmed members, who else belongs?). Every predicted link is a hypothesis, not a fact.

### 3.5.3 Guilt by association — and its limits

Much of graph-based fraud detection is **guilt by association**: risk propagates from known-bad nodes to their neighbors. Used with discipline it is legitimate and effective — mules really do cluster around handlers. Used carelessly it produces systematic false positives: the mule's landlord, the fraudster's sibling, every customer of a compromised merchant, every user of a shared IP in housing where connections are shared out of economic necessity. The controls are evidentiary: require *multiple independent* connection types (money flow **and** shared device, not either alone), weight edges by rarity (Adamic–Adar thinking), decay association with distance, and route graph-derived risk into human review at far lower thresholds than you would act on it automatically. The operational rule: **association prioritizes investigation; it must not, by itself, punish** (Section 3.11 returns to the ethics).

![Figure 3.8 — Link prediction: (a) two accounts sharing a rare device of degree 3, (b) two accounts sharing a giant merchant of degree 10,000, each with a dashed predicted link and its Adamic–Adar score.](../images/link-prediction-adamic-adar.png)

*Figure 3.8 — Link prediction (§3.5). Both pairs share exactly one neighbour, so common-neighbour counts tie — but the evidence does not. (a) Sharing a rare device (degree 3) scores Adamic–Adar $1/\log 3 \approx 0.91$: a strong predicted link. (b) Sharing a giant merchant (degree 10,000) scores $1/\log 10000 \approx 0.11$: weak evidence, because everyone shops there. Rare shared neighbours are worth many times popular ones. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.5

The four heuristics priced against each other — Adamic–Adar is the only one that distinguishes a rare shared device from a giant merchant — then ring expansion from a confirmed mule:

```python
import sys

import networkx as nx

sys.path.insert(0, "code")  # run from the repo root: companion script lives in code/
from chapter3_examples import build_world

print("\n== 3.5 Link analysis ==")
# Two accounts sharing a rare device (degree 3) vs two sharing a
# giant merchant (degree 10,000): Adamic-Adar prices the difference.
G = nx.Graph()
G.add_edges_from([("acctA", "dev-rare"), ("acctB", "dev-rare"),
                  ("acctC", "dev-rare")])
G.add_edges_from([("acctX", "megamerchant"), ("acctY", "megamerchant")])
G.add_edges_from([(f"customer{i}", "megamerchant") for i in range(9998)])
pairs = [("acctA", "acctB"), ("acctX", "acctY")]
for name, fn in [("common neighbors", nx.common_neighbors),
                 ("Jaccard", lambda g, p: nx.jaccard_coefficient(g, p)),
                 ("Adamic-Adar", lambda g, p: nx.adamic_adar_index(g, p)),
                 ("preferential attachment",
                  lambda g, p: nx.preferential_attachment(g, p))]:
    if name == "common neighbors":
        vals = [len(list(fn(G, u, v))) for u, v in pairs]
    else:
        vals = [round(s, 4) for _, _, s in fn(G, pairs)]
    print(f"{name:26s} rare-device pair vs megamerchant pair: {vals}")

# Ring expansion: score non-edges from a confirmed member, rank leads
G2, legit, ring, device_of = build_world()
B = nx.Graph()
B.add_edges_from([(a, d) for a, d in device_of.items()])
seed_node = ring[0]
candidates = [(seed_node, a) for a in legit + ring + ["ORG"]
              if a != seed_node and not B.has_edge(seed_node, a)]
ranked = sorted(nx.adamic_adar_index(B, candidates), key=lambda t: -t[2])[:5]
print("top Adamic-Adar leads from confirmed mule", seed_node,
      ":", [(v, round(s, 2)) for _, v, s in ranked])
```

Output:

```text
common neighbors           rare-device pair vs megamerchant pair: [1, 1]
Jaccard                    rare-device pair vs megamerchant pair: [1.0, 1.0]
Adamic-Adar                rare-device pair vs megamerchant pair: [0.9102, 0.1086]
preferential attachment    rare-device pair vs megamerchant pair: [1, 1]
top Adamic-Adar leads from confirmed mule M00 : [('M01', 0.42), ('M03', 0.42), ('M04', 0.42), ('M05', 0.42), ('M07', 0.42)]
```

### Tools — link analysis

| Tool | What it is for |
|---|---|
| **NetworkX** `link_prediction` module | Common neighbors, Jaccard, Adamic–Adar, preferential attachment out of the box. |
| **Neo4j GDS** link prediction | Adamic–Adar / common-neighbors scoring and ML link-prediction pipelines at scale. |
| **Splink** | Turns pairwise linkage scores into calibrated entity-resolution decisions. |

---

## 3.6 Graph Features for Machine Learning

Most production fraud systems are not GNNs. They are gradient-boosted trees whose feature set has been *extended with graph features* — done right, the highest-ROI upgrade to a tabular fraud model; done carelessly, a source of label leakage and validation scores that evaporate in production.

### 3.6.1 A taxonomy of graph features

For a target node (an account, at decision time $t$):

- **Structural features.** In/out degree (over several windows), weighted degree (amount in/out), reciprocity (fraction of counterparties who also send back), **clustering coefficient** — the fraction of a node's neighbors connected to each other — and component size.
- **Neighborhood aggregations.** Statistics over counterparties: mean/max counterparty degree, mean counterparty account age, fraction new or high-risk, and — most powerful and most dangerous — aggregations of *labels*: the fraction of 1-hop and 2-hop neighbors confirmed fraudulent.
- **Ego-network features.** The **ego network** is the subgraph induced by a node and its neighbors (sometimes to depth 2): its density, triangles through the ego, and how many components the ego's neighbors fall into when the ego is removed (a broker signature — the ego is the only bridge).
- **Motif and cycle features.** Counts of small recurring subgraphs (**motifs**): triangles, 4-cycles, fan-in/fan-out stars, pass-through chains. A near-1.0 out/in amount ratio with short holding time is the classic mule motif; short directed cycles flag layering.
- **Centrality features.** Section 3.3's measures, on the appropriate window and subgraph, used directly as inputs.

In code, this is a few lines of NetworkX per feature, joined back to the feature table; the companion lab chapter develops it in full.

### 3.6.2 Label propagation and belief propagation

**Label propagation** (here as a *scoring* method, distinct from the community algorithm of the same name) seeds confirmed-fraud nodes with risk 1 and confirmed-good nodes with 0, then iteratively sets each node's score to a weighted average of its neighbors', letting risk diffuse outward with decay. **Belief propagation** is the probabilistic generalization, passing messages about the likelihood that each node is fraudulent given its neighbors' states; it has powered large deployed systems (fake-account detection at social-network scale) because it is fast, parallelizable, and naturally expresses "fraud is locally correlated." Both produce *scores*, not verdicts, and both inherit Section 3.5.3's caveats.

### 3.6.3 Point-in-time correctness: the leakage rules

Graph features leak in ways tabular features do not, because a node's feature depends on other nodes' data — including their labels and their *future* behavior. These rules are the difference between a valid model and a fiction.

1. **Compute every feature as of time $t$.** When scoring a transaction at time $t$, the graph may contain only edges with timestamps $\le t$. The counterparty's *later* transactions — including the ones that got them caught — must not influence the features.
2. **Use only labels confirmed before $t$.** "Fraction of neighbors confirmed fraud" may count only neighbors whose fraud was *confirmed* (chargeback posted, case closed) before $t$ — not neighbors whose fraud occurred before $t$ but was discovered after. Discovery date, not event date, is the honest timestamp: it is what a production system could have known.
3. **Split by time, never randomly.** Random splits place a ring's members on both sides; the model learns the ring's signature from training members and "predicts" test members who share their devices and counterparties — leakage through the graph itself. Train on the past, test on the future, rebuild features within each period's window.
4. **Beware transductive shortcuts.** Any pipeline step touching the full dataset — PageRank on the complete graph, embeddings fit on all nodes, global statistics — quietly imports future information. Recompute inside the training window, or document why a step is time-invariant.

A useful audit: pick a test transaction and ask of every feature, "could this number have been computed, exactly as it stands, when the transaction occurred?" If any answer is no, the evaluation is invalid, however good it looks.

![Figure 3.9 — Graph features and leakage: (a) an ego network with triangles through the ego, (b) label propagation diffusing risk outward with decay, (c) a point-in-time timeline with a future edge crossed out.](../images/graph-features-leakage.png)

*Figure 3.9 — Graph features and leakage (§3.6). (a) Ego-network features: degree, clustering (triangles through the ego), motifs, and neighbour-label aggregations. (b) Label propagation seeds confirmed fraud at 1.0 and lets risk diffuse outward, decaying with distance — a score, not a verdict. (c) Point-in-time correctness: at decision time $t$ (Dec 10) the Dec 2 and Dec 5 edges are visible, but the Dec 20 edge is future information; using it is leakage. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.6

The feature taxonomy as code, label-propagation scoring seeded from one confirmed node, and point-in-time reconstruction showing exactly what the full-graph feature leaks:

```python
import sys
from collections import Counter

import networkx as nx
import numpy as np
import pandas as pd

sys.path.insert(0, "code")  # run from the repo root: companion script lives in code/
from chapter3_examples import build_world

print("\n== 3.6 Graph features for ML ==")
G, legit, ring, device_of = build_world()
undirected = G.to_undirected()
device_counts = Counter(device_of.values())
confirmed = {"ORG"}                          # one confirmed fraud node

def features(node):
    nbrs = set(undirected.neighbors(node))
    ego = undirected.subgraph(nbrs | {node})
    return {
        "in_degree": G.in_degree(node),
        "out_degree": G.out_degree(node),
        "clustering": round(nx.clustering(undirected, node), 3),
        "ego_density": round(nx.density(ego), 3),
        "device_sharers": device_counts[device_of[node]] - 1,
        "frac_nbrs_confirmed": round(
            len(nbrs & confirmed) / max(len(nbrs), 1), 3),
        "on_directed_cycle": any(node in c for c in nx.simple_cycles(G)),
    }

print("mule M00 :", features("M00"))
print("legit A000:", features("A000"))

# Label propagation scoring: seed confirmed fraud at 1, diffuse with decay
score = {n: 1.0 if n in confirmed else 0.0 for n in undirected}
for _ in range(20):
    score = {n: (1.0 if n in confirmed else
                 0.85 * np.mean([score[m] for m in undirected.neighbors(n)])
                 if undirected.degree(n) else 0.0)
             for n in undirected}
top = sorted(score.items(), key=lambda kv: -kv[1])[:6]
print("label-propagation risk, top 6:", [(n, round(float(s), 3)) for n, s in top])

# Point-in-time correctness: rebuild the graph as of time t.
# Edges carry timestamps; a feature computed on the full graph leaks.
tx = pd.DataFrame([
    ("A", "M", "2026-12-01"), ("B", "M", "2026-12-02"),
    ("M", "ORG", "2026-12-03"), ("C", "M", "2026-12-25"),  # future edge
], columns=["src", "dst", "ts"])
t = "2026-12-10"
past = nx.DiGraph(tx[tx.ts <= t][["src", "dst"]].values.tolist())
full = nx.DiGraph(tx[["src", "dst"]].values.tolist())
print(f"M in-degree as of {t}: {past.in_degree('M')}  "
      f"(full-graph value {full.in_degree('M')} leaks the future)")
```

Output:

```text
mule M00 : {'in_degree': 2, 'out_degree': 2, 'clustering': 0.333, 'ego_density': 0.6, 'device_sharers': 10, 'frac_nbrs_confirmed': 0.25, 'on_directed_cycle': True}
legit A000: {'in_degree': 0, 'out_degree': 19, 'clustering': 0.023, 'ego_density': 0.121, 'device_sharers': 1, 'frac_nbrs_confirmed': 0.0, 'on_directed_cycle': False}
label-propagation risk, top 6: [('ORG', 1.0), ('M10', 0.382), ('M00', 0.382), ('M02', 0.381), ('M11', 0.379), ('M09', 0.379)]
M in-degree as of 2026-12-10: 2  (full-graph value 3 leaks the future)
```

### Tools — graph feature engineering

| Tool | What it is for |
|---|---|
| **NetworkX / igraph** | Batch computation of structural, ego-network, and centrality features over windowed edge lists. |
| **Feature stores (Feast, Tecton)** | Serving point-in-time-correct features in production; their point-in-time joins exist precisely to enforce Rule 1. |
| **dbt + warehouse SQL** | Windowed aggregations (velocity, counterparty stats) as versioned transformations. |
| **Neo4j GDS** | Centrality/community features computed where the graph lives, written back as node properties. |

---

## 3.7 Node Embeddings

### 3.7.1 From structure to vectors

A **node embedding** maps each node to a low-dimensional dense vector (typically 32–256 dimensions) such that graph proximity becomes vector proximity: nodes close in the graph, or playing similar structural roles, receive similar vectors. Embeddings capture *latent* similarity hand-engineered features miss — two mules sharing no attribute may still embed near each other because their neighborhoods have the same shape.

### 3.7.2 Random-walk methods

**DeepWalk** performs truncated random walks from each node, treats walks as "sentences" and nodes as "words," and trains a word2vec-style model: nodes that co-occur in walks get similar embeddings. **node2vec** refines the walk with two parameters — a return parameter $p$ and an in-out parameter $q$ — biasing walks between breadth-first behavior (staying local, capturing *structural roles*: hub, bridge) and depth-first behavior (wandering far, capturing *community membership*). Fraud work wants both settings: role similarity finds mules by shape, community similarity finds rings by membership.

### 3.7.3 Matrix-factorization approaches

A second family factorizes a node-similarity matrix: the adjacency matrix, its powers (multi-hop proximity), or PMI matrices derived from walk statistics. GraRep, HOPE, and the closed-form view of DeepWalk as implicit factorization belong here. Factorization is deterministic and analyzable; walk-based methods are stochastic but scale more easily. Both are **transductive** — embeddings cover only nodes seen in training, so a new account has none until refit (Section 3.8's inductive methods address this).

### 3.7.4 Using embeddings

Standard uses: as **features** appended to a GBM (often the largest graph-derived lift after label-aggregation features); for **similarity search** (given one confirmed mule, retrieve its nearest embedded accounts as leads — with Section 3.5.3's caveats); and for **clustering and visualization** (project to 2D — rings and farms often appear as visible clumps). Evaluate embeddings by downstream performance on a time-split test, never by reconstruction quality.

![Figure 3.10 — Node embeddings: (a) a numbered random walk traced on a small graph, (b) a 2D embedding scatter where ring members cluster near a confirmed mule.](../images/embeddings-random-walks.png)

*Figure 3.10 — Node embeddings (§3.7). (a) DeepWalk/node2vec perform truncated random walks and treat each walk as a "sentence" — M1, dev, M2, ORG, M3, dev, M1 — so nodes co-occurring in walks receive similar vectors. (b) In embedding space, graph proximity becomes vector proximity: unlabelled ring members cluster around the confirmed mule (star), and its nearest neighbours are investigative leads. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.7

DeepWalk-style random walks factorized via PMI + SVD (the §3.7.3 closed-form view), then similarity search from a confirmed mule:

```python
import sys

import numpy as np
from sklearn.decomposition import TruncatedSVD

sys.path.insert(0, "code")  # run from the repo root: companion script lives in code/
from chapter3_examples import build_world

print("\n== 3.7 Node embeddings ==")
G, legit, ring, device_of = build_world()
U = G.to_undirected()
nodes = sorted(U.nodes)
index = {n: i for i, n in enumerate(nodes)}

# Truncated random walks: nodes co-occurring in walks are "similar".
# (node2vec adds return/in-out bias p, q to these walks.)
r = np.random.default_rng(7)
co = np.zeros((len(nodes), len(nodes)))
for start in nodes:
    for _ in range(10):
        walk, node = [start], start
        for _ in range(20):
            nbrs = list(U.neighbors(node))
            if not nbrs:
                break
            node = nbrs[r.integers(len(nbrs))]
            walk.append(node)
        for i, a in enumerate(walk):
            for b in walk[max(0, i - 3): i + 4]:
                if a != b:
                    co[index[a], index[b]] += 1

# PMI + SVD factorization (the closed-form view of DeepWalk, 3.7.3)
total = co.sum()
with np.errstate(divide="ignore", invalid="ignore"):
    pmi = np.log((co * total) / np.outer(co.sum(1), co.sum(0)))
pmi[~np.isfinite(pmi)] = 0
emb = TruncatedSVD(n_components=32, random_state=7).fit_transform(
    np.maximum(pmi, 0))
emb /= np.linalg.norm(emb, axis=1, keepdims=True) + 1e-9

# Similarity search: nearest embedded accounts to a confirmed mule
sims = emb @ emb[index["M00"]]
nearest = [nodes[i] for i in np.argsort(-sims)[1:9]]
print("nearest embedded neighbours of mule M00:", nearest)
print(f"ring members among them: "
      f"{sum(n.startswith('M') or n == 'ORG' for n in nearest)} of 8")
```

Output:

```text
nearest embedded neighbours of mule M00: ['M01', 'M11', 'M10', 'ORG', 'M02', 'M09', 'M04', 'M03']
ring members among them: 8 of 8
```

### Tools — embeddings

| Tool | What it is for |
|---|---|
| **node2vec (reference implementation / PyTorch Geometric)** | Biased random-walk embeddings with $p, q$ control. |
| **KarateClub** (Python) | Node-embedding and community algorithms (DeepWalk, node2vec, HOPE) with a scikit-learn-style API. |
| **StellarGraph** | Embeddings and GNNs emphasizing heterogeneous graphs. |
| **UMAP** | Reducing embeddings to 2D for visualization and cluster review. |

---

## 3.8 Graph Neural Networks

### 3.8.1 Message passing

A **graph neural network (GNN)** learns node representations by **message passing**: in each layer, every node (1) collects its neighbors' current representations, (2) aggregates them (mean, sum, max, or attention-weighted), and (3) updates its own representation by combining the aggregate with its previous state. After $k$ layers, a node's representation summarizes its $k$-hop neighborhood; a classifier head on the final representations performs node classification (is this account fraudulent?).

### 3.8.2 The main architectures

- **GCN (graph convolutional network)** aggregates neighbors with degree-normalized averaging — a spectral method simplified into a spatial one. Simple, strong baseline; normalization by $\sqrt{d_u d_v}$ stops hubs from dominating.
- **GraphSAGE** samples a fixed number of neighbors per node and learns *aggregator functions* rather than per-node embeddings. It is **inductive**: it can embed a node it has never seen — an account opened this morning — from its features and first transactions. In fraud, where nodes of interest are disproportionately new, inductiveness decides whether a GNN is deployable at all.
- **GAT (graph attention network)** learns attention weights over neighbors, discounting irrelevant counterparties (the giant merchant) and amplifying informative ones (the rare shared counterparty). The weights also offer a first, imperfect step toward explanation.
- **Temporal GNNs** — models such as **TGN (temporal graph network)** maintain a memory state per node, updated as timestamped events arrive, so representations reflect *when* edges occurred, not just that they occurred.

### 3.8.3 Training at scale

Full-graph training does not fit production graphs. The standard machinery: **neighbor sampling** (each layer expands only a sampled subset of neighbors — GraphSAGE's approach), **mini-batching** over target nodes with their sampled subgraphs, and cluster-based batching for very large graphs. Frameworks (PyTorch Geometric, DGL) implement this. Inference has the same shape: scoring one transaction requires fetching its multi-hop neighborhood within the latency budget — an infrastructure commitment, not a modeling detail.


### 3.8.4 Failure modes

- **Over-smoothing.** As layers stack, repeated averaging makes representations converge; beyond 2–3 layers, nodes in the same broad region become indistinguishable. Deep GNNs need residual connections and care; shallow is usually right for fraud.
- **Heterophily.** Many GNNs implicitly assume **homophily** — connected nodes resemble each other. Fraud graphs are often **heterophilic**: a mule's neighbors are mostly *legitimate* victims and merchants; a compromised host connects to ordinary servers. Averaging a fraud node's neighborhood then dilutes exactly the signal sought. Mitigations: separate ego- and neighbor-embeddings, edge-type-aware (heterogeneous) models, or Section 3.6's feature-based methods, which make no homophily assumption.
- **Hub domination and sampling bias.** Neighbor sampling on heavy-tailed graphs over-samples hubs; a merchant appearing in every batch teaches the model merchant-ness, not fraud.
- **Adversarial fragility.** Attackers who know a GNN is deployed can add edges (transact with prestigious counterparties) to launder a node's neighborhood — the graph analogue of adversarial examples, and cheaper to execute.

GNNs earn their complexity when relationships are heterogeneous, temporal, and too patterned for hand features, *and* the organization can operate the serving infrastructure; otherwise Sections 3.6–3.7 deliver most of the value.

![Figure 3.11 — GNN message passing: (a) layer 0 raw features of a target account and its neighbours, (b) layer 1 aggregating the 1-hop neighbourhood, (c) layer 2 reaching the 2-hop neighbourhood.](../images/gnn-message-passing.png)

*Figure 3.11 — GNN message passing (§3.8). (a) Layer 0: every node starts from its raw features. (b) Layer 1: the target aggregates (mean, sum, or attention) its neighbours' vectors, so $M^1$ summarises M plus its 1-hop neighbourhood. (c) Layer 2 reaches the 2-hop neighbourhood; after $k$ layers a representation summarises the $k$-hop neighbourhood — and 2–3 layers is usually enough before over-smoothing. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.8

Message passing and a GCN layer implemented directly in NumPy — heterophily and over-smoothing made visible — plus GraphSAGE's inductive embedding of a just-opened account. Production frameworks (PyTorch Geometric, DGL) automate exactly this arithmetic:

```python
import networkx as nx
import numpy as np

print("\n== 3.8 Graph neural networks ==")
# Tiny graph: mule M fed by victims V1..V3, paying organizer ORG.
# Feature = [amount_in_norm, account_age_norm, is_new_device]
nodes = ["V1", "V2", "V3", "M", "ORG", "SHOP"]
edges = [("V1", "M"), ("V2", "M"), ("V3", "M"), ("M", "ORG"),
         ("V1", "SHOP"), ("V2", "SHOP")]
X = np.array([
    [0.1, 0.9, 0], [0.1, 0.8, 0], [0.2, 0.9, 0],   # victims: old accounts
    [0.9, 0.1, 1],                                   # mule: new, high inflow
    [1.0, 0.2, 1],                                   # organizer
    [0.5, 1.0, 0],                                   # merchant
], dtype=float)

# GCN layer: H' = sigma( D^-1/2 (A + I) D^-1/2 H W )
A = nx.to_numpy_array(nx.Graph(edges), nodelist=nodes)
A_hat = A + np.eye(len(nodes))
d_inv_sqrt = 1.0 / np.sqrt(A_hat.sum(1))
S = A_hat * d_inv_sqrt[:, None] * d_inv_sqrt[None, :]
W = np.eye(3)                                        # identity weights
H1 = np.maximum(S @ X @ W, 0)                        # ReLU
H2 = np.maximum(S @ H1 @ W, 0)
for label, H in [("input", X), ("after 1 layer", H1), ("after 2 layers", H2)]:
    m = H[nodes.index("M")]
    print(f"{label:15s} mule representation: {np.round(m, 2)}")
print("Note heterophily + over-smoothing: averaging with victim "
      "neighbours\nwashes the mule's distinctive [high inflow, new account] "
      "signature toward theirs.")

# GraphSAGE-style inductive step: a brand-new account is embedded from
# its own features + a sampled neighbour mean - no retraining, no
# per-node embedding table (contrast 3.7's transductive embeddings).
new_acct = np.array([0.8, 0.05, 1.0])
sampled_nbrs = X[[nodes.index("V1"), nodes.index("ORG")]]
sage = np.concatenate([new_acct, sampled_nbrs.mean(0)])
print("GraphSAGE embedding of a just-opened account "
      "[self | neighbour mean]:", np.round(sage, 2))
```

Output:

```text
input           mule representation: [0.9 0.1 1. ]
after 1 layer   mule representation: [0.61 0.81 0.52]
after 2 layers  mule representation: [0.72 0.69 0.59]
Note heterophily + over-smoothing: averaging with victim neighbours
washes the mule's distinctive [high inflow, new account] signature toward theirs.
GraphSAGE embedding of a just-opened account [self | neighbour mean]: [0.8  0.05 1.   0.55 0.55 0.5 ]
```

### Tools — GNNs

| Tool | What it is for |
|---|---|
| **PyTorch Geometric (PyG)** | The dominant GNN framework; GCN, GraphSAGE, GAT, TGN and neighbor-sampling loaders. |
| **DGL (Deep Graph Library)** | GNN framework with strong distributed-training support. |
| **Spektral** | GNNs on Keras/TensorFlow. |
| **NVIDIA cuGraph / PyG GPU loaders** | GPU acceleration for sampling and message passing. |

---

## 3.9 Anomaly and Fraud Detection on Graphs

### 3.9.1 Structural anomaly patterns

Graph anomaly detection looks for substructures that violate the graph's normal patterns. Three families cover most practice. **Dense-subgraph detection** searches for node sets with suspiciously many internal edges relative to their size — rings and coordinated bots form near-cliques or dense bipartite cores that legitimate behavior rarely produces; algorithms optimize density or related "suspiciousness" objectives incorporating weights and timestamps. **Sudden structural change** detection watches node or community statistics over time — degree, neighbor turnover, counterparty entropy — for bursts: an account dormant for a year that acquires 200 new counterparties in a day is anomalous whatever the amounts. **Scan statistics** slide a window over time or neighborhoods, testing whether event counts inside exceed expectation — natural for bursts such as mass account creation from one device block.

### 3.9.2 Case patterns

**Money-mule rings.** Structure: fan-in from many victims to mules, pass-through chains, fan-out to collectors; amounts in ≈ amounts out, minimal balance retention, short holding periods. Signature: pass-through motifs, tight transaction communities, devices/phones shared across "unrelated" mules. Detection: motif features + community detection + label propagation from confirmed collectors.

**Synthetic identity farms.** A synthetic identity pairs a real (often a child's or dormant) ID number with fabricated attributes, then nurtures the credit file. The signature is *bipartite*: identities on one side, shared attributes (addresses, phones, emails, authorized-user links to real accounts — **piggybacking**) on the other. Farms appear as dense bipartite cores: twenty identities sharing three addresses and four phones in combinations no family produces. Detection: bipartite community detection and attribute-node degree analysis; entity resolution (Section 3.2.2) is the battleground.

**Account-takeover (ATO) clusters.** After a credential-stuffing run, many accounts suddenly log in from new devices/IPs and change contact attributes or add payees. Signature: a burst of first-ever edges between accounts and a small set of devices, whose account-degree spikes within hours. Detection: edge-novelty features (first-seen account–device pairs), scan statistics over device/IP nodes, velocity features on attribute changes.

**Botnets.** Infected hosts form a community in the host–domain bipartite graph via shared command-and-control (C2) domains. Two evasions are themselves graph problems. **Fast-flux** rotates the IPs a C2 domain resolves to, so the domain node accumulates an abnormally large, churning IP-neighbor set. **Domain generation algorithms (DGAs)** produce thousands of candidate domains daily, few registered; the *query* graph shows many hosts suddenly resolving algorithmically random, mostly nonexistent domains — detectable from the names' lexical structure and shared-failure patterns. Detection: bipartite community detection over DNS graphs; degree/churn features on domain and IP nodes.

**Lateral movement in enterprise networks.** Once inside, an attacker moves host to host using legitimate credentials — each hop a normal-looking authentication. In the **authentication graph** (users and service accounts × hosts, edges timestamped logons), normal behavior is highly regular: users touch a small, stable set of hosts. Lateral movement creates first-ever user–host edges, paths toward high-value servers that shorten over time, and accounts whose host-degree or betweenness (Section 3.3.3) jumps. Detection: edge-novelty scoring, path analysis toward crown-jewel assets, centrality change monitoring. This is among security's highest-value graph applications because per-event detection fails — every logon is legitimate; only the *pattern* is malicious.

![Figure 3.12 — Structural anomaly patterns: (a) a dense bipartite core of identities sharing addresses, phones, and emails, (b) a mule pass-through motif with amounts in approximately equal to amounts out, (c) a burst timeline of new counterparties per day against baseline.](../images/anomaly-patterns.png)

*Figure 3.12 — Structural anomaly patterns (§3.9). (a) A synthetic-identity farm appears as a dense bipartite core: identities sharing addresses, phones, and emails in combinations no family produces. (b) The mule pass-through motif: $9,800 in, $9,700 out, held 3 hours — out/in ≈ 0.99 with minimal retention. (c) A burst: 47 new counterparties in one day against a baseline of about 2, flagged by a scan statistic whatever the amounts. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.9

The case patterns as detectors: shared-attribute cores, mule pass-through ratio, a Poisson scan statistic for bursts, and first-seen-edge novelty for ATO and lateral movement:

```python
import sys
from collections import Counter
from math import exp, factorial

import networkx as nx
import pandas as pd

sys.path.insert(0, "code")  # run from the repo root: companion script lives in code/
from chapter3_examples import build_world

print("\n== 3.9 Anomaly and fraud detection on graphs ==")
G, legit, ring, device_of = build_world()

# Dense subgraph: the shared-device bipartite core. Attribute nodes
# with abnormal degree are the synthetic-identity / farm signature.
counts = Counter(device_of.values())
print("most-shared devices:", counts.most_common(3))
B = nx.Graph()
B.add_edges_from([(a, d) for a, d in device_of.items()])
proj = nx.bipartite.projected_graph(B, legit + ring + ["ORG"])
core = nx.k_core(proj, k=5)
print(f"5-core of shared-device projection: {core.number_of_nodes()} accounts, "
      f"{sum(n.startswith('M') or n == 'ORG' for n in core)} of them ring members")

# Mule pass-through motif: out/in amount ratio ~1, short holding time
tx = pd.DataFrame([
    ("V1", "M", 5000, "2026-12-01 09:00"), ("M", "ORG", 4950, "2026-12-01 11:30"),
    ("A", "SHOP", 80, "2026-12-01 09:00"), ("B", "SHOP", 120, "2026-12-02 10:00"),
], columns=["src", "dst", "amount", "ts"])
tx.ts = pd.to_datetime(tx.ts)
for acct in ["M", "SHOP"]:
    inn = tx[tx.dst == acct].amount.sum()
    out = tx[tx.src == acct].amount.sum()
    print(f"{acct}: in={inn} out={out} out/in={out / inn:.2f}")

# Burst / scan statistic: new counterparties per day vs baseline.
# Poisson tail: P(X >= observed | expected) flags the burst.
def poisson_sf(k, lam):   # sum the tail directly (1 - CDF cancels)
    return sum(exp(-lam) * lam ** i / factorial(i) for i in range(k, k + 60))
print(f"dormant account, baseline 2 new counterparties/day, "
      f"observed 25: p = {poisson_sf(25, 2):.2e}  <- burst")

# First-seen edge novelty (ATO clusters, lateral movement):
# an account-device / user-host pair never seen before is the event.
seen = {("alice", "laptop-1"), ("alice", "phone-1"), ("bob", "laptop-2")}
logins = [("alice", "laptop-1"), ("alice", "vps-9"), ("bob", "laptop-2"),
          ("bob", "dc-server")]          # bob -> domain controller?!
print("first-seen login edges:",
      [e for e in logins if e not in seen])
```

Output:

```text
most-shared devices: [('D-SHARED', 11), ('D138', 5), ('D239', 5)]
5-core of shared-device projection: 11 accounts, 11 of them ring members
M: in=5000 out=4950 out/in=0.99
SHOP: in=200 out=0 out/in=0.00
dormant account, baseline 2 new counterparties/day, observed 25: p = 3.17e-19  <- burst
first-seen login edges: [('alice', 'vps-9'), ('bob', 'dc-server')]
```

### Tools — graph anomaly detection

| Tool | What it is for |
|---|---|
| **NetworkX / igraph** | Prototyping dense-subgraph, motif, and burst features on extracted subgraphs. |
| **Neo4j GDS** | Community + centrality pipelines feeding case-generation systems. |
| **Zeek / Suricata logs + Passive DNS** | The raw telemetry from which host–domain and authentication graphs are built. |
| **BloodHound** | The canonical authentication/privilege-graph tool for Active Directory: collects ACL and session edges and finds attack paths to Domain Admin — an applied lesson in betweenness and path analysis. |

---

## 3.10 Scale and Systems

### 3.10.1 When NetworkX stops being enough

NetworkX loads the whole graph into Python objects; it is comfortable into the low millions of edges and painful beyond that — its betweenness on a million-node graph is not a batch job, it is a research project. The escalation ladder: **igraph** (C core, roughly 10–50× faster) → **graph databases** for traversal-heavy interactive work → **distributed frameworks** for full-graph batch algorithms → **GPU libraries**. Choose by *query pattern*, not fashion: feature pipelines are batch scans (frameworks), investigations are traversals (databases), prototypes neither.

### 3.10.2 Graph databases

- **Neo4j** — the most widely deployed property-graph database; Cypher query language, GDS algorithm library, Bloom for visual exploration. The default for investigator-facing fraud graphs.
- **TigerGraph** — property-graph database built for deep-link analytics at scale (GSQL); common in large financial-institution deployments.
- **Amazon Neptune** — AWS-managed graph database supporting property graphs (Gremlin/openCypher) and RDF (SPARQL); chosen when the estate is AWS-native.

### 3.10.3 Distributed and streaming processing

- **Spark GraphFrames** — DataFrame-based graph analytics on Apache Spark: connected components, label propagation, motif finding over edge lists too large for one machine.
- **Apache Spark GraphX** — the older RDD-based graph API; largely in maintenance mode, superseded by GraphFrames for new work.
- **Streaming graphs** — Flink and Kafka-fed incremental pipelines maintain *evolving* features: windowed degrees, first-seen pairs, counterparty statistics updated per event. Production streaming layers compute bounded neighborhood features rather than full graph algorithms, because latency budgets forbid deep traversal at decision time; deep analysis happens offline.

![Figure 3.13 — Scale: (a) adjacency memory vs graph size on log–log axes, dense matrix O(n²) against sparse O(n+m), (b) a schematic algorithm-cost ladder from degree to exact betweenness.](../images/scale-sparse-vs-dense.png)

*Figure 3.13 — Scale: sparse beats dense (§3.10). (a) A dense adjacency matrix costs $O(n^2)$ memory — 80 GB already at $n = 10^5$ — while a sparse representation costs $O(n+m)$ and holds $10^7$ nodes in about 1.6 GB. (b) Algorithm cost is the escalation ladder (schematic relative costs): degree is trivial, exact betweenness at $O(nm)$ is not — sample $k$ pivots instead. Generated by `code/chapter3_figures.py`.*

### Applied Python — §3.10

Why sparse representations and sampled algorithms are the escalation ladder, and the incremental windowed features a streaming layer actually maintains:

```python
import sys
import time
from collections import Counter

import networkx as nx

sys.path.insert(0, "code")  # run from the repo root: companion script lives in code/
from chapter3_examples import build_world

print("\n== 3.10 Scale and systems ==")
# Adjacency as a sparse matrix: memory scales with edges, not n^2
G, legit, ring, device_of = build_world(n_legit=5000)
A = nx.to_scipy_sparse_array(G)
n = G.number_of_nodes()
print(f"graph: {n} nodes, {G.number_of_edges()} edges")
print(f"dense adjacency would be {n * n * 8 / 1e6:.0f} MB; "
      f"sparse CSR is {(A.data.nbytes + A.indices.nbytes + A.indptr.nbytes) / 1e3:.0f} KB")

# Algorithm cost is the escalation ladder: degree is trivial,
# exact betweenness is O(n*m) - sample it (k pivots) at scale.
t0 = time.time(); nx.degree_centrality(G); t_deg = time.time() - t0
t0 = time.time()
approx = nx.betweenness_centrality(G, k=50, seed=7)
t_bet = time.time() - t0
print(f"degree centrality {t_deg:.3f}s vs sampled betweenness (k=50) "
      f"{t_bet:.3f}s; top broker: {max(approx, key=approx.get)}")

# Streaming feature: incremental windowed degree + first-seen pairs,
# updated per event - what a Kafka/Flink layer actually maintains.
window, seen_pairs, degree_1h = [], set(), Counter()
events = [(0, "A", "M"), (60, "B", "M"), (120, "A", "M"), (4000, "C", "M")]
for ts, src, dst in events:               # ts in seconds, 1h window
    window = [e for e in window if ts - e[0] < 3600]
    window.append((ts, src, dst))
    first_seen = (src, dst) not in seen_pairs
    seen_pairs.add((src, dst))
    degree_1h = Counter(d for _, _, d in window)
    print(f"t={ts:5d}s {src}->{dst} first_seen={first_seen} "
          f"in-degree(1h) of {dst} = {degree_1h[dst]}")
```

Output:

```text
graph: 5013 nodes, 39964 edges
dense adjacency would be 201 MB; sparse CSR is 680 KB
degree centrality 0.001s vs sampled betweenness (k=50) 0.313s; top broker: A142
t=    0s A->M first_seen=True in-degree(1h) of M = 1
t=   60s B->M first_seen=True in-degree(1h) of M = 2
t=  120s A->M first_seen=False in-degree(1h) of M = 3
t= 4000s C->M first_seen=True in-degree(1h) of M = 1
```

### Tools — scale and systems

| Tool | What it is for |
|---|---|
| **Apache Spark + GraphFrames** | Batch graph algorithms over warehouse-scale edge lists. |
| **Apache Kafka / Flink** | Streaming edge ingestion and incremental neighborhood features. |
| **Neo4j / TigerGraph / Neptune** | Persistent graph storage and traversal (see 3.10.2). |
| **Gephi** | Open-source interactive exploration and layout of medium graphs. |
| **Cytoscape** | Open-source network visualization with a strong plugin ecosystem. |
| **Neo4j Bloom** | Investigator-oriented visual exploration over Neo4j. |
| **yFiles** | Commercial SDK for custom investigation UIs with automatic layouts. |

---

## 3.11 Ethics and Limits

Graph methods amplify both signal and harm, and a textbook that taught only the mechanics would be negligent.

**Guilt by association harms real people.** A risk score inherited from one's neighbors can freeze the accounts of the fraudster's family, a mule's unwitting landlord, or every customer of a compromised merchant — people with no act to answer for, facing a process that cannot explain itself in terms of anything *they* did. Section 3.5.3's rules (multiple independent link types, rarity weighting, distance decay, human review) are ethical controls as much as statistical ones.

**Network features amplify bias.** Relationship data encodes social and economic structure: shared devices, addresses, and IPs correlate with poverty, multigenerational households, immigrant communities, and informal economies. A model that penalizes "shared infrastructure" without calibration penalizes people who share out of necessity — and feedback loops compound it, as more scrutiny produces more confirmed cases in the scrutinized group, which "validates" the scrutiny. Fairness auditing must test outcomes *by community structure*, not only by protected class.

**Relationship data is sensitive data.** A transaction graph reveals associations, movements, and vulnerabilities far beyond any single record. Graph datasets resist anonymization (degree sequence and neighborhood form a re-identifying fingerprint), so govern graph tooling like the raw data: purpose limitation, audit trails.

**Explainability is limited, and honesty about it is required.** "Your account scored highly because of its position in a network containing confirmed fraud" may be the true explanation and still be inadequate — to the customer, a regulator, an investigator. GNNs deepen the problem (Section 3.8.4). Mitigations: log the specific edges and subgraphs that drove a referral so a human can re-derive the concern, and reserve automated adverse action for signals grounded in the customer's own behavior.

![Figure 3.14 — Auditing a guilt-by-association rule: (a) flagged rate by group, 0.5% for own-device vs 6.4% for shared-household applicants, (b) precision among those flagged, 0.0% vs 0.8%.](../images/ethics-rule-audit.png)

*Figure 3.14 — Auditing a guilt-by-association rule (§3.11). The rule "decline anyone sharing a device with confirmed fraud" flags shared-household applicants about 12× as often as own-device applicants (6.4% vs 0.5%), while precision among those flagged stays near the 1% base rate (0.8% vs 0.0%). The rule punishes proximity, not conduct — audit by group before it ships, route to review, and require a second independent signal before any adverse action. Numbers from this section's worked audit. Generated by `code/chapter3_figures.py`.*

---

### Applied Python — §3.11

Auditing a guilt-by-association rule by group before deploying it — the flagged rate and precision each group would experience:

```python
import numpy as np
import pandas as pd

print("\n== 3.11 Ethics and limits ==")
# Rule under audit: "decline anyone sharing a device with confirmed
# fraud." Measure who it hits, by group, before it ships (3.5.3, 3.11).
r = np.random.default_rng(7)
n = 20000
group = r.choice(["own_device", "shared_household"], n, p=[0.8, 0.2])
# Shared-household applicants share devices far more often - and
# overwhelmingly with legitimate people, not fraudsters.
shares_with_fraud = np.where(
    group == "shared_household",
    r.random(n) < 0.06,          # 6% share a device with *someone* flagged
    r.random(n) < 0.005)
actually_fraud = r.random(n) < 0.01
df = pd.DataFrame({"group": group, "flagged": shares_with_fraud,
                   "fraud": actually_fraud})
audit = df.groupby("group").apply(
    lambda g: pd.Series({
        "applicants": len(g),
        "flagged_rate": g.flagged.mean(),
        "precision": g[g.flagged].fraud.mean(),
    }), include_groups=False)
print(audit.round(3).to_string())
print("The rule flags the shared-household group at ~12x the rate, "
      "while precision\nstays near the base rate: it punishes proximity, "
      "not conduct. Route to review;\nrequire a second independent signal "
      "before any adverse action.")
```

Output:

```text
applicants  flagged_rate  precision
group                                                
own_device           15912.0         0.005      0.000
shared_household      4088.0         0.064      0.008
The rule flags the shared-household group at ~12x the rate, while precision
stays near the base rate: it punishes proximity, not conduct. Route to review;
require a second independent signal before any adverse action.
```

## Chapter Summary

- A graph models entities as nodes and relationships as edges; the choice among directed, weighted, multigraph, bipartite, heterogeneous, and temporal variants is the first and most consequential modeling decision. Real fraud/security graphs are sparse and heavy-tailed — scale-free degree distributions create hubs that dominate naive statistics and algorithms.
- Graph design determines detection power: keep shared attributes as nodes rather than projecting them away, treat entity resolution as graph construction, carry timestamps on every edge, choose storage by query pattern.
- Centrality measures answer different questions: degree finds collectors and shared infrastructure, betweenness finds brokers and pivots, closeness finds fast spreaders, eigenvector/PageRank diffuse importance or risk along edges, Katz interpolates with a tunable horizon. Personalized PageRank is guilt-by-association made precise — useful for prioritization, dangerous as a verdict.
- Communities are the unit of investigation: Louvain and (preferably) Leiden optimize modularity, label propagation scales, and rings, mule herds, and botnets all present as communities. Without ground truth, evaluate by internal quality, stability, and investigative yield.
- Link-prediction heuristics score hidden relationships; degree-weighted measures such as Adamic–Adar capture the value of rare shared neighbors. Predicted links are hypotheses, not facts.
- Graph features for tabular models — structural, neighborhood, ego-network, motif, centrality — plus label/belief propagation scores are the production workhorse. Their validity rests on point-in-time correctness: features as of time $t$, labels confirmed before $t$, time-based splits.
- Node embeddings (DeepWalk, node2vec, factorization) turn structure into vectors but are transductive. GNNs learn the aggregation via message passing; GraphSAGE's inductiveness suits new-account fraud, while over-smoothing, heterophily, hub domination, and adversarial edge injection are the standing failure modes.
- Detection targets structural signatures: dense subgraphs, structural bursts, scan statistics — mule pass-through motifs, synthetic-identity bipartite cores, ATO first-seen-edge bursts, botnet DNS communities, lateral movement in authentication graphs.
- Scale is a ladder — NetworkX, igraph, graph databases (Neo4j, TigerGraph, Neptune), Spark GraphFrames, streaming pipelines, GPU libraries — climbed by query pattern, not fashion.
- Graph risk is associational evidence. Deployed without multiple-signal requirements, rarity weighting, fairness auditing, and human review, it punishes proximity instead of conduct.

## Review Questions

1. A colleague proposes modeling a payments dataset as an undirected, unweighted graph with one node type. Identify three kinds of information this discards, and for each, name a fraud pattern that becomes harder to detect.
2. In Worked Example 3.1, every node in {A, B, C} has total degree 2, the same as D and E. Explain why a degree-based alert would miss the ring, and name two other analyses from this chapter that would surface it.
3. Your graph contains a national retail chain with in-degree 2,000,000 and a phone number with degree 40. Both are "hubs." Explain why the two hubs carry opposite evidentiary weight, and how Adamic–Adar formalizes the difference.
4. An investigator asks for "the most important accounts" in a laundering network, to plan arrests that maximally fragment the operation. Which centrality measure best matches the request, and why? What different measure (and operational goal) would PageRank serve?
5. A Louvain run returns modularity 0.62 and a community of 4,000 accounts. Give two reasons to distrust this community as a fraud case, referencing the resolution limit and Section 3.4.3's evaluation methods.
6. A model uses the feature "fraction of 2-hop neighbors who are fraud" and achieves near-perfect validation performance under a random train/test split. List every leakage channel you can identify, and redesign the evaluation to eliminate each.
7. Why is GraphSAGE generally preferable to node2vec embeddings for scoring newly opened accounts? State the property responsible and the failure it prevents.
8. Fraud graphs are described as often heterophilic. Explain what that means concretely for a money mule's neighborhood, and trace its consequence for a 3-layer GCN's representation of that mule.
9. Compare the graph signatures of a synthetic identity farm and a botnet. Both are found in bipartite graphs — which graphs, which node types form the two sides, and what does a "dense core" mean in each case?
10. Your organization proposes automatically declining every applicant who shares a device with a confirmed fraudster. Critique this policy on evidentiary sufficiency, bias amplification, and explainability, and propose a defensible alternative that still uses the graph signal.
