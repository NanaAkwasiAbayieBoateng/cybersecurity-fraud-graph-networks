# Chapter 5 — Production Systems and the Research Frontier

## Learning Objectives

After completing this chapter, you should be able to:

1. Design an online fraud-scoring architecture that meets a strict latency budget, and explain how the offline training path differs from the online serving path.
2. Describe the two-speed pattern for graph features and justify when precomputed neighborhood features suffice and when offline graph neural network (GNN) embeddings add value.
3. Apply MLOps practices adapted to adversarial domains: validation gates, drift monitoring, champion–challenger deployment, and label pipelines with delayed outcomes.
4. Evaluate fraud controls using backtests, cost accounting, and network-level metrics, and articulate the ethical limits of A/B testing security controls.
5. Identify the security risks of the ML stack itself, including feature-store compromise, model-endpoint abuse, data poisoning, and prompt injection in LLM-based analyst tooling.
6. Assess how agentic attackers, synthetic media, and AI-generated social engineering change the defensive problem, and which controls survive.
7. Explain defensive frontier directions: LLM investigation agents with guardrails, causal inference for control evaluation, privacy-preserving cross-institution learning, and temporal graph models.
8. Map the regulatory obligations that constrain production fraud systems and chart the roles and skill stacks of a career in this field.

---

## 5.1 Production Fraud and Security Architecture

A model that performs well in a notebook is a research artifact. A **production fraud system** is a distributed system that must score an event — a card authorization, a login, a wire request — within a latency budget, using features that are fresh, consistent, and available, and route the outcome to an action: approve, decline, challenge, or review. This section describes the canonical architecture.

### 5.1.1 The online scoring path

The **online scoring path** is the sequence of operations executed synchronously while the customer waits. For card authorization, the end-to-end budget is typically 100–300 milliseconds, of which the fraud system may own 20–50 ms. Every component is designed against that budget:

1. **Event ingestion.** The transaction arrives from the payment switch or application backend, usually via an API call or a message on a low-latency bus.
2. **Feature retrieval.** A **feature store** serves precomputed features keyed by entity (card, account, device, merchant): velocity counters, historical aggregates, risk lists, and graph features (Section 5.1.3). Point lookups against an in-memory or SSD-backed store (Redis, DynamoDB, Cassandra) return in single-digit milliseconds. Features that cannot be precomputed are derived in-flight from the event payload itself.
3. **Model inference.** The model — often a gradient-boosted tree ensemble, sometimes a neural network — is served by a dedicated inference service. Tree models score in 1–5 ms; the engineering work is in serialization, batching discipline, and keeping the model artifact identical to the one validated offline (**training–serving skew** is the discrepancy between feature computation in training and in production, and it is the single most common cause of "the model worked in testing" failures).
4. **Decisioning.** The score is combined with rules and policy (Section 5.1.4) to produce an action.

The governing principle is **graceful degradation**: if the feature store times out, the system falls back to a reduced feature set or a rules-only decision rather than failing the transaction. Availability requirements for payment infrastructure (often 99.95% or higher) make the fraud layer a reliability problem as much as a modeling problem.

### 5.1.2 The offline training path

The **offline path** handles everything too slow or too heavy for the request path: joining transactions to labels, computing historical features over long windows, training and validating models, and publishing artifacts. Data lands in a **data lakehouse** (object storage with a table format such as Apache Iceberg or Delta Lake), where point-in-time correctness can be enforced: a training example for time *t* must be built only from data available before *t*. Batch feature computation runs on Spark or a warehouse engine (BigQuery, Snowflake); the resulting features are **materialized** to the online store so that training and serving read the same feature definitions — ideally the same code.

### 5.1.3 Streaming pipelines and the two-speed graph pattern

Many of the most predictive fraud features are **streaming features**: counts and sums over sliding windows (transactions per card in the last 10 minutes; distinct merchants per device in the last hour; amount velocity per account today). A **stream processor** consumes the transaction event stream, maintains windowed state, and writes updated features to the online store continuously.

Graph features complicate this picture, because a node's neighborhood features depend on other entities' behavior. Production systems resolve this with a **two-speed pattern**:

- **Fast speed — precomputed neighborhood features.** Aggregates over a node's 1-hop and 2-hop neighborhood (counterparty count, mean counterparty risk, shared-attribute fan-out, component size) are computed by the streaming layer or by frequent micro-batch jobs (every few minutes) and stored as ordinary features in the feature store. They are slightly stale but cheap to serve. For most tabular models, this captures the majority of the graph signal.
- **Slow speed — offline GNN embeddings.** A graph neural network is trained nightly (or weekly) over the full transaction graph in the offline environment. The learned **node embeddings** — dense vectors summarizing each entity's structural role — are published to the feature store as additional features for the tabular model or for a downstream neural scorer. Embeddings cannot be computed for a brand-new entity in real time; the standard mitigations are inductive architectures (GraphSAGE-style neighborhood sampling from whatever edges exist), cold-start defaults, and fast-speed features as the fallback.

This separation — structure refreshed in batch, behavior refreshed in stream — is the dominant production pattern because full graph traversal at authorization time does not fit the latency budget except in specialized graph-database deployments with small, pre-fetched subgraphs.

### 5.1.4 Decisioning: scores, rules, and case routing

Raw model scores almost never act alone. The **decisioning layer** combines:

- **Model scores** — calibrated probabilities or rank-order scores from one or more models (transaction fraud, account takeover, application fraud).
- **Rules** — deterministic conditions encoding policy, regulatory requirements, and known-bad indicators (sanctioned entities, confirmed mule accounts, velocity hard limits). Rules are auditable and instantly deployable, so they persist alongside ML.
- **Thresholds and actions** — score bands mapped to approve / step-up authentication / decline / refer to review. Thresholds are set from cost curves and operational capacity, not statistical convention.
- **Case routing** — referred events become **cases** in a case-management system, prioritized by expected loss and score, and assigned to investigators with the evidence assembled (Section 5.1.5).

### 5.1.5 Human-in-the-loop design

Investigators are the scarcest resource in the system, and their decisions generate the labels that train the next model (Section 5.2.5). Good **human-in-the-loop** design treats the analyst console as part of the model pipeline:

- **Evidence-first presentation.** The console shows *why* the case fired: the triggering features, the entity's graph neighborhood visualized, shared attributes highlighted. An investigator who can see the ring confirms it in minutes; one who sees a bare score works blind.
- **Structured dispositions.** Analysts record outcomes in a controlled vocabulary (confirmed fraud — type; legitimate; inconclusive) rather than free text. Label quality is a design property of the UI, which must also distinguish "no fraud found" from "not yet reviewed" — conflating them poisons labels.
- **Automation boundaries.** Low-risk automation (auto-approve below a score floor, auto-decline on hard rules) reserves human attention for the ambiguous middle, where judgment adds information the model lacks.

### Tools — Section 5.1

| Function | Representative tools |
|---|---|
| Event streaming | Apache Kafka, Amazon Kinesis, Apache Pulsar |
| Stream processing | Apache Flink, Apache Spark Structured Streaming, Kafka Streams, Bytewax |
| Feature stores | Feast, Tecton, Databricks Feature Store, SageMaker Feature Store |
| Online serving stores | Redis, Apache Cassandra, DynamoDB, ScyllaDB |
| Model serving | Seldon Core, KServe, Triton Inference Server, BentoML, ONNX Runtime |
| Batch/lakehouse | Apache Spark, Apache Iceberg, Delta Lake, dbt |
| Graph stores & analytics | Neo4j, TigerGraph, Amazon Neptune, NetworkX (offline) |
| Case management | Commercial fraud platforms; in-house consoles built on workflow engines |

---

## 5.2 MLOps for Adversarial Domains

Standard MLOps assumes a stationary world that occasionally drifts. Fraud violates that assumption by design: the data-generating process includes an opponent who studies your controls.

### 5.2.1 Registries and validation gates

Every model artifact passes through a **model registry** (MLflow, SageMaker Model Registry, Vertex AI Model Registry) with versioned lineage: training data snapshot, code, hyperparameters, and evaluation results. Promotion to production is controlled by **validation gates** — automated checks a candidate must pass, typically including: minimum performance on a recent holdout (PR-AUC, recall at fixed false-positive rate), performance floors on important segments (per channel, per product, per geography), calibration checks, feature-schema compatibility, and latency benchmarks. A candidate that regresses any protected segment is blocked even if aggregate metrics improve.

### 5.2.2 Drift: data, concept, and adversarial

**Drift monitoring** compares live traffic and outcomes against the training reference:

- **Data drift** — input distributions shift (a new payment channel launches; a merchant category mix changes). Measured per feature with statistics such as the Population Stability Index (PSI) or Kolmogorov–Smirnov tests.
- **Concept drift** — the relationship between features and fraud changes (a feature that indicated fraud becomes common among legitimate users).
- **Adversarial drift** — the opponent adapts *to the model*: probing with small test transactions, learning thresholds, and shifting to channels or typologies the model scores leniently. Its signature is often a *localized* change — one segment's fraud rate or feature distribution moving while the global population is stable — which is why drift monitoring must be segment-aware, and why score-distribution monitoring per segment is as important as global metrics.

Outcome-based drift detection is hampered by label delay (Section 5.2.5); teams therefore monitor a hierarchy of proxies: score distributions (immediate), alert rates and analyst confirm rates (days), chargebacks and confirmed fraud (weeks to months).

### 5.2.3 Champion–challenger, shadow deployment, and rollback

- **Shadow deployment** runs the candidate model on live traffic without acting on its scores. It validates latency, stability, and score distributions under real load — but cannot measure fraud outcomes, because its decisions were never enforced.
- **Champion–challenger** deployment routes a small, often randomized or segment-defined slice of traffic to the challenger, whose decisions *are* enforced, enabling outcome comparison. In fraud, challenger exposure is capped by risk: a worse model leaks losses, so slices start small and exclude the highest-risk segments.
- **Rollback** must be a one-step operation to the previous artifact and its feature definitions. Because models and features version together, rollback plans are tested like disaster-recovery plans — before they are needed.

### 5.2.4 Retraining cadence

Fraud models are typically retrained on a fixed cadence (weekly to monthly) with the freshest labels available, plus **event-triggered retraining** when drift alarms fire. Faster retraining tracks the adversary but amplifies label noise (recent windows have the least mature labels) and operational risk. Many teams train on a rolling window with sample weights favoring recent data, keeping a long-window model as a stability reference.

### 5.2.5 Label pipelines with delayed outcomes

Fraud labels arrive through chargebacks (30–120 days), investigator dispositions (days), and customer disputes. A **label pipeline** must therefore support:

- **Label maturation:** an example's label is provisional until its outcome window closes. Training sets are built "as of" a maturation date; the most recent weeks are unusable, or usable only with provisional labels.
- **Label provenance:** confirmed-by-investigator, chargeback-derived, and rule-derived labels have different noise profiles and should be tracked (and possibly weighted) separately.
- **Selection-bias accounting:** declined transactions produce no outcome. Techniques range from reject-inference heuristics to exploration budgets — approving a small random sample of marginal declines to observe outcomes, a deliberate, governed cost paid for information.

### 5.2.6 Monitoring alert quality and model incident response

The operational metric of a fraud system is not AUC; it is **precision at worked volume** — of the alerts investigators actually reviewed, what fraction were confirmed fraud — together with the value detected per analyst-hour. A model change that doubles alert volume at constant precision can *reduce* total losses caught if the queue overflows and cases age out.

**Model incident response** adapts security incident practice: severity tiers (score outage, silent feature failure, sudden false-positive spike blocking customers), runbooks (fall back to rules-only mode, raise thresholds, roll back), and post-incident reviews. The most dangerous failures are silent — a feature pipeline that begins returning nulls degrades the model without any error being raised — so monitoring includes feature-null rates and score-distribution alarms, not just uptime.

### Tools — Section 5.2

| Function | Representative tools |
|---|---|
| Experiment tracking & registry | MLflow, Weights & Biases, SageMaker, Vertex AI |
| Data/feature validation | Great Expectations, Evidently, Pandera |
| Drift & model monitoring | Evidently, Arize, Fiddler, WhyLabs, NannyML |
| CI/CD for ML | GitHub Actions, GitLab CI, Argo Workflows, Kubeflow Pipelines |
| Deployment patterns | Argo Rollouts, Flagger (canary), feature-flag systems (LaunchDarkly) |
| Lineage & governance | OpenLineage/Marquez, model cards, internal model-risk inventories |

---

## 5.3 Evaluation in Production

### 5.3.1 Backtesting discipline

Offline evaluation of fraud models is a **backtest**: train on data up to time *T*, evaluate on a later window, with graph features and neighbor labels computed only from information available at each event's time. The disciplines that make backtests honest:

- **Point-in-time correctness** everywhere — features, labels, graph structure, and risk lists as they existed at scoring time.
- **Mature labels only** in the evaluation window, or explicit reporting of label maturity.
- **Multiple windows**, including known attack periods, because a model that wins on a quiet month may fail during a coordinated campaign.
- **Frozen evaluation sets** governed like test sets in any empirical science: repeated tuning against them converts them into training data.

### 5.3.2 A/B tests for fraud controls — and their limits

Randomized experiments are the gold standard for measuring a control's effect, but fraud imposes constraints rarely present in consumer-product experimentation:

- **Harm asymmetry.** Assigning customers to a weaker-control arm exposes them and the institution to real losses; assigning them to a stricter arm imposes friction and false declines. Experiments require risk sign-off, small allocations, and pre-registered stop conditions.
- **Interference.** Fraud is networked: blocking an attacker in the treatment arm displaces them to the control arm (or to another institution), violating the independence assumptions of standard A/B analysis. **Displacement** — crime moving rather than disappearing — must be considered when interpreting results.
- **Rare outcomes.** At fraud rates near 0.1%, detecting a 10% relative improvement needs enormous samples; experiments run long, while the adversary adapts.
- **Ethics and fairness.** Deliberately varying security protection across customers raises fairness questions, and varying *friction* across demographic groups can create disparate impact even when the assignment is random. Where randomization is unacceptable, teams use quasi-experimental designs: phased rollouts, geographic rollouts, and the causal methods of Section 5.6.2.

### 5.3.3 Network-level vs. transaction-level metrics

Transaction-level metrics (precision, recall, PR-AUC) treat events as independent. Fraud operations are not independent — they are networks. **Network-level metrics** measure what investigators and executives actually care about:

- **Ring coverage:** of the accounts in a confirmed fraud ring, what fraction did the system flag *before* the ring was fully understood? Catching 9 of 12 mules leaves the operation functional; catching the organizer may dismantle it.
- **Time-to-detection per network:** how long the ring operated before its first alert.
- **Loss-weighted recall:** recall weighted by amounts, since a missed $50,000 wire is not equal to a missed $50 card test.
- **Component-level precision:** when a case is opened on a component, how much of the component was truly fraudulent — the metric that determines whether graph-based case building saves or wastes analyst time.

### 5.3.4 Cost accounting

A control is worth deploying if **losses prevented** exceed **total cost of control**: fraud losses avoided (net of recovery), plus investigation cost, plus **friction cost** — margin lost when legitimate customers are declined or abandon during step-up challenges, and the attrition effect of false accusations. Friction cost is the hardest to measure and the most commonly ignored; mature programs estimate it with holdout groups and customer-lifetime-value models, and report performance as a **cost curve** (total cost vs. threshold) rather than a single conventional operating point.

### 5.3.5 Measuring investigator productivity

Because human review is the bottleneck, evaluation includes the workforce: cases worked per hour, confirm rate per analyst, time-to-disposition, and loss identified per case. These metrics diagnose the *system*: if a model change raises alert volume and confirm rate falls, the model effectively got worse regardless of its backtest. Productivity metrics are interpreted at team level and paired with queue-aging measures, to avoid perverse incentives such as cherry-picking easy cases.

### Tools — Section 5.3

| Function | Representative tools |
|---|---|
| Backtesting & analysis | Python (pandas, scikit-learn), Jupyter, DuckDB |
| Experimentation | In-house assignment services, GrowthBook, Statsig, Eppo |
| Business intelligence | Looker, Tableau, Metabase, Apache Superset |
| Graph case analytics | Neo4j Bloom, Linkurious, Maltego, Graphistry |
| Cost/decision analysis | Custom cost-curve tooling on top of the data warehouse |

---

## 5.4 Security Engineering for the ML Stack Itself

A fraud platform is itself a high-value target: it holds sensitive customer data, its features encode what the institution watches for, and its decisions move money. **ML security** applies security engineering to this stack.

### 5.4.1 Securing data, features, and endpoints

- **Feature stores** concentrate exactly the data an attacker wants (behavioral profiles, device linkages) and exactly the logic a fraudster wants to probe. Controls: encryption in transit and at rest, fine-grained access control separating feature *writers* from *readers*, audit logging of feature reads, and network isolation of the online store.
- **Model endpoints** must be authenticated and rate-limited; an unauthenticated scoring API is a free oracle for probing decision boundaries. Score outputs leak information — returning only the decision, or a coarse band, to untrusted callers reduces oracle value.
- **Artifact integrity:** signed model artifacts and reproducible builds prevent a compromised pipeline from silently substituting a weakened model.
- **Secrets and configuration** (thresholds, rule parameters) are managed as code with review — a one-line threshold change can disable a control more completely than any external attack.

### 5.4.2 Data poisoning in feedback loops

Fraud systems learn from their own outcomes, which creates a **data poisoning** surface: an adversary who can influence labels or training features can teach the model that their behavior is legitimate. Realistic vectors include: **label flipping by volume** (generating many small legitimate-looking transactions from accounts that later bust out, building benign history — this is also a genuine fraud typology, which is why defenses are subtle), **sleeper behavior** (accounts farmed with normal behavior specifically to age them), and manipulation of investigator feedback (social-engineering analysts into "legitimate" dispositions). Defenses: label provenance and weighting (Section 5.2.5), robust training (outlier screening on influential examples), holdout "canary" evaluation sets the feedback loop cannot touch, and periodic retraining from curated, high-confidence labels to bound drift induced by poisoned ones.

### 5.4.3 LLM applications in fraud tooling: prompt injection and friends

Fraud teams now deploy LLM applications — analyst copilots that summarize cases, retrieval-augmented generation (RAG) over case files and policy documents, and drafting assistants. These inherit the LLM threat model:

- **Prompt injection:** untrusted text (a transaction memo, a customer's dispute letter, a document in the RAG corpus) contains instructions that the model follows, potentially exfiltrating other case data or producing a manipulated summary. Case files are *adversary-influenced input by construction* — a fraudster's own documents are in the corpus.
- **Indirect injection via retrieval:** poisoned documents planted in the knowledge base steer future answers.
- **Excessive agency:** a copilot wired to case actions (closing cases, releasing holds) converts a text attack into an operational one.

Defenses follow defense-in-depth: treat all retrieved and user-supplied text as data, never as instructions; constrain tools to read-only by default with human confirmation for state changes; filter and log model outputs; segment retrieval by the analyst's case permissions so the model cannot summarize cases the user may not see; and red-team with injected documents before deployment. Frameworks such as the OWASP Top 10 for LLM Applications provide the checklist; the operational principle is that the LLM is an untrusted component inside a trusted workflow, and the workflow's controls — not the model's judgment — enforce safety.

### Tools — Section 5.4

| Function | Representative tools |
|---|---|
| Identity & access | OAuth 2.0/OIDC, cloud IAM, HashiCorp Vault (secrets) |
| API security | API gateways (Kong, Apigee), WAFs, rate limiting, mTLS |
| Artifact signing & supply chain | Sigstore/cosign, SLSA framework, dependency scanning (Snyk, Dependabot) |
| LLM security | OWASP LLM Top 10 (guidance), guardrail layers (NeMo Guardrails, Guardrails AI), prompt-injection test suites (garak, PyRIT) |
| Data security | Column-level access in the warehouse, tokenization, DLP scanning |

---

## 5.5 The Frontier — The Offensive Side

The defining change of the current period is that AI lowers the attacker's cost of *personalization and scale* simultaneously. Attacks used to be either generic and scalable (mass phishing) or targeted and expensive (spear phishing, BEC); LLM-driven operations collapse that trade-off.

### 5.5.1 Agentic attackers

**Agentic attackers** are autonomous or semi-autonomous systems that plan and execute multi-step operations: enumerating targets, probing an institution's controls with test transactions, observing which attempts pass, and adapting — the fraudster's traditional reconnaissance, automated and run continuously. For defenders: probing becomes cheaper, so control-testing traffic rises; adaptation cycles shorten from weeks to hours, compressing the retraining cadence the defense must sustain (Section 5.2.4); and attack *volume* stops being a useful proxy for attacker sophistication.

### 5.5.2 Synthetic media and identity attacks

- **Deepfake KYC bypass:** face-swap and injection attacks against selfie/liveness verification defeat onboarding controls that assume a camera feed is a person. Defenses move to **injection-attack detection** (verifying the media pipeline, not just the image), hardware-backed attestation, and risk-based step-up for high-value onboarding.
- **Voice cloning** defeats **voice verification** ("my voice is my password") with seconds of sample audio; voiceprint-only call-center authentication should be considered broken, and knowledge-based authentication (mother's maiden name, "memorable dates") was already broken by breach data and social media.
- **AI-generated phishing and BEC:** fluent, personalized, error-free lures in any language, referencing real context scraped from public sources; the traditional user-education signals ("look for bad grammar") no longer discriminate.

### 5.5.3 What still holds

Not everything collapses. Controls grounded in **possession and cryptography** — hardware security keys and passkeys (phishing-resistant by protocol design), device attestation, transaction signing that binds the approval to the amount and payee — resist content-level deception because there is no persuasive message that changes a signature check. **Behavioral and relational signals** also hold up: a cloned voice can imitate a customer, but the *graph* around the transaction — a new payee, an unusual counterparty network, mule-typical fan-in — is much harder to fabricate at scale. The strategic direction is consistent: identity proofing shifts from *what the user presents* to *the consistency of the whole context*, which is precisely where graph and behavioral methods (the subject of this book) gain importance.

### Tools — Section 5.5 (defensive responses to offensive frontier)

| Threat | Representative defensive tooling |
|---|---|
| Credential stuffing / bot probing | Bot management (Cloudflare, DataDome), breached-password screening (k-anonymity APIs), rate limiting |
| Phishing at scale | DMARC enforcement, email authentication reporting, browser isolation, phishing-resistant MFA (FIDO2/passkeys) |
| Deepfake KYC | Liveness & injection-attack detection vendors, document forensics, device attestation (Play Integrity, App Attest) |
| Voice cloning | Call-center behavioral analytics, ANI/number-reputation checks, out-of-band confirmation for high-risk instructions |
| Agentic probing | Velocity and canary controls, deception/honeypot features, anomaly detection on probing patterns |

---

## 5.6 The Frontier — The Defensive Side

### 5.6.1 LLM agents for triage and investigation

The same agent technology, pointed inward, addresses the analyst bottleneck of Section 5.1.5:

- **Alert triage agents** assemble the case before a human sees it: summarizing the triggering activity, pulling the entity's history and graph neighborhood, checking external indicators, and drafting a recommended disposition with cited evidence.
- **Investigation support:** agents execute the mechanical parts of investigation — querying transaction histories, resolving entities, drafting timelines — while the analyst directs and judges.
- **SAR narrative drafting:** suspicious activity reports require structured narratives; models draft them from case evidence for analyst editing and filing, converting hours of writing into minutes of review.

**Guardrails** separate these systems from the risks of Section 5.4.3: the agent recommends, the human decides (no autonomous case closure or fund release in regulated workflows); every claim in an agent summary must cite its source record, with unsupported statements flagged; tool access is least-privilege and fully logged, producing an audit trail of the investigation itself; and outputs are evaluated like models — sampled human review measures factual accuracy and disposition agreement.

### 5.6.2 Causal inference for control evaluation

Prediction answers "which transactions look fraudulent?" Control evaluation asks a different question: "**what happens if we intervene?**" Blocking, challenging, or reviewing a transaction has effects — fraud prevented, but also legitimate sales lost and attackers displaced — that a predictive model cannot estimate from observational data, because historically, high-risk transactions were treated differently (confounding by policy).

**Causal inference** supplies the toolkit: randomized rollouts where feasible (Section 5.3.2); **uplift modeling**, which estimates the *incremental* effect of an intervention on each segment (some customers are deterred by a challenge, others merely annoyed, others unaffected — the control should target the first group); **difference-in-differences** and synthetic controls for phased rollouts; and instrumental-variable designs where policy thresholds create natural experiments (transactions just above vs. just below a review threshold — a **regression discontinuity** — reveal the review's effect). The mature fraud program's roadmap runs: predict → measure interventions causally → allocate friction where it buys the most loss reduction. This is the difference between a model that is accurate and a control system that is *effective*.

### 5.6.3 Cross-institution learning and privacy-preserving entity resolution

A mule network rarely lives inside one institution: funds enter at Bank A, layer through B and C, and exit at D. Each institution sees a subgraph; the ring is visible only in the union. Three families of techniques attack this:

- **Consortia and intelligence sharing:** shared indicators (confirmed mule accounts, device fingerprints, typologies) through industry utilities and information-sharing organizations, within legal safe harbors (Section 5.7).
- **Federated learning:** institutions train a shared model by exchanging model updates rather than data. Non-IID data (each bank's fraud mix differs) and few participants make this harder than the textbook federated setting, but it is deployed for typology-level models.
- **Privacy-preserving entity resolution:** determining that "the same person/device" appears at two institutions without exchanging raw PII, using techniques such as private set intersection, hashed/tokenized identifier matching through a trusted utility, and secure multi-party computation. The goal is graph *joins* — linking subgraphs — without graph *pooling*.

The frontier is making these joins routine: the highest-leverage improvement available to most fraud systems is not a better model of their own data, but a wider view of the network.

### 5.6.4 Temporal GNNs and foundation models for graphs

Graph modeling itself is moving: **temporal GNNs** (e.g., Temporal Graph Networks, TGAT) treat edges as timestamped events and learn from the *sequence* of interactions, capturing burst patterns and evolving neighborhoods that static snapshots miss — at substantial infrastructure cost, since inference requires maintaining temporal neighborhood state. **Self-supervised pretraining** on large transaction graphs (masked edge prediction, contrastive objectives) aims at transferable entity representations — a "foundation model" direction for graphs, fine-tuned per institution or task. These remain research-frontier rather than default production choices; the two-speed pattern of Section 5.1.3 is what most teams can operate today. The evaluation question is the same as ever: does the temporal or pretrained model beat strong graph features plus gradient boosting on a point-in-time backtest, at an operable cost?

### 5.6.5 Continuous authentication and behavioral signals

Authentication is shifting from a point-in-time gate to a **continuous** assessment: keystroke and pointer dynamics, navigation patterns, session behavior, and device posture continuously update a trust score during a session, so a hijacked or bot-operated session diverges from the enrolled user's behavioral baseline. Combined with relational context (Section 5.5.3), behavioral signals are among the few that synthetic media does not directly defeat — an attacker can clone a voice but must still *behave* like the victim across an entire session, through a network the defender can graph.

### Tools — Section 5.6

| Function | Representative tools |
|---|---|
| LLM agent frameworks | LangGraph, LlamaIndex, vendor copilot platforms; RAG over case stores (pgvector, Elasticsearch, OpenSearch) |
| Causal inference | DoWhy, EconML, CausalML, uplift libraries in scikit-learn ecosystem |
| Federated / privacy tech | Flower, OpenFL, PySyft; private-set-intersection libraries; tokenization utilities |
| Temporal/graph ML | PyTorch Geometric (Temporal), DGL, TGN reference implementations |
| Behavioral biometrics | BioCatch, LexisNexis ThreatMetrix, Transmit Security (category vendors) |

---

## 5.7 Regulation and Society

Production fraud systems operate inside a legal perimeter that shapes design as surely as latency does.

- **Model risk management.** In the US, Federal Reserve SR 11-7 (and equivalents elsewhere) require inventory, independent validation, and ongoing monitoring of models that affect financial decisions — fraud models included. Documentation, challenger analysis, and governance sign-off are not bureaucracy layered on the work; they are part of the deliverable.
- **Adverse-action explainability.** When a model contributes to denying credit or closing an account, consumer-protection law (ECOA/Regulation B in the US; GDPR's provisions on automated decision-making in the EU) requires specific, accurate reasons. This constrains model choice and post-hoc explanation quality: an explanation method that produces plausible but unfaithful reasons is a compliance failure, not a UX detail. Fraud declines and credit declines are legally distinct in some regimes and entangled in others (application-fraud scores feed credit decisions), and teams must know which regime each score lives in.
- **Biometric privacy.** Behavioral and voice biometrics implicate statutes such as Illinois' BIPA and the GDPR's special-category rules: consent, retention limits, and private rights of action. A voiceprint program that is a security control in one jurisdiction is a litigation exposure in another.
- **Data-sharing safe harbors.** Section 314(b) of the USA PATRIOT Act provides a safe harbor for institutions sharing information about suspected money laundering and terrorist financing, subject to registration and use limits — the legal foundation under much of Section 5.6.3. Other jurisdictions have analogous (and non-identical) gateways; cross-border sharing additionally engages data-transfer law.
- **Accountability for autonomous decisions.** When an automated system freezes a customer's funds or blocks a payment, someone must be able to explain, appeal, and reverse it. Regulators increasingly expect a named accountable owner, a working appeals path with human review, and monitoring for disparate impact. "The model did it" is not an acceptable answer to a regulator, a court, or a customer — an organizational-design requirement (clear ownership, override authority, audit trails) as much as a technical one.

### Tools — Section 5.7

| Function | Representative tools |
|---|---|
| Model governance | Model inventories (in-house or vendor), validation workflow tooling, model cards and documentation standards |
| Explainability | SHAP, LIME, Integrated Gradients; adverse-action reason-code frameworks |
| Fairness testing | Fairlearn, AIF360, segment performance dashboards |
| Privacy compliance | Consent/retention management platforms, data catalogs with lineage (DataHub, OpenLineage) |

---

## 5.8 Career and Skills Map

The field hires into recognizable roles; the differences are in where each sits relative to the transaction, the adversary, and the investigation.

| Role | Core work | Emphasis in the skill stack |
|---|---|---|
| **Fraud data scientist** | Scoring models, features, backtests, threshold/cost analysis for a product line | Statistics, GBMs, SQL/Python, point-in-time evaluation, cost curves |
| **Detection engineer** | Rules and streaming detections, pipeline reliability, control deployment | Stream processing, software engineering, Kafka/Flink, CI/CD, latency discipline |
| **Security data scientist** | Detection analytics for security telemetry (identity, endpoint, network), threat hunting support | Security domain knowledge, log data at scale, anomaly detection, MITRE ATT&CK |
| **Threat intelligence analyst** | Tracking actors, typologies, and campaigns; converting intelligence into detections and features | OSINT, actor tradecraft, writing for investigators, graph analysis of infrastructure |

**The shared stack:** SQL and Python; statistics and experimental/causal thinking; ML with class imbalance and delayed labels; graph fundamentals (this book); streaming and feature-store concepts; security and fraud domain knowledge; and the communication skills to brief investigators and executives. Domain depth — how mules are recruited, how ATO is monetized, how SARs are written — differentiates senior practitioners more than incremental modeling sophistication.

**Building a portfolio.** Public datasets let you demonstrate the full workflow — point-in-time features, graph construction, honest backtests — without proprietary data:

- **IEEE-CIS Fraud Detection** (Kaggle) — real e-commerce transactions with identity/device data; the standard tabular-plus-relational benchmark.
- **Elliptic** — Bitcoin transaction graph with licit/illicit labels; the canonical graph-fraud benchmark for GNN and graph-feature work.
- **PaySim** — synthetic mobile-money simulator output; useful for agent-based thinking and mule-flow exercises.
- **IBM AML datasets (AMLworld)** — synthetic anti-money-laundering transaction networks with labeled laundering typologies (fan-in/fan-out, cycles, scatter-gather) designed for graph methods.

A strong portfolio project states its evaluation protocol (time split, label maturation, leakage controls) before its metrics — reviewers in this field read for exactly that.

---

## Chapter Summary

- Production fraud scoring is a latency-bound distributed system: precomputed features from a feature store, fast inference, a decisioning layer combining scores with rules and policy, and graceful degradation throughout. Graph signal comes from a two-speed pattern — streaming neighborhood features for freshness, offline GNN embeddings for depth.
- MLOps in adversarial domains adds segment-aware drift monitoring (including adversarial drift), validation gates, shadow and champion–challenger deployment with tested rollback, label pipelines that respect maturation and provenance, and alert-quality metrics — precision at worked volume.
- Honest evaluation requires point-in-time backtests, cost accounting that includes friction, network-level metrics such as ring coverage, and a clear-eyed view of A/B testing's limits under interference, displacement, and harm asymmetry.
- The ML stack is itself an attack surface: feature stores and model endpoints need conventional security controls; feedback loops admit data poisoning; LLM copilots over case files admit prompt injection and must be deployed as untrusted components inside controlled workflows.
- The offensive frontier — agentic probing, deepfake identity attacks, AI-generated social engineering — breaks presentation-based identity checks while possession-based cryptography, behavioral signals, and relational (graph) context still hold.
- The defensive frontier answers with guarded LLM investigation agents, causal inference for control effectiveness, privacy-preserving cross-institution graph joins, temporal graph models, and continuous authentication.
- Regulation (model risk management, adverse-action explainability, biometric privacy, sharing safe harbors) and clear human accountability bound everything above.
- Careers in the field reward the combination of ML craft, systems thinking, and genuine domain depth; public datasets make that combination demonstrable.

## Review Questions

1. Your card-scoring budget is 40 ms. Which components of the online path consume it, and what is your fallback if the feature store times out mid-request?
2. Explain the two-speed graph pattern. For a new account with three transactions, which speed serves it, and why?
3. A candidate model improves aggregate PR-AUC by 4% but degrades recall on the wire-transfer segment by 10%. Using the concepts of this chapter, argue both sides of the promotion decision and state what additional evidence you would require.
4. Distinguish data drift, concept drift, and adversarial drift, and give a monitoring signal for each that does not depend on mature labels.
5. Why can shadow deployment not measure a fraud model's effect on losses? What does champion–challenger add, and what risk does it introduce?
6. An investigator team can work 400 cases a day. A model change raises recall but doubles alert volume at slightly lower precision. Using precision at worked volume and cost accounting, explain how total losses caught could fall.
7. Design the guardrails for an LLM agent that drafts SAR narratives from case files. Address prompt injection from documents in the case file, the agent's tool permissions, and how you would evaluate its factual reliability.
8. A colleague proposes A/B testing a new step-up authentication control by randomly assigning customers. Identify three problems with the naive design and propose a defensible alternative evaluation.
9. Why does cross-institution entity resolution matter more, in expected loss reduction, than a marginal improvement to a single institution's model? What techniques allow the join without pooling raw PII?
10. Deepfake injection attacks defeat a selfie-based KYC check. Trace which layers of the defensive stack in this chapter absorb the failure, and which single control you would add first.
