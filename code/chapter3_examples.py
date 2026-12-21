"""
Chapter 3 companion script - applied Python examples for every topic in
"Graph Networks for Security and Fraud".

Each function below is the code shown in the corresponding chapter section.
Everything runs on the lab's existing requirements (networkx, pandas, numpy,
scikit-learn) plus the standard library - no graph database or GPU needed.
Where the chapter discusses production tools (Neo4j, PyTorch Geometric,
Spark), the example implements the underlying idea directly so the mechanics
stay visible.

Run:  python code/chapter3_examples.py
"""

import sqlite3
from collections import Counter, defaultdict

import networkx as nx
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)


# --------------------------------------------------------------------------
# 3.1 Graph fundamentals: build, represent, paths/cycles, degree distribution
# --------------------------------------------------------------------------
def s31_fundamentals():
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


# --------------------------------------------------------------------------
# 3.2 Designing a fraud graph: heterogeneous schema, bipartite projection
#     trap, entity resolution, time windows, edge-table storage
# --------------------------------------------------------------------------
def s32_design():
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


# --------------------------------------------------------------------------
# 3.3 Centrality: degree, closeness, betweenness, eigenvector, PageRank
#     (incl. personalized), Katz
# --------------------------------------------------------------------------
def s33_centrality():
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


# --------------------------------------------------------------------------
# Shared synthetic world for 3.4-3.9: legit accounts + a planted mule ring
# sharing a device, mirroring the Chapter 4 lab at teaching scale.
# --------------------------------------------------------------------------
def build_world(n_legit=300, n_ring=12, seed=7):
    r = np.random.default_rng(seed)
    legit = [f"A{i:03d}" for i in range(n_legit)]
    ring = [f"M{i:02d}" for i in range(n_ring)]
    edges = []
    for _ in range(max(2500, 8 * n_legit)):    # legit flows "downhill"
        a, b = sorted(r.choice(legit, 2, replace=False))
        edges.append((a, b))
    for m in ring:                              # victims -> mules
        edges.append((r.choice(legit), m))
    for i, m in enumerate(ring):                # layering loop
        edges.append((m, ring[(i + 1) % n_ring]))
    for m in ring:                              # mules -> organizer
        edges.append((m, "ORG"))
    G = nx.DiGraph(edges)
    device_of = {a: f"D{r.integers(0, 280)}" for a in legit}
    for m in ring:
        device_of[m] = "D-SHARED" if r.random() < 0.85 else f"D{r.integers(0, 280)}"
    device_of["ORG"] = "D-SHARED"
    device_of[ring[0]] = "D-SHARED"
    return G, legit, ring, device_of


# --------------------------------------------------------------------------
# 3.4 Community structure: Louvain, label propagation, modularity,
#     evaluation without ground truth (stability under resampling)
# --------------------------------------------------------------------------
def s34_communities():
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


# --------------------------------------------------------------------------
# 3.5 Link analysis: common neighbors, Jaccard, Adamic-Adar,
#     preferential attachment - rare shared neighbors beat popular ones
# --------------------------------------------------------------------------
def s35_link_prediction():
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


# --------------------------------------------------------------------------
# 3.6 Graph features for ML: taxonomy in code, label propagation,
#     point-in-time correctness
# --------------------------------------------------------------------------
def s36_features():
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


# --------------------------------------------------------------------------
# 3.7 Node embeddings: random walks (DeepWalk/node2vec idea) factorized
#     with SVD - structure becomes vectors; nearest neighbours as leads
# --------------------------------------------------------------------------
def s37_embeddings():
    print("\n== 3.7 Node embeddings ==")
    from sklearn.decomposition import TruncatedSVD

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


# --------------------------------------------------------------------------
# 3.8 GNNs: message passing and a GCN layer in numpy; heterophily demo.
#     (Production: PyTorch Geometric / DGL - the mechanics are these.)
# --------------------------------------------------------------------------
def s38_gnn():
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


# --------------------------------------------------------------------------
# 3.9 Anomaly detection: dense subgraphs (k-core), bursts, scan statistic,
#     case patterns (mule pass-through, synthetic-identity bipartite core,
#     ATO first-seen edges, lateral movement)
# --------------------------------------------------------------------------
def s39_anomaly():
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
    from math import exp, factorial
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


# --------------------------------------------------------------------------
# 3.10 Scale and systems: sparse representations, algorithm cost,
#      streaming incremental features
# --------------------------------------------------------------------------
def s310_scale():
    print("\n== 3.10 Scale and systems ==")
    import time
    from scipy import sparse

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


# --------------------------------------------------------------------------
# 3.11 Ethics: audit a guilt-by-association rule by group before deploying
# --------------------------------------------------------------------------
def s311_ethics():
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


if __name__ == "__main__":
    s31_fundamentals()
    s32_design()
    s33_centrality()
    s34_communities()
    s35_link_prediction()
    s36_features()
    s37_embeddings()
    s38_gnn()
    s39_anomaly()
    s310_scale()
    s311_ethics()
