# Chapter 2 — Financial Fraud: Typologies, Detection, and Control

## Learning Objectives

After completing this chapter, you will be able to:

1. Distinguish fraud from error and abuse, and explain the fraud triangle and the economics driving fraudsters' choice of typology.
2. Classify a fraud event by actor (internal vs. external), by relationship to the account (first-party vs. third-party), and by mechanism.
3. Describe how each major typology is executed and identify the preventive, detective, and corrective controls that apply.
4. Explain why authorized push payment (APP) fraud defeats authentication-based controls and how reimbursement regimes are reshaping liability.
5. Outline the AML framework (KYC/CDD, transaction monitoring, SAR filing, sanctions screening) and the role of money mules.
6. Design a detection stack combining rules, supervised and unsupervised ML, behavioral analytics, and entity resolution, within realistic alert-volume and investigator-capacity constraints.
7. Diagnose fraud modeling's data problems — label delay, reject inference, adversarial drift, feedback loops, leakage — and choose metrics and validation schemes that survive them.
8. Describe the governance obligations on production fraud models: model risk management, explainability for adverse action, and fairness.

---

## 2.1 Foundations: What Fraud Is and Why It Happens

### 2.1.1 Definitions

**Fraud** is a deliberate deception, made for personal or financial gain, that causes or is intended to cause loss to another party. Two neighboring concepts must be separated from it, because each demands a different control:

- **Error** is unintentional — a mistyped amount, a duplicate posting. Errors are fixed by process improvement and reconciliation, not investigation.
- **Abuse** exploits a legitimate entitlement beyond its intended use — a customer who wears a purchase once and returns it as "defective." The remedy is policy design and friction rather than prosecution.
- **Fraud** requires *intent* and *deception*. A chargeback filed on a purchase the cardholder actually made is fraud if the claim is knowingly false — the industry calls it **friendly fraud** (§2.2.4).

Two classification axes determine almost everything about detection. On the **actor** axis, **internal fraud** is committed by employees, contractors, or agents — embezzlement, data theft, record manipulation, collusion. It is rarer than **external fraud** (customers, applicants, organized crime) but runs longer before detection and abuses privileged access, so losses per scheme are high: the Association of Certified Fraud Examiners (ACFE) finds occupational fraud schemes run a median of about 12 months before detection, and estimates organizations lose roughly 5% of revenue to fraud each year. On the **party** axis:

- **Third-party fraud**: the perpetrator impersonates or uses a genuine customer's identity. The victim exists, will notice eventually, and will report — generating labels.
- **First-party fraud**: the perpetrator *is* the genuine customer, acting under their own true identity with intent to deceive or default. There is no victim to report it; the loss surfaces as a credit loss and is frequently misclassified as ordinary default, corrupting training labels (§2.9).

### 2.1.2 The Fraud Triangle

Criminologist Donald Cressey's **fraud triangle** (1950s, from interviews with embezzlers) holds that fraud occurs when three conditions coincide:

1. **Pressure** (or incentive) — a financial problem the person cannot share or solve legitimately: debt, addiction, a lifestyle to maintain, a sales target to hit.
2. **Opportunity** — a perceived gap in controls: the act can be committed and concealed. This is the only leg an institution directly controls.
3. **Rationalization** — the internal story that makes the act acceptable: "the company owes me," "it's a loan, I'll pay it back," "everyone does it."

The triangle maps most cleanly onto internal and first-party fraud; for external organized fraud, "pressure" is better read as profit motive and rationalization is often absent — professional fraud is a business, not a moral crisis. Modern extensions add a fourth element, **capability** (the "fraud diamond"): the skills, access, and nerve to sustain a scheme. The operational lesson survives all versions: you cannot reliably change an attacker's motives, but you *can* shrink opportunity — through segregation of duties, least-privilege access, dual authorization, audit trails, and detection that raises the perceived probability of capture. Deterrence research adds that the *certainty* of detection deters more than the *severity* of punishment.

![Figure 2.1 — The fraud triangle: pressure (or incentive), opportunity, and rationalization must coincide; opportunity is the only leg an institution directly controls.](../images/fraud-triangle.png)

*Figure 2.1 — The fraud triangle. Fraud occurs when pressure, opportunity, and rationalization coincide (Cressey, 1950s); opportunity is the only leg an institution directly controls, so shrink it — and certainty of detection deters more than severity of punishment. Generated by `code/chapter2_figures.py`.*

### 2.1.3 The Economics of Fraud

Fraud is an industry with supply chains, and its typology shifts are rational responses to changes in return on investment. A fraud operation maximizes roughly:

> **Expected profit = (probability of success × value extracted) − (cost of inputs + probability of capture × cost of capture)**

Every control in this chapter moves one term of that equation: lowering success probability (authentication, verification), lowering extractable value (limits, holds), raising input costs (making clean identities and aged accounts more expensive), or raising capture risk (monitoring, intelligence sharing, prosecution). The input side is a real market: breached credentials sell for cents to a few dollars per record; "fullz" (complete identity packages) for tens of dollars; aged synthetic identities and mule accounts for hundreds. **Fraud-as-a-service** — phishing kits, CAPTCHA-solving farms, bulletproof hosting, cash-out networks — lets low-skill actors rent capability that once required expertise.

The consequence is displacement: a single control improvement rarely eliminates fraud. When EMV chip cards made counterfeit card-present fraud unprofitable, volume migrated to card-not-present (CNP) channels; as CNP controls tightened, volume migrated to account takeover and then to scams, where the *customer* is the compromised component. Practitioners call this the **balloon effect**: squeeze one part of the system and activity bulges elsewhere. A strategy that reports victory on one typology without watching adjacent ones measures displacement, not reduction. A corollary: *friction placement* is an economic weapon — controls cheap for genuine users and expensive for attackers (device binding, behavioral signals) outperform controls that tax everyone equally (blanket step-up challenges), which erode conversion while attackers route around them.

#### Reading the formula through a fraud model

The formula is the *attacker's* profit-and-loss statement. A machine learning fraud model — one that outputs $\hat{p} = P(\text{fraud} \mid \text{features})$, with transaction **amount** among its inputs — is the defender's instrument for moving its terms. Reading the equation term by term, from the model's seat, shows both what the model does and what it cannot do.

**Value extracted** is, to first approximation, the amount: what the attacker can cash out, resell, or launder, minus the haircut taken by mules and cash-out networks. Crucially, the attacker *chooses* the amount. **Probability of success** is the probability the attempt is not blocked — and this is the term the defender controls most directly, because policy on the model score sets it: score above the threshold and the transaction is declined or stepped up, so for that attempt the probability of success collapses toward zero. The attacker therefore faces a trade-off *inside the formula*: raising the amount raises value extracted, but amount is also a model input, and larger, more anomalous amounts tend to score higher and be blocked more often, lowering the probability of success. The profit-maximizing amount is usually interior — large enough to be worth the input costs, small enough to pass — which is why fraud so often clusters just below limits, review thresholds, and round-number triggers, and why **card testing** exists: tiny transactions are cheap probes that map out the probability of success as a function of amount and features before the real attempt. When you see amount distributions in fraud data with suspicious mass below a threshold, you are looking at attackers solving this equation against your model.

**Cost of inputs** is what the attempt cost to mount: the stolen card or credential, the mule account, the device, the aged synthetic identity. The model sees shadows of this term — device age, account tenure, velocity, geo and behavioral mismatch are all proxies for how much the attacker had to spend to look legitimate — but the model does not set the price. Identity proofing, device binding, and tokenization do: tokenization, for instance, attacks this term by making a stolen card number worthless as an input, whatever the model scores it. **Probability of capture** is the chance the attempt is later detected, investigated, and attributed — post-transaction monitoring, case work, intelligence sharing, law-enforcement referral. Note the subtlety for modelers: the model's training labels *are* captures. Fraud that was never detected is labeled legitimate, so the model learns $P(\text{detected fraud} \mid \text{features})$, conditioned on the capture process (§2.9.3); raising the probability of capture improves deterrence and label quality at the same time. **Cost of capture** — account closure, blacklisting across consortia, prosecution — is usually large but multiplied by a very small probability, which is why fraud persists despite severe nominal penalties: as in deterrence theory generally, raising the *certainty* of capture moves behavior more than raising its severity.

A worked example makes the levers concrete. Suppose a cash-out attempt extracts $500, succeeds with probability 0.8 against current controls, costs $30 in inputs (stolen credentials plus a mule's cut), and carries a 2% capture probability against a $5,000 capture cost. Expected profit is $(0.8 \times 500) - (30 + 0.02 \times 5000) = 400 - 130 = \$270$ per attempt — a healthy business, and one that scales. Now move terms one at a time. A step-up challenge the attacker usually fails drops the probability of success to 0.3: expected profit falls to $150 - 130 = \$20$, barely worth the effort. Better post-transaction detection raising capture probability to 10% makes it $150 - (30 + 500) < 0$: the rational attacker abandons this channel — and, per the balloon effect, looks for one where the equation is still positive. Deterrence is exactly this: not catching everyone, but pushing expected profit to zero or below for the marginal attacker.

The defender has a mirror-image equation, and it is where amount does its second job. Blocking or stepping up a transaction is worthwhile when the expected loss prevented exceeds the expected cost of being wrong:

> **Act if $\hat{p} \times \text{amount} \times \text{loss-given-fraud} > (1 - \hat{p}) \times \text{cost of a false decline} + \text{review cost}$**

Amount enters multiplicatively on the loss side, so the right score threshold *falls as amount rises*: a 2% fraud probability on a $10,000 transaction is $200 of expected loss and deserves intervention, while a 20% probability on a $5 transaction is $1 and usually does not. A single amount-blind threshold is therefore economically wrong in both directions — too lax on large transactions, too aggressive on small ones — which is the formal basis for the cost-sensitive evaluation and value detection rate of §2.9.6. It also explains a feature-engineering staple: amount-relative features (amount versus this customer's history, amount versus the account's limit) carry signal precisely because both sides of the equation are optimizing over amount.

The strategic lesson is about scope. The model, through policy, directly moves only two terms — probability of success and, via investigation prioritization, probability of capture. It does not change value extracted (limits, holds, and payout delays do) or input costs (identity, device, and credential controls do). A program that only improves the model squeezes one term of the attacker's equation and invites re-optimization around it — different amounts, different channels, different typologies — which is the economic engine behind adversarial drift (§2.9.4). Mature fraud strategy works all four terms at once and measures success by the attacker's expected profit, not by any single model's AUC.

![Figure 2.2 — The attacker's expected profit per attempt in the worked example: $270 baseline, $20 after a step-up challenge drops success from 0.8 to 0.3, and −$380 once better detection raises capture from 2% to 10%.](../images/attacker-economics.png)

*Figure 2.2 — Moving the attacker's equation. The worked example: expected profit falls from $270 to $20 when a step-up challenge drops the probability of success to 0.3, and below zero (−$380) when capture probability rises to 10% — the rational attacker abandons the channel and displaces to another (the balloon effect). Generated by `code/chapter2_figures.py`.*

### 2.1.4 Tools and Resources: Foundations

| Resource | What it provides |
|---|---|
| ACFE *Report to the Nations* | Biennial survey data on occupational fraud: scheme types, durations, detection methods, losses |
| FraudClassifier (promoted by the U.S. Federal Reserve) | Shared event-classification model for consistent fraud categorization, benchmarking, and sharing |
| FS-ISAC | Financial Services Information Sharing and Analysis Center — threat and fraud intelligence sharing (§2.10.4) |
| Internal audit / SOX control testing | Framework within which internal-fraud prevention (segregation of duties, access reviews) is operated and evidenced |

---

## 2.2 Payment and Card Fraud

Card fraud is the oldest electronic-payment typology and still the highest-volume. It runs through the **four-party model**: the **cardholder** buys from a **merchant**, whose **acquirer** submits the transaction via the card **network** (Visa, Mastercard, others) to the **issuer** holding the cardholder's account, which makes the approve/decline decision in well under a second.

### 2.2.1 Card-Present Fraud, Skimming, and Shimming

Counterfeit card-present fraud depended on the magnetic stripe, whose data is static and trivially cloned. **Skimming** fits a device over (or inside) an ATM or fuel-pump card slot to read the stripe, paired with a hidden camera or fake keypad overlay to capture the PIN. **Shimming** inserts a paper-thin device into a chip-card slot to intercept chip–terminal communication; it cannot clone the chip's cryptographic capability, but harvested data can be replayed in channels that fall back to weaker authentication — which is why fallback management matters.

The structural fix was **EMV** (Europay, Mastercard, Visa): the chip generates a one-time cryptogram per transaction, so intercepted data cannot be replayed into a working counterfeit chip card. After the 2015 U.S. liability shift, networks reported counterfeit card-present fraud declines on the order of 70–80%+ at chip-enabled merchants — and, as §2.1.3 predicts, fraud migrated to CNP rather than disappearing.

### 2.2.2 Card-Not-Present (CNP) Fraud

In **CNP** transactions — e-commerce, mail/telephone order — the attacker needs only the card number, expiry, CVV, and billing details, all bulk commodities from breaches. CNP is now the dominant card typology in every EMV-mature market. Its industrial workflow includes:

- **Card testing**: bots submit micro-transactions ($0 authorization checks, tiny donations) against lists of stolen numbers to learn which are live before monetizing the survivors. The signature is velocity: many cards, one merchant or one device/IP, small amounts, high decline rates. It is also a leading indicator that a merchant's checkout has been adopted as a testing venue.
- **Enumeration attacks**: systematically guessing missing card fields against merchants whose error responses leak which field failed.
- **Triangulation fraud**: the fraudster poses as a marketplace seller, takes a genuine buyer's money, and fulfills the order with a *stolen* card shipped to the buyer — laundering the stolen card through an apparently legitimate sale.

### 2.2.3 Controls: Tokenization, EMV, and 3-D Secure

- **Tokenization** replaces the primary account number (PAN) with a surrogate token worthless outside its assigned domain. **Network tokens** (Visa Token Service, Mastercard MDES) bind a token to a device or merchant, carry EMV-like cryptograms, and update automatically on reissue — reducing both breach value and false declines. Apple Pay and Google Pay are tokenization deployments: the merchant never sees the PAN.
- **EMV** secures the card-present channel with dynamic cryptograms (§2.2.1); contactless uses the same chip cryptography over NFC.
- **3-D Secure 2 (3DS2)** is the CNP authentication protocol (Visa Secure, Mastercard Identity Check). The issuer receives rich context — device, shipping address, account history — and applies **risk-based authentication**: most transactions pass *frictionlessly* on that data; only the riskiest fraction are **challenged** (one-time passcode, banking-app confirmation). 3DS2's second function is the **liability shift**: a merchant that authenticates a transaction generally shifts fraud-chargeback liability to the issuer, which drives adoption as much as detection does.

### 2.2.4 Chargebacks and the Dispute Ecosystem

A **chargeback** is a forced reversal by the issuer on the cardholder's behalf, pulling funds from the merchant's acquirer. Chargebacks are the consumer-protection backbone of card payments — and, for the data scientist, the most important *label source* in card fraud (§2.9.1). They are categorized by **reason codes** (e.g., Visa's 10.x fraud family and 13.x consumer-dispute family; Mastercard's 48xx series), and the code matters because identical losses arise from different causes:

- **True (third-party) fraud** — the cardholder did not participate.
- **Friendly fraud** (first-party misuse) — the cardholder, or a family member ("family fraud"), made the purchase and later disputes it: buyer's remorse, a forgotten subscription, an unrecognized descriptor, or deliberate abuse. Industry estimates routinely attribute a majority of e-commerce chargebacks to first-party misuse rather than stolen cards, though the share varies widely by merchant category.
- **Merchant error** — duplicate charges, cancelled-but-billed subscriptions, defective goods: a consumer dispute, not fraud.

Merchants fight chargebacks through **representment**, submitting **compelling evidence** (login records, delivery confirmation, device match, prior undisputed transactions). Pre-dispute networks exchange data *before* a chargeback posts — deflecting disputes with recognizable transaction detail, or refunding proactively to avoid the chargeback's higher cost and its effect on the merchant's chargeback ratio, capped under monitoring programs such as Visa's VAMP (Visa Acquirer Monitoring Program).

### 2.2.5 Tools and Platforms: Payments

| Tool / platform | Role |
|---|---|
| Issuer authorization systems (e.g., TSYS, FIS, in-house platforms) | Real-time approve/decline decisioning applying issuer rules and scores |
| FICO Falcon | Long-dominant card-fraud scoring system used by many issuers, scoring transactions in the authorization stream |
| Visa Advanced Authorization / Visa Risk Manager | Network-side risk scoring and issuer rule tooling built on VisaNet data |
| Mastercard Decision Intelligence / Brighterion | Network-side AI scoring of authorization requests using cross-issuer data |
| 3-D Secure access control servers (e.g., CardinalCommerce) | Operate 3DS2 risk-based authentication and challenges |
| Ethoca (Mastercard) / Verifi (Visa) | Pre-dispute alert networks deflecting chargebacks via issuer–merchant data sharing and rapid refunds |
| Chargebacks911, Justt, Chargeflow | Merchant-side chargeback management: alerts, representment evidence assembly, dispute automation |

---

## 2.3 Account Takeover

**Account takeover (ATO)** is the use of a genuine customer's account by an unauthorized party. It is more dangerous per incident than card fraud because the attacker inherits the account's trust: saved payees, established devices, transaction history, and access to every product the customer holds — plus personal data usable against other institutions.

### 2.3.1 How ATO Is Executed

1. **Credential acquisition.** Breach corpora — billions of username/password pairs — are the raw material. **Credential stuffing** replays them automatically against a target login, exploiting password reuse; success rates are fractions of a percent per attempt, but inputs and attempts are both nearly free. **Phishing kits** — cloned login pages sold as a service — harvest credentials in real time; modern **adversary-in-the-middle (AiTM)** kits proxy the genuine site and steal the authenticated **session cookie** too, defeating many MFA deployments. Infostealer malware harvests saved passwords and session tokens, sold as "logs."
2. **Authentication bypass.** Where MFA blocks the login, attackers escalate: **SIM swap** — socially engineering or bribing carrier staff to port the victim's number to an attacker SIM, intercepting SMS codes; **MFA fatigue** — spamming push approvals until the victim taps approve; help-desk social engineering to reset credentials or enroll a new device.
3. **Session hijacking and device spoofing.** Stolen session cookies, residential proxies (routing traffic through IPs in the victim's city), and **device spoofing** — emulators and fingerprint-randomization tools presenting a plausible "known device" — defeat device-recognition controls.
4. **Monetization.** Change contact details (locking the victim out of alerts), add a payee, drain balances, open credit products, or use the account as a mule (§2.6). The sequence *profile change → new payee → unusual amount* is the highest-signal detection window.

### 2.3.2 Layered Controls

No single control holds against this chain, so ATO defense is explicitly **layered**:

- **Breached-credential screening**: logins and password changes are checked against known-breached pairs; a match forces a reset, raising attacker input costs directly (§2.1.3).
- **Bot management**: distinguishing automated stuffing from human login via request patterns, TLS/browser fingerprinting, and JavaScript challenges.
- **Device intelligence**: persistent device recognition beyond cookies, so the monetization sequence is visible as a sequence.
- **Behavioral biometrics**: how the user types, swipes, and navigates, compared with their own history. Attackers operating an unfamiliar account behave measurably differently; bots differently again.
- **Step-up authentication**: risk-triggered escalation — passkeys/WebAuthn, authenticator confirmation — applied at sensitive moments (payee addition, contact change) rather than uniformly.
- **Post-login monitoring**: detection does not end at the login event; session-level scoring watches for the monetization sequence.

### 2.3.3 Tools and Platforms: ATO

| Tool / platform | Role |
|---|---|
| Shape Security (F5) | Bot management and credential-stuffing defense, built originally for exactly this problem |
| DataDome | Real-time bot detection for web and mobile APIs, widely used on login and checkout endpoints |
| HUMAN Security (formerly PerimeterX) | Bot mitigation and client-side attack detection |
| SpyCloud / Enzoic | Breached-credential screening against breach corpora |
| LexisNexis ThreatMetrix (Digital Identity Network) | Device intelligence and digital-identity risk assessment shared across an institutional consortium |
| BioCatch / Featurespace (Visa) | Behavioral biometrics: interaction patterns vs. the user's baseline and known fraudster profiles |
| Telesign / Prove | Phone-number intelligence: SIM-swap and porting signals, number tenure, identity-to-mobile binding |

---

## 2.4 Application and Identity Fraud

Card fraud and ATO attack accounts that exist. **Application fraud** attacks the front door: the account itself is opened under false pretenses, so the institution's own onboarding decision creates the exposure.

### 2.4.1 Synthetic Identity Fraud

A **synthetic identity** combines real and invented attributes — most commonly a real Social Security number (SSN) belonging to someone unlikely to monitor their credit (a child, an elderly person) with an invented name and date of birth. Construction is patient:

1. **Fabrication.** The combination is submitted to a lender. The first application is usually declined — but the inquiry itself causes the credit bureaus to create a *credit file* for the synthetic persona, because the SSN matches no existing file under that name.
2. **Aging.** The synthetic is added as an **authorized user** on a seasoned account (a service sold openly online), inheriting its history, or opens small secured accounts and pays them perfectly for months or years, accumulating a genuine-looking track record.
3. **Cultivation.** Limits grow; the synthetic behaves like a model customer — because, behaviorally, it is one.
4. **Bust-out.** In a coordinated window, the identity maxes every line and disappears. There is no victim to complain: the SSN holder may not discover the file for years, and the name and address are fiction.

The Federal Reserve and industry groups consistently identify synthetic fraud as among the fastest-growing and hardest-to-measure types, precisely because losses are booked as credit defaults rather than fraud. One structural countermeasure is the Social Security Administration's electronic Consent Based SSN Verification (eCBSV), which lets permitted institutions check whether an SSN/name/DOB combination matches SSA records — attacking the fabrication step directly. The general lesson: any single data source can be gamed over a long enough horizon, so identity proofing must combine *documentary* evidence, *database* corroboration, and *behavioral* consistency.

### 2.4.2 First-Party and Fabrication Fraud

**First-party fraud**: a real person applies under their true identity with no intention of repaying, or with materially false statements. Distinguishing strategic default from genuine hardship after the fact is one of the hardest labeling problems in consumer credit (§2.9). **Income and employment fabrication** — inflated salaries, invented employers (sometimes with a phone answered by an accomplice posing as HR), forged payslips and bank statements — is increasingly produced with consumer generative-AI tools, which has shifted document verification from visual inspection toward cryptographic and metadata checks.

### 2.4.3 Controls

- **Identity verification (IDV)**: checking application attributes against authoritative and consortium sources — credit-header data (name/address/DOB/SSN associations held by the bureaus), public records, phone and email tenure and reputation.
- **Document verification**: authenticating a government ID's security features, template, and data consistency (including MRZ/barcode cross-checks), increasingly including proof the document was physically present rather than a screen image or an injected video feed.
- **Liveness and biometric match**: confirming a live human is present (passive liveness is now standard) and that their face matches the document portrait — the control that raises impersonation costs most sharply, and the one now under active attack by deepfakes and camera-injection malware.
- **Consortium data**: shared negative files and cross-institution application-velocity data. A synthetic cultivated at five lenders simultaneously is invisible to each lender alone and obvious to the consortium.
- **Velocity and consistency rules**: many applications from one device, address, or phone; attributes mutating across applications; an SSN whose issuance predates the claimed birth year.

### 2.4.4 Tools and Platforms: Identity

| Tool / platform | Role |
|---|---|
| Socure | Digital identity verification and fraud prediction using ML over identity-graph and consortium signals |
| Mitek | Document verification (Mobile Verify) and biometric/liveness checks for onboarding |
| Jumio / Onfido (Entrust) / Veriff | IDV orchestration: document authentication plus selfie/liveness verification |
| Ekata (Mastercard) | Identity-data network: email/phone/address risk signals from consortium transaction data |
| LexisNexis Risk Solutions / TransUnion iovation / Experian (41st Parameter) | Device recognition, identity data, and application-fraud scoring from consortium databases |
| Early Warning | Bank-owned consortium: deposit-account history and identity data used at account opening |
| SSA eCBSV | Authoritative SSN/name/DOB match verification for permitted entities |
| CIFAS (UK) | Shared confirmed-fraud database checked at application |

---

## 2.5 Scams and Authorized Push Payment Fraud

### 2.5.1 The Social-Engineering Taxonomy

A **scam** inverts the fraud model: instead of defeating the institution's controls, the attacker defeats the *customer's judgment*, and the customer instructs a genuine payment through genuine channels. The major scripts:

- **Impersonation scams**: the attacker poses as the bank's fraud department ("your account is compromised — move your money to a safe account"), police, a tax authority, a utility, or a family member in distress. Authority plus urgency plus secrecy is the standard formula; the "safe account" is a mule account (§2.6).
- **Purchase scams**: goods advertised on social media or marketplaces that never arrive — the highest-volume, lowest-value category in UK statistics.
- **Investment scams and "pig butchering"** (*sha zhu pan*): a cultivated online relationship — often starting as a wrong-number text — gradually introduces a fraudulent crypto or forex platform showing fabricated gains. The victim deposits increasing sums over weeks or months; the "butchering" is the final extraction. Pig butchering industrialized romance and investment fraud into operations run from compounds in Southeast Asia, in many documented cases staffed by trafficked workers, with individual losses frequently in the hundreds of thousands of dollars.
- **Romance scams**: the relationship itself is the extraction mechanism (emergency loans, travel money, customs fees), without the investment-platform stage.
- **Business email compromise (BEC)**: a compromised or convincingly spoofed executive or supplier email instructs finance staff to pay an invoice to new bank details, or diverts an employee's payroll deposit. The FBI's Internet Crime Complaint Center (IC3) has reported BEC losses in the billions of dollars annually in recent years — among the costliest categories it tracks, because single corporate payments are large.

### 2.5.2 Why Authorization Defeats Authentication

**Authorized push payment (APP) fraud** is the loss category created when a victim is manipulated into instructing a payment to a fraudster-controlled account. Every control in §§2.2–2.4 answers the question *"is this really our customer, behaving normally?"* In APP fraud the answers are yes and mostly. The genuine customer, on their genuine device, passes step-up authentication and confirms — because they believe the caller's story. Authentication verifies *who* is acting; it cannot verify *whether they have been deceived about why*.

Detection therefore shifts to signals authentication ignores:

- **Payee novelty and context**: a first payment to a new payee, of a large round sum, minutes after an inbound phone call, with the banking app open during the call.
- **Behavioral tells**: hesitation, reading out instructions, and remote-access or screen-sharing software active on the device during the session — a strong scam indicator.
- **Payee-account risk**: the receiving account's profile — newly opened, mule-like (§2.6.2), or already flagged by other institutions. APP detection is inherently *two-sided*; the receiving bank sees the laundering half of the crime.
- **Confirmation of Payee (CoP)**: the UK scheme (with equivalents such as the EU's Verification of Payee) verifies before payment that the account name entered matches the name on the destination account, interrupting the "safe account" script — fraudsters' accounts are rarely held in the name they claim.

### 2.5.3 Friction by Design and Reimbursement Regimes

Because the victim must be interrupted mid-belief, APP control is partly a design discipline: **friction by design** inserts calibrated interruptions at the moment of payment — dynamic warnings naming the specific scam pattern the transaction matches ("banks never ask you to move money to a safe account"), cooling-off delays on first payments to new payees, and limits that require a staff conversation to raise. Generic warnings fail through habituation; warnings demonstrating *specific knowledge* of the customer's situation perform measurably better, and warning effectiveness is itself an experimentation program.

Liability is the other lever. Historically, authorized payments left losses with the victim. The UK's Payment Systems Regulator (PSR) changed the equilibrium: from **7 October 2024**, UK payment firms must reimburse APP victims up to **£85,000** per claim, with the cost **split 50/50 between the sending and receiving firms** (subject to a consumer standard of caution, protections for vulnerable customers, and an optional excess). The split is the mechanism-design point: it gives *receiving* banks — which onboard the mules and see the inbound flows — a direct financial incentive to detect them, aligning §2.5 with §2.6. UK APP losses fell in the rules' first period, though disentangling their effect from earlier measures (CoP, the voluntary Contingent Reimbursement Model code) is an active debate. The direction of travel is consistent internationally — the EU's Instant Payments Regulation introduces payee-name verification across euro instant payments: liability follows the parties best placed to prevent the loss.

### 2.5.4 Tools and Platforms: Scams and APP

| Tool / platform | Role |
|---|---|
| Confirmation of Payee (Pay.UK) / Verification of Payee (EU) | Pre-payment account-name matching that interrupts impersonation scripts |
| Featurespace ARIC Risk Hub (Visa) | Behavioral analytics scoring payments, including APP risk, from customer behavior profiles |
| BioCatch | Behavioral biometrics for scam signals: call-in-progress behavior, hesitation, remote-access presence |
| Callsign / Outseer | Risk-based authentication and scam-signal orchestration |
| Chainalysis / Elliptic / TRM Labs | Blockchain analytics: tracing scam proceeds through crypto off-ramps, central to pig-butchering investigation |

---

## 2.6 Money Laundering and Money Mules

Fraud creates proceeds; **money laundering** makes them usable. Laundering is a separate crime, a separate regulatory regime (AML), and — because it moves through accounts in patterns — one of the most graph-shaped problems in this book (Chapter 3).

### 2.6.1 The Three Stages

1. **Placement**: introducing criminal proceeds into the financial system — depositing cash, buying monetary instruments, paying stolen funds into a mule account. Exposure is highest here, closest to the origin.
2. **Layering**: obscuring the trail through complexity — rapid transfers between accounts and institutions, conversion into crypto or trade goods, shell companies, cross-border hops. Layering is where the graph explodes: many nodes, many edges, no economic purpose except distance from the source.
3. **Integration**: spending the distanced funds as apparently legitimate wealth — property, luxury goods, business investment.

The model is a simplification: laundering of fraud proceeds, which often *begin* inside the banking system as an APP payment, may skip cash placement entirely and consist almost purely of layering through mule networks into crypto off-ramps.

![Figure 2.3 — Laundering's three stages: placement of proceeds into the financial system, layering through rapid transfers, shells, and cross-border hops, and integration as apparently legitimate wealth; mule networks converge many senders onto one account and fan out again within hours.](../images/laundering-stages.png)

*Figure 2.3 — Laundering's three stages. Exposure is highest at placement, closest to the origin; mule networks do the layering, with many unrelated senders converging on one account before fanning out again, funds in and out within hours. Generated by `code/chapter2_figures.py`.*

### 2.6.2 Money Mules

A **money mule** is a person whose account receives and forwards criminal proceeds, typically keeping a small commission. Mule networks are the load-bearing infrastructure of APP fraud, BEC cash-out, and much card-fraud monetization. Typologies, by awareness: **witting** mules know the money is criminal and operate accounts for profit; **unwitting** mules believe a cover story — a "payment processing agent" job, a romance partner's business, a reshipping scheme; **complicit** mules suspect, but do not ask.

Recruitment targets students, the unemployed, new immigrants, and social-media audiences with "easy money" offers; UK data has repeatedly shown a large share of mule accounts held by people under 30, many under 21. Behavior is distinctive: funds arrive and leave within hours, balances hover near zero, amounts sit just below review thresholds, and many unrelated senders converge on one account before fanning out again. The response is two-sided: mule accounts are the chokepoint of the fraud economy and must be stopped, but unwitting mules — especially minors recruited online — are also victims, and institutions increasingly pair closure with education and graduated responses rather than reflexive fraud-marking that excludes a teenager from banking for years.

**Smurfing** is structuring transactions into amounts below a reporting threshold (in the U.S., the $10,000 currency-transaction-report threshold) to evade detection — itself a federal crime (structuring) independent of the underlying offense. **Trade-based money laundering (TBML)** moves value through manipulated trade — over- and under-invoicing, phantom shipments, multiple invoicing for the same goods — exploiting the opacity of trade documentation, and correspondingly hard to detect from transaction data alone.

### 2.6.3 AML Obligations

Institutions operate under a legal AML framework (in the U.S., the Bank Secrecy Act and USA PATRIOT Act; in the EU, successive AML Directives and the new AML Regulation and AMLA authority; globally, the FATF Recommendations set the standard). Core obligations:

- **KYC / CDD**: verifying customer identity at onboarding (the U.S. Customer Identification Program), understanding the relationship's purpose, and identifying **beneficial owners** of legal entities (the 25% ownership threshold under the U.S. CDD Rule). **Enhanced due diligence (EDD)** applies to higher-risk customers: politically exposed persons (PEPs), high-risk geographies and industries.
- **Transaction monitoring**: ongoing surveillance of activity against typologies and the customer's expected profile, generating alerts for investigation. AML monitoring is notorious for false-positive rates above 90% (§2.8.5).
- **Suspicious Activity Reports (SARs)**: in the U.S., institutions must file a SAR with FinCEN for transactions of $5,000 or more where they know or suspect illicit activity, generally within 30 calendar days of initial detection. Filing is confidential; **tipping off** the subject is prohibited. SARs are intelligence products, not accusations, and most never lead to prosecution — a standing criticism of a regime whose global compliance costs are estimated in the hundreds of billions annually while interdicted proceeds are commonly estimated at well under 1–2% of laundering flows.
- **Sanctions screening**: checking customers and transactions against sanctions lists (OFAC's SDN list in the U.S.; EU, UK OFSI, and UN lists). Sanctions compliance is close to strict-liability — a single processed payment for a listed party can trigger major enforcement — so screening is tuned for recall over precision, with fuzzy name matching for transliteration variants and a correspondingly heavy false-positive burden.
- **Record-keeping and independent testing**: retaining records (generally five years) and submitting the program to audit.

### 2.6.4 Tools and Platforms: AML

| Tool / platform | Role |
|---|---|
| NICE Actimize | Market-leading AML/fraud suite: transaction monitoring, case management, entity risk |
| Oracle FCCM | Enterprise AML monitoring and investigation platform, common in large banks |
| SAS AML | Scenario-based transaction monitoring and analytics |
| Quantexa | Entity resolution and network analytics for financial crime (a bridge to Chapter 3) |
| Refinitiv World-Check | Risk-intelligence database for sanctions, PEP, and adverse-media screening |
| Dow Jones Risk & Compliance / LexisNexis WorldCompliance | Competing screening databases and watchlist data |
| ComplyAdvantage | API-first screening and monitoring with frequently updated list data |
| Fenergo / Pega KYC | Client lifecycle management: onboarding, CDD/EDD workflow, periodic review |
| Hawk | ML-augmented transaction monitoring aimed at false-positive reduction |

---

## 2.7 Other Fraud Domains: A Survey

The same mechanics recur across adjacent domains; four deserve survey-level familiarity.

**Insurance fraud** splits into *soft* fraud (opportunistic: exaggerating a genuine claim, misrepresenting facts at application to lower a premium) and *hard* fraud (deliberate: staged accidents, fabricated claims, arson for payout). Staged-accident rings — with complicit clinics, attorneys, and body shops billing for phantom treatment — are organized network crimes and a classic link-analysis target. Detection combines claims analytics (velocity per provider, vehicle, address), provider-network analysis, and special investigations units (SIUs).

**Merchant and transaction laundering**: a legitimate-appearing merchant account processes payments for a different, often illicit business — **transaction laundering** ("factoring" in card-network rules). A storefront selling books submits the card volume of an illegal pharmacy behind it. Acquirers detect it through web-content monitoring (what the site actually sells), volume anomalies versus the stated business, and mismatches among descriptors, merchant category codes, and observed goods. Closely related are **bust-out merchants**, which build processing history and then run a burst of stolen cards.

**Benefits and tax fraud**: government programs are high-value targets because identity proofing was historically weak and volumes are huge. The canonical case is U.S. pandemic unemployment insurance: the Government Accountability Office estimated fraud of roughly **$100–135 billion** out of about $900 billion in pandemic UI benefits, much of it identity fraud using breached personal data at state scale. Tax-refund fraud follows the same pattern — file early under a stolen identity, direct the refund to a controlled account — and fell substantially after IRS identity-proofing and IP PIN programs, an instructive case of controls displacing fraud to softer targets. Detection leans on identity verification, device/address reuse across claims, and cross-program data matching.

**Insider fraud in financial institutions**: employees abusing legitimate access — creating fictitious accounts (the Wells Fargo sales-practices scandal, in which employees opened millions of unauthorized accounts under sales pressure, is the defining case of incentive-driven internal misconduct), selling customer data to external fraudsters, rogue trading, or colluding with mule networks to override controls. Controls are organizational as much as technical: segregation of duties, mandatory vacations and job rotation (classic embezzlement disruptors), privileged-access monitoring, and whistleblower channels — the ACFE consistently finds *tips* are the most common detection method for occupational fraud, ahead of any analytic control.

---

## 2.8 The Detection Stack

Production fraud detection is not a model; it is a **stack** of heterogeneous components, each compensating for the others' failure modes, operating under a hard latency budget (tens to a few hundred milliseconds in an authorization stream) and a hard human budget (investigators can review only so many alerts a day).

![Figure 2.4 — The detection stack: rules engines, supervised ML (boosted trees), anomaly detection, behavioral analytics, and entity resolution, under the constraint that alerts per day cannot exceed investigators times cases per investigator per day.](../images/detection-stack.png)

*Figure 2.4 — The detection stack. Not a model but a stack — rules, supervised ML, anomaly detection, behavioral analytics, entity resolution — each layer covering the others' failure modes, under the alert arithmetic of §2.8.5: that constraint, not model AUC, sets the operating point. Card-fraud alert precision often runs 1–10%; AML monitoring frequently below 5%. Generated by `code/chapter2_figures.py`.*

### 2.8.1 Rules Engines

A **rules engine** applies deterministic conditions written by fraud strategists — *decline if amount > $X and country = Y and velocity > Z in 1 hour*. Rules remain ubiquitous because they are **interpretable and auditable** (a regulator or customer can be told exactly why an action was taken), **instantly deployable** (an attack observed at 09:00 can be blocked at 09:15; a model cannot be retrained and shipped on that clock), and **precise at known patterns** (for a confirmed typology, a rule can be near-perfect).

Their failure modes are structural. **Rule decay**: fraud adapts, so hit rates and precision erode — rules are perishable goods. **Rule sprawl**: thousands of accumulated rules interact in unplanned ways (shadowing, contradiction), and nobody knows the marginal value of rule #2,341. **Threshold cliffs**: a rule at $10,000 teaches attackers to transact at $9,900. Mature operations govern rules like models — owner, rationale, precision monitoring, champion–challenger testing, retirement — and modern platforms blur the line, expressing "rules" over model scores and graph features: the rule is the decisioning *language*, not necessarily the detection *method*.

### 2.8.2 Supervised Machine Learning

The workhorse of transaction scoring is **gradient-boosted decision trees** (XGBoost, LightGBM, CatBoost): they handle mixed-type, unscaled, missing-heavy tabular data natively, train fast enough for frequent retraining against drift, excel at the interaction-heavy, threshold-laden patterns fraud data contains, and admit SHAP-style explanations (§2.10.2). Deep learning earns its place in niches — sequence models over transaction histories, embeddings for categorical entities (cards, merchants, devices), and the behavioral and graph models of Chapter 3 — but for core tabular scoring, boosted trees have proven remarkably durable.

Model quality is dominated less by algorithm choice than by **feature engineering**:

- **Velocity features**: counts and sums over short windows — transactions per card/device/IP/account in the last 10 minutes, 1 hour, 24 hours. Card testing (§2.2.2) and ATO monetization (§2.3.1) are velocity phenomena.
- **Aggregation features**: rolling means, maxima, and deviations of the current transaction from the entity's own baseline (*this card's typical ticket is $60; this is $900*).
- **Mismatch features**: billing vs. shipping country, device country vs. IP country, name on card vs. name on account, email age vs. account age. Fraud lives in inconsistencies.
- **Relational features**: has this device been seen with other cards? Has this address received goods bought with other people's cards? These are one-hop graph features; Chapter 3 generalizes them.
- **Behavioral features**: time-of-day deviation, navigation path, session duration, copy-paste into sensitive fields (a scam and ATO tell).

Every feature must be computed **as of** the transaction being scored, using only data that existed at that moment — the constraint whose violation is the most common source of leakage in fraud modeling (§2.9.5).

### 2.8.3 Unsupervised and Anomaly Detection

Supervised models find only fraud resembling labeled history. **Anomaly detection** addresses the complement: novel attacks, unlabeled typologies, and never-confirmed abuse. The standard tools are **isolation forests** and **local outlier factor** (flag entities in sparse regions of feature space), **autoencoders** (reconstruct normal behavior; high reconstruction error is the anomaly score — effective on high-dimensional behavioral data), **peer-group analysis** (compare an entity with its cohort; deviation from the peer norm is the signal — a foundational AML technique), and **clustering for typology discovery** (group unlabeled alerts for investigators to characterize — the standard workflow for turning "something new is happening" into a named typology with rules and labels). Anomaly scores are not decisions; their precision is low by design. They feed *investigation and discovery* queues rather than declines, and their value is measured in new typologies found and labels created — the unsupervised layer is the supervised layer's R&D department.

### 2.8.4 Behavioral Analytics and Entity Resolution

**Behavioral analytics** models *how* an entity acts rather than *what* it does: navigation, typing cadence, device handling, transaction timing rhythms, and the shape of a customer's financial life (payday cycles, regular payees). It underpins both ATO defense (§2.3.2) and scam detection (§2.5.2), where the *content* of the action is legitimate and only the manner is wrong.

**Entity resolution** decides which records refer to the same real-world entity, despite typos, name changes, transliteration, and deliberate obfuscation. It is unglamorous and foundational: velocity features, consortium checks, sanctions screening, and every graph in Chapter 3 are only as good as the resolution layer underneath — sanctions screening (§2.6.3) is entity resolution run at maximum recall. Techniques range from deterministic keys and fuzzy string matching to probabilistic Fellegi–Sunter matching and ML-based matchers trained on labeled record pairs.

### 2.8.5 Case Management and Alert Economics

Every detection component emits **alerts**; humans (or automated dispositioning) convert alerts into **cases** and outcomes. The governing constraint is arithmetic:

> **Alerts per day ≤ investigators × cases per investigator per day** — or the queue grows without bound.

This constraint, not model AUC, sets the operating point. The key quantities:

- **Alert precision (hit rate)**: the fraction of alerts that are truly fraud. Card-fraud operations often work at 1–10% precision; AML monitoring frequently below 5%. Doubling precision at fixed recall *halves* the investigator cost of the same protection.
- **False-positive cost**: each false alert costs analyst time (commonly 15–60 minutes of loaded labor) *and* customer friction — a declined legitimate transaction, a freeze, a phone call. The **false-positive ratio** (legitimate transactions challenged or declined per true fraud caught) is commonly 10:1 or worse, and industry studies estimate the revenue cost of false declines exceeds the cost of fraud itself for many merchants — one reason merchants and issuers optimize different objectives.
- **Value detection rate (VDR)**: the share of total fraud *value* detected (§2.10.5).
- **Auto-dispositioning**: low-value, high-confidence alerts are closed by automation — or by customer confirmation. A "was this you?" push notification converts the customer into a zero-cost investigator with perfect information, and their yes/no is a gold-plated label.

Case-management platforms are therefore part of the detection stack: they prioritize queues by expected value, assemble evidence (including Chapter 3's network views), record dispositions that become tomorrow's labels, and enforce the audit trail regulators require.

### 2.8.6 Link Analysis: The Bridge to Graphs

Notice how often this chapter reached for relationships: devices shared across accounts, mules converging funds, staged-accident rings, synthetics cultivated in parallel. **Link analysis** — examining entities through their connections rather than in isolation — is the natural completion of §2.8.2's feature engineering: a "shared device count" is a graph statistic computed by hand. Chapter 3 makes the graph itself the object of study: how financial crime is modeled as networks, which structural signatures betray rings and laundering chains, and how graph machine learning learns those signatures instead of requiring analysts to enumerate them.

### 2.8.7 Tools and Platforms: Detection

| Tool / platform | Role |
|---|---|
| FICO Falcon / Featurespace ARIC / SAS Fraud Management | Enterprise real-time scoring platforms combining models, rules, and case management |
| Riskified / Forter / Sift / Signifyd | Merchant-side e-commerce decisioning, often with chargeback guarantees transferring the loss decision to the vendor |
| DataVisor | ML platform emphasizing unsupervised and consortium detection of coordinated fraud rings |
| Outseer (RSA) / Experian FraudNet | Risk-based authentication and device/transaction risk scoring |
| Splunk / Elastic | Log and event analytics for detection engineering and security-adjacent fraud investigation |
| Maltego / i2 Analyst's Notebook | Analyst link-analysis and visualization tools for manual network investigation |
| Drools / Camunda | Rules and decision-orchestration engines combining scores, rules, and policy into actions |
| Pega / Appian / Actimize Case Manager | Case-management and investigation workflow platforms |

---

## 2.9 Data and Labels: The Hard Part

Ask experienced fraud modelers what determines success and few will name an algorithm. Fraud ML is a *data* discipline operating under adversarial conditions; this section catalogs its characteristic pathologies.

### 2.9.1 Where Labels Come From

Fraud has no ground-truth oracle. Labels are *manufactured* by operational processes, each with its own bias:

- **Chargebacks** (§2.2.4): the primary label source for card fraud — but they arrive 30–120 days after the transaction, are contaminated by friendly fraud and merchant error (reason codes help, imperfectly), and exist only for transactions that were *approved and disputed*.
- **Confirmed-fraud reports**: customer calls and investigator dispositions. High precision, but coverage depends on customers noticing and on investigator capacity — the confirmed set is a sample of the *detected* set.
- **Account closures and consortium negative files**: strong signals, shared with delay.
- **Synthetic and first-party fraud**: often *never* labeled as fraud; losses are booked as credit charge-offs. Models trained on chargeback labels are structurally blind to these typologies.

### 2.9.2 Label Delay and Immaturity

Because chargebacks mature over months, a model trained on last month's transactions is trained on labels that are mostly *not yet known to be bad* — recent fraud is systematically mislabeled as good. This is **label immaturity**. Mitigations: train on data old enough for labels to have matured (accepting staleness), model the chargeback-arrival process explicitly (delay-adjusted labeling), or weight recent samples by their probability of eventual chargeback. Evaluation suffers the same disease: a backtest on immature data *understates* fraud rates and can rank models incorrectly, so validation windows must also respect maturation horizons.

### 2.9.3 Reject Inference and Selection Bias

A supervised fraud model is trained on transactions the previous system **approved**. Declined transactions produce no outcome — we never learn whether the decline was correct — so the training distribution is conditioned on the incumbent policy, and naive retraining teaches the new model that regions the old system blocked contain no fraud. This is the **reject inference** problem, classic in credit scoring. Mitigations include **exploration** — approving a small random sample of would-be declines to observe outcomes (expensive, and a business decision rather than a modeling one); positive-unlabeled (PU) learning formulations that treat the unlabeled mass honestly; and downstream signals (did this declined card later appear in a consortium file?). The problem compounds through the **feedback loop**: the model's own declines shape tomorrow's training data, so its blind spots are self-perpetuating — fraud in a never-declined segment is never labeled, so the model never learns it. Periodic exploration and anomaly-detection coverage (§2.8.3) are the standard counterweights.

### 2.9.4 Adversarial Drift

All ML faces **concept drift**; fraud faces an opponent who *causes* it. Attackers probe defenses with test transactions, observe outcomes, and adapt — changing amounts, rotating devices, aging accounts longer, mimicking legitimate rhythms. Drift in fraud is faster, more directional, and sometimes *induced by your own deployment*: a successful new control produces an immediate, visible shift in attack patterns (the balloon effect of §2.1.3 at feature level). Responses: frequent retraining on recent windows; drift monitoring on features and scores (population stability index and relatives); canary features and honeypot signals; and red-teaming your own model — treating evasion as a test case, as Chapter 1 develops for ML systems generally.

### 2.9.5 Leakage

**Data leakage** — features encoding information unavailable at decision time — inflates offline metrics and evaporates in production. Fraud's characteristic leaks:

- **Future information in aggregates**: a "last 24 hours" feature whose window includes transactions *after* the scored one, or an entity's lifetime fraud flag computed over its whole history.
- **Label-derived features**: chargeback or case fields (dispute status, investigator notes) used as inputs.
- **Entity leakage across splits**: the same card or device in train and test under a random split, letting the model memorize entities instead of learning behavior. Fraud validation must split by **time** — train on the past, test on the future — and ideally also verify performance on *unseen entities*.

### 2.9.6 Evaluation and Thresholds

At fraud rates of 0.1–2%, accuracy and ROC-AUC are uninformative to misleading: ROC-AUC can look superb while precision at any workable alert volume is unusable. The toolkit that matches the operational problem:

- **PR-AUC** (average precision): ranking quality in the region that matters — the top of the score distribution.
- **Precision@k / precision at alert budget**: given investigators can work *k* alerts a day, what fraction of the top-*k* scored transactions are fraud? The metric the operation lives on (§2.8.5).
- **Recall at fixed false-positive rate**: the cost side of the trade, in units the business feels.
- **Value detection rate**: share of fraud *dollars* caught — a model can win on count and lose on money.
- **Cost-sensitive expected value**: evaluate each threshold by Σ(benefit of caught fraud) − Σ(review cost of alerts) − Σ(friction cost of false declines), with the institution's actual cost parameters.

The **threshold is a business decision**, not a model property: it is set by alert capacity, risk appetite, regulatory exposure, and the marginal economics above — and it should move as those move (attacks, staffing, peak seasons). The modeling team delivers the *curve*; the operating point belongs to the fraud strategy function (§2.10.4).

### 2.9.7 Tools and Platforms: Data and Experimentation

| Tool / platform | Role |
|---|---|
| Feast / Tecton | Feature stores enforcing point-in-time-correct feature computation — the systematic anti-leakage tool |
| Great Expectations / Soda | Data-quality and drift checks on training and scoring pipelines |
| Evidently / Arize / Fiddler | Model monitoring: drift, performance decay, explanation tracking in production |
| MLflow / Weights & Biases | Experiment tracking and model registry supporting champion–challenger discipline (§2.10.1) |
| Label Studio / Snorkel | Labeling workflows and weak supervision for manufacturing labels from rules and heuristics |

---

## 2.10 Fraud Operations and Governance

Detection systems operate inside institutions, under regulation, with accountability for their decisions. This final section covers the organizational and governance layer that determines whether a technically sound system is allowed — and able — to work.

### 2.10.1 Model Governance and SR 11-7

Banking supervisors treat models as sources of risk in themselves. The U.S. Federal Reserve's **SR 11-7** guidance (with the OCC's parallel bulletin) on **model risk management** is the reference framework, and fraud models at regulated institutions live under it. Core requirements:

- **Model inventory and tiering**: every model is catalogued, owned, and risk-tiered; material models receive the deepest scrutiny.
- **Independent validation**: a function separate from the developers assesses conceptual soundness, data quality, benchmarking, and outcomes analysis — including whether the model's *use* matches its validated purpose.
- **Ongoing monitoring**: performance and drift are tracked against pre-set thresholds with defined escalation (§2.9.4's monitoring is thus a regulatory expectation, not merely good practice).
- **Documentation and change control**: development data, design choices, limitations, and every material change are documented and versioned; even emergency rule changes during an attack require retrospective review.

**Champion–challenger** is the standard mechanism for safe evolution: the incumbent (champion) scores production traffic while a candidate (challenger) scores in shadow mode or on a small traffic slice, and is promoted only on pre-registered success criteria measured on matured labels (§2.9.2). Governance adds deployment latency deliberately. The operational art is building pipelines — feature stores, automated validation reports, pre-approved retraining envelopes — that make the *compliant* path the fast path for routine updates, reserving human review for genuine novelty.

### 2.10.2 Explainability and Adverse Action

Fraud and credit decisions trigger explanation duties from two directions. Where a decline affects credit, U.S. law (ECOA/Regulation B and FCRA) requires **adverse action** notices with specific, accurate reasons — and regulators have stated explicitly that "the model is complex" is not an exemption: the reasons given must be the decision's real drivers, pushing modelers toward interpretable features and post-hoc attribution (SHAP values mapped to reason codes) validated for fidelity. In the EU, GDPR-era rights around automated decision-making and the AI Act's classification of creditworthiness assessment as high-risk push the same direction. Even absent legal duty, investigators, service staff, and dispute handlers need *operational* explanations — a score without a story cannot be worked as a case (§2.8.5) or defended in representment (§2.2.4).

### 2.10.3 Fairness

Fraud models can distribute their errors unfairly. Geography, device price, name-based signals, and banking-history length correlate with protected characteristics; a model optimized purely for loss reduction may impose systematically higher decline and friction rates on particular communities — creating legal exposure under fair-lending doctrine (disparate impact) and a financial-inclusion cost when false declines and closures push people out of the banking system (the mule-response dilemma of §2.6.2 is a special case). Mature governance includes disparate-impact testing of outcomes across demographic proxies, feature review for proxy variables, and documented justification where a predictive feature carries disparate burden. Fairness work in fraud is less developed than in credit underwriting — the labels themselves are enforcement-shaped (§2.9.1) — which argues for more, not less, scrutiny.

### 2.10.4 Strategy Teams and Intelligence Sharing

Fraud is run as an operation, not a project. The **fraud strategy** function owns loss targets, thresholds (§2.9.6), rules (§2.8.1), and the vendor portfolio; analysts perform typology analysis on confirmed cases; data scientists build the models; engineers run the real-time platform; investigators work the cases. The feedback loop among them — case outcomes becoming labels, labels becoming models, model errors becoming strategy — *is* the system.

No institution sees the whole picture: a ring cultivating synthetics at five lenders, or a mule network cashing out at six banks, is visible only in aggregate. Hence **intelligence sharing**: FS-ISAC circulates threat and fraud intelligence among members; consortium databases (device networks, negative files, application-velocity exchanges in §§2.3–2.4) operationalize sharing inside the decision itself; and statutory safe harbors — Section 314(b) of the USA PATRIOT Act is the U.S. example — protect institutions that share information about suspected money laundering and terrorist financing. Sharing has real limits (privacy law, competition concerns, free-riding), but contributing institutions tend to conclude the network's value exceeds the cost — a conclusion Chapter 3's network mathematics will make precise.

### 2.10.5 Metrics That Matter

- **Fraud basis points (bps)**: fraud losses as a share of volume (1 bp = 0.01%). The universal yardstick, tracked by typology and channel — and the metric that reveals balloon-effect displacement when read across typologies.
- **Value detection rate (VDR)**: share of attempted fraud value stopped. Paired with bps, it separates "fraud fell because we caught more" from "fraud fell because volume fell."
- **False-positive ratio**: legitimate transactions declined or challenged per true fraud caught — the friction price of protection, and often the binding constraint on strategy.
- **Alert precision and investigator throughput**: the operational health metrics of §2.8.5.
- **Loss per account / per application**, by channel and cohort: where the next control dollar earns the most.
- **Time-to-detection and time-to-containment**: how long a scheme ran before the system saw it — the metric that internal-fraud history (§2.1.1) says matters most for the costliest schemes.

### 2.10.6 Tools and Platforms: Governance

| Tool / platform | Role |
|---|---|
| Model registries (MLflow, SageMaker Model Registry) | Inventory, versioning, and approval gates implementing SR 11-7-style control |
| SHAP / InterpretML | Post-hoc explanations feeding adverse-action reason codes and investigator narratives |
| AIF360 / Fairlearn | Fairness-testing toolkits for disparate-impact analysis |
| FS-ISAC feeds; STIX/TAXII tooling | Structured threat- and fraud-intelligence exchange between institutions |
| GRC platforms (Archer, ServiceNow GRC) | Governance, risk, and compliance workflow: control testing, issue tracking, audit evidence |

---

## Chapter Summary

Financial fraud is deliberate deception for gain, distinct from error and abuse, and is best analyzed along three axes: the actor (internal or external), the party (first-party, where the genuine customer is the perpetrator, or third-party, where they are the victim), and the mechanism. The fraud triangle — pressure, opportunity, rationalization, extended by capability — explains individual schemes, while fraud economics explains populations: attackers maximize expected profit against input costs and capture risk, so every control moves one term of that equation, and success in one typology displaces attacks to adjacent ones (the balloon effect).

The major typologies progress across the customer lifecycle. **Card fraud** exploits payment credentials — card-present (skimming and shimming, largely defeated by EMV's dynamic cryptograms) and card-not-present (fueled by breached data, industrialized through card testing, countered by tokenization and 3-D Secure 2). Its dispute machinery — chargebacks, reason codes, representment — doubles as the industry's label factory, and a large share of disputes are first-party "friendly" fraud. **Account takeover** converts breached credentials, phishing kits, SIM swaps, and session theft into control of genuine accounts, met by layered controls: breached-credential screening, bot management, device intelligence, behavioral biometrics, and step-up authentication. **Application fraud** attacks onboarding, most insidiously through synthetic identities fabricated, aged, and busted out over years — countered by IDV, document verification with liveness, authoritative checks such as eCBSV, and consortium data. **Scams and APP fraud** compromise the customer's judgment rather than any credential, defeating authentication by construction; defenses are payee verification (Confirmation of Payee), behavioral scam signals, friction by design, and reimbursement regimes — the UK PSR's 50/50 sender/receiver split being the landmark — that reassign liability to the parties best placed to prevent loss. **Money laundering** then moves proceeds through placement, layering, and integration, overwhelmingly via money-mule networks whose witting, unwitting, and complicit typologies demand calibrated responses; institutions carry KYC/CDD, transaction-monitoring, SAR-filing, and sanctions-screening obligations in response. Insurance fraud, transaction laundering, benefits and tax fraud, and insider fraud apply the same mechanics in adjacent domains.

Detection is a stack, not a model: governed rules for known patterns and instant response; gradient-boosted supervised models fed by velocity, aggregation, mismatch, and behavioral features; anomaly detection to discover what labels cannot yet describe; behavioral analytics and entity resolution as cross-cutting foundations; and case management bounded by alert economics — investigator capacity, not AUC, sets the operating point. The data beneath is adversarially compromised: labels are delayed, immature, and manufactured by biased processes; declines teach nothing without reject inference; attackers induce drift; feedback loops perpetuate blind spots; leakage silently inflates validation. Evaluation therefore uses time-based splits, PR-AUC, precision at the alert budget, and value detection rate, with thresholds owned by the business. The whole apparatus sits inside governance — SR 11-7 model risk management, champion–challenger promotion, explainability for adverse action, fairness testing, and intelligence sharing through consortia and FS-ISAC — and is judged on fraud basis points, value detection rate, and the false-positive ratio. The recurring appearance of shared devices, mule networks, and fraud rings motivates the next chapter: Chapter 3 treats the connections themselves as the data, developing graph networks as a detection method in their own right.

## Review Questions

1. A customer disputes a charge for a subscription they forgot they had; an employee approves a loan to a friend by overriding a control; a criminal group replays breached passwords against a bank's login page. Classify each event using the fraud/error/abuse distinction and the actor and party axes of §2.1. Which classifications are genuinely ambiguous, and what additional fact would resolve each ambiguity?
2. Using the fraud triangle, explain why segregation of duties is an anti-fraud control even when no employee is suspected of anything. Which leg of the triangle does it act on, and why is that leg the focus of institutional control design?
3. A country completes its EMV migration and counterfeit card fraud falls 75%, yet total card fraud losses fall only 20%. Explain this outcome using the economics of §2.1.3. What should the fraud strategy team have been monitoring, and what does the episode imply for how a control's "success" should be reported?
4. Walk through a synthetic-identity bust-out from fabrication to loss. At each stage, name one control that could interrupt it, the data source that control depends on, and why the stage is hard to detect from within a single institution.
5. A bank's APP-fraud team proposes adding a second one-time passcode to every payment to a new payee. Using §2.5.2, explain why this is unlikely to work, and propose two controls that act on the actual failure point. How does the UK PSR reimbursement split change the receiving bank's incentives, and why was that change considered necessary?
6. Distinguish witting, unwitting, and complicit money mules. Why does the distinction matter for (a) detection design, (b) the institution's response on confirming mule activity, and (c) the ethics of fraud-marking? Include the role of smurfing in your answer where relevant.
7. Your new gradient-boosting model improves ROC-AUC from 0.94 to 0.96 on a random train/test split, but investigators report no improvement after deployment. Give three distinct explanations rooted in §2.9, and describe the evaluation design you would use to test each one.
8. An alert queue receives 4,000 alerts per day; each investigator can fully work 25 cases per day. How many investigators are needed, and what are the levers available if the institution cannot hire them? Frame each lever in terms of the alert-economics quantities of §2.8.5.
9. Explain the feedback loop by which a fraud model can make its own blind spot permanent. Which components of the detection stack (§2.8) and data practices (§2.9) exist specifically to counteract it, and how?
10. A challenger model catches 8% more fraud value than the champion at the same alert volume, but its top decline reasons are unstable week to week. Under SR 11-7 and the explainability duties of §2.10, what must be resolved before promotion, and how would you structure the champion–challenger test so its result is trustworthy given label delay?
11. An attacker can extract $800 per successful attempt, succeeds with probability 0.75, pays $40 in input costs, and faces a 3% capture probability with a $4,000 capture cost. Compute the expected profit. Then evaluate three defender moves — a step-up that halves the success probability, detection improvements that raise capture probability to 12%, and a payout limit that caps value extracted at $300 — and state which combination makes the attack unprofitable. Finally, your model scores one transaction at $\hat{p} = 0.03$ for $9,000 and another at $\hat{p} = 0.25$ for $20: using the defender's mirror equation of §2.1.3, which deserves intervention first, and what does your answer imply for how thresholds should depend on amount?
