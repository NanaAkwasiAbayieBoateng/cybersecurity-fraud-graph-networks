# Cybersecurity, Financial Fraud & Graph Networks

A textbook-style tutorial in five chapters: the full breadth of **cybersecurity**, the typologies and detection science of **financial fraud**, and **graph networks** — the methods that catch the fraud both fields miss when they only look at one row, one account, or one alert at a time.

Written for data scientists, ML engineers, and advanced students. Every chapter has learning objectives, worked concepts, the **tools practitioners actually use**, a summary, and review questions. Chapter 4 is a hands-on lab whose code is included and verified.

## Chapters

| # | Chapter | What it covers |
|---|---|---|
| 1 | [Cybersecurity: Principles, Threats, and Defenses](chapters/01-cybersecurity.md) | The whole discipline, not just the fraud corner: CIA triad and zero trust, threat actors and MITRE ATT&CK, malware and ransomware, network security, cryptography and PKI, identity & access management (MFA, SSO, credential attacks), OWASP and application security, cloud security, security operations (SOC, SIEM/SOAR, forensics), incident response, vulnerability & risk management, governance (NIST CSF, ISO 27001, CIS Controls), emerging areas — AI/LLM security, IoT/OT, supply-chain attacks — a prevent/detect/respond defense playbook for each problem area, new approaches to fighting cybercrime (zero trust, deception, collective defense, post-quantum migration), and machine learning approaches to cybersecurity (malware/network/phishing/UEBA detection, adversarial ML, evaluation at an alert budget). Tools throughout: Nmap, Wireshark, Snort/Suricata, Burp Suite, Metasploit, Splunk, Elastic, OpenSSL, Trivy, Prowler, and more. |
| 2 | [Financial Fraud: Typologies, Detection, and Control](chapters/02-financial-fraud.md) | The fraud triangle and fraud economics; card and payment fraud; account takeover; synthetic identity and bust-out fraud; scams and authorized push payment fraud; money laundering and mule networks; the detection stack (rules, supervised ML, anomaly detection, behavioral biometrics); the label problems — delay, reject inference, adversarial drift, leakage; evaluation as an economic decision; AML/KYC and fraud operations. Tools throughout: 3-D Secure, device fingerprinting, IDV, transaction-monitoring and case-management platforms. |
| 3 | [Graph Networks for Security and Fraud](chapters/03-graph-networks.md) | Graph fundamentals and why real fraud graphs are heavy-tailed; designing fraud/security graphs from payments, identity, device, and login data; centrality (degree, betweenness, PageRank); community detection (Louvain/Leiden); link prediction; graph features for ML; node embeddings (node2vec); graph neural networks (GCN, GraphSAGE, GAT, temporal GNNs) and their failure modes; anomaly patterns — mule rings, synthetic-identity farms, botnets, lateral movement; scale and systems (Neo4j, TigerGraph, Neptune, PyTorch Geometric, DGL); ethics of guilt-by-association. Plus the chapter's key practical lesson: **point-in-time correctness and the leakage rules**. Every topic (§3.1–§3.11) now carries an **Applied Python** example with verified output, collected in `code/chapter3_examples.py`. |
| 4 | [Hands-On Lab: Building a Fraud-Ring Detector](chapters/04-hands-on-lab.md) | A complete, runnable lab: generate a payments graph with a planted 12-account money-mule ring, engineer graph features, find the layering cycle, and measure the difference. **Verified result: row-only model PR-AUC 0.33 → graph model PR-AUC 1.00**, on a ring whose amounts deliberately match legitimate ones. Five exercises, including an adversarial-adaptation round, and a follow-on project on the real Elliptic dataset. |
| 5 | [Production Systems and the Research Frontier](chapters/05-production-and-frontier.md) | Online scoring architecture and latency budgets; streaming pipelines; the two-speed pattern for graph features; MLOps for adversarial domains (drift, gates, rollback, delayed labels); production evaluation, including network-level metrics; securing the ML stack itself; the frontier on both sides — agentic attackers and deepfake KYC bypass vs. LLM investigation agents, causal inference for control evaluation, and cross-institution graphs; regulation, and a career/skills map for the field. §5.1.6 is the production graph-features cheat sheet — batch/streaming/serving layers, the three rules (collapse to edges, point-in-time correctness, cap hubs), and a verified DuckDB demo computing degree + 2-hop features for 299,990 accounts from 3,000,000 transactions in ~0.6s on one machine (`code/graph_features_production_demo.py`). |

## Run the lab

```bash
pip install -r code/requirements.txt
python code/chapter3_examples.py   # applied examples for every Chapter 3 topic (§3.1-§3.11)
python code/fraud_ring_lab.py      # Chapter 4 hands-on lab
python code/graph_features_production_demo.py  # §5.1.6: graph features on 3M transactions, DuckDB
```

Expected output (seed 7):

```
(3036, 3) transactions; 13 fraud-ring nodes
directed cycles found: 1 | cycle members: {the 12 mule accounts}
tabular only       PR-AUC = 0.331
tabular + graph    PR-AUC = 1.000
```

## How the pieces fit

- **Chapter 1** gives you the adversary: how systems are attacked and defended.
- **Chapter 2** gives you the crime: how financial fraud works and how detection is organized.
- **Chapter 3** gives you the lens: relationships as data, and the methods that exploit them.
- **Chapter 4** makes it real: you build the detector and watch the graph win.
- **Chapter 5** makes it a career: production systems, and where the field is going next.

## Datasets for further work

- **IEEE-CIS Fraud Detection** (Kaggle) — the standard tabular card-fraud benchmark
- **Elliptic** — Bitcoin transaction graph with licit/illicit labels; the canonical graph-fraud dataset
- **PaySim** — synthetic mobile-money transactions with fraud
- **IBM AML** — synthetic laundering networks with labeled typologies
- **DGraph-Fin** — large-scale financial graph benchmark

## Related projects

Part of a hands-on ML/AI engineering portfolio — see the [ai-ml-engineer-roadmap](https://github.com/NanaAkwasiAbayieBoateng/ai-ml-engineer-roadmap) hub, including the [fraud scorer](https://github.com/NanaAkwasiAbayieBoateng/end_to_end_fraud_ml_project), [fraud-docs-rag](https://github.com/NanaAkwasiAbayieBoateng/fraud-docs-rag), and [fraud-alert-agent](https://github.com/NanaAkwasiAbayieBoateng/fraud-alert-agent) projects this material grew out of.
