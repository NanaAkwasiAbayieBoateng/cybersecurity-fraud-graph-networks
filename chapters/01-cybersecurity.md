# Chapter 1 — Cybersecurity: Principles, Threats, and Defenses

*From the textbook "Cybersecurity, Financial Fraud & Graph Networks"*

## Learning Objectives

After working through this chapter, you should be able to:

1. Define the core security properties — confidentiality, integrity, availability, authenticity, non-repudiation — and distinguish threat, vulnerability, and risk.
2. Explain defense in depth, least privilege, and zero trust, and what the Bell-LaPadula and Biba models were designed to guarantee.
3. Classify threat actors, and map an intrusion onto the cyber kill chain and the MITRE ATT&CK framework.
4. Describe the major malware families and how modern EDR counters them.
5. Analyze the TCP/IP attack surface and select controls — firewalls, IDS/IPS, segmentation, VPNs, TLS — for a given scenario.
6. Explain symmetric and asymmetric cryptography, hashing, signatures, and PKI, and recognize the implementation failures that break real systems.
7. Evaluate authentication mechanisms, including MFA and its bypasses, and outline secure password storage with modern password-hashing functions.
8. Identify the OWASP Top 10 risks and place SAST, DAST, and dependency scanning in a secure SDLC.
9. Describe the cloud shared responsibility model and misconfiguration's role in cloud breaches.
10. Outline how a SOC detects, investigates, and responds to incidents (NIST life cycle), and situate controls within governance frameworks (NIST CSF, ISO 27001, CIS).
11. Discuss emerging areas: adversarial ML, LLM application security, IoT/OT security, supply-chain attacks.
12. Assemble a prevent/detect/respond solution stack for each major problem area — ransomware, credential attacks, web vulnerabilities, cloud misconfiguration, insider threat, supply-chain compromise, exfiltration (§1.13).
13. Evaluate new defensive approaches — zero trust, deception, collective defense, threat hunting, attack simulation, passkeys, confidential computing, post-quantum migration — and where each fits (§1.14).
14. Frame machine learning for security problems: handle extreme imbalance and the base-rate fallacy, choose methods for malware/network/phishing/UEBA/log/graph detection, defend against adversarial ML, and evaluate at a fixed alert budget (§1.15).

---

## 1.1 Foundations: What Security Means

### 1.1.1 The security properties

Cybersecurity is the discipline of protecting systems, networks, and data against unauthorized access, modification, disruption, and destruction. Five properties recur:

- **Confidentiality** — information is accessible only to those authorized to see it. Encryption, access control, and data classification serve it.
- **Integrity** — information and systems are modified only in authorized ways, and unauthorized modification is detectable. Hashing, digital signatures, and version control serve it.
- **Availability** — authorized users can access systems and data when needed. Redundancy, backups, and denial-of-service defenses serve it.

These three form the **CIA triad**, the traditional organizing model of the discipline. Two further properties matter wherever transactions and accountability are involved:

- **Authenticity** — a claimed identity, origin, or message source is genuine and verifiable.
- **Non-repudiation** — a party cannot plausibly deny having performed an action (sending a message, approving a payment). Digital signatures and tamper-evident audit logs provide non-repudiation.

### 1.1.2 Threat, vulnerability, and risk

Three terms are used loosely in everyday speech but have precise meanings in security work:

- A **threat** is any circumstance or actor with the potential to cause harm: a ransomware affiliate, a disgruntled employee, a flood in the data center.
- A **vulnerability** is a weakness a threat can exploit: an unpatched web server, a reused password, an untrained employee.
- **Risk** combines the likelihood that a threat exploits a vulnerability with the impact if it does: *risk ≈ likelihood × impact*.

You cannot eliminate threats, but you can reduce vulnerabilities (patch, configure, train), reduce likelihood (block attack paths), and reduce impact (segment networks, encrypt data at rest, keep tested backups). **Risk management** is the ongoing process of deciding which risks to mitigate, which to transfer (e.g., cyber insurance), which to avoid (by not offering a feature), and which to accept consciously.

### 1.1.3 Defense in depth

**Defense in depth** is the principle that no single control should be load-bearing. Controls are layered so one failure does not produce a breach: a phishing email must defeat the mail filter, *and* the endpoint agent, *and* the user's training, *and* egress controls, *and* least privilege on the user's account, before it becomes a serious incident. Assume each layer will sometimes fail; design so failures are detected and contained.

### 1.1.4 Least privilege and separation of duties

The **principle of least privilege** states that every user, process, and service should hold only the minimum permissions needed to perform its function, for the minimum time needed. Least privilege is the single most effective limit on breach impact: ransomware running as a standard user cannot encrypt network shares it cannot write to.

Closely related is **separation of duties** (no single person can complete a sensitive action alone — who creates a vendor should not approve payments to it).

### 1.1.5 Zero trust

Traditional network security assumed a trusted interior behind a defended perimeter. Cloud services, remote work, and mobile devices dissolved that perimeter. **Zero trust** is the architectural response, summarized by NIST SP 800-207 as: *never trust, always verify*. Its tenets:

- Every access request is authenticated and authorized explicitly, using identity, device health, location, and behavior signals — inside or outside the corporate network alike.
- Access is granted per session and per resource, not to "the network."
- The design assumes breach: internal traffic is monitored and resources segmented (**microsegmentation**) so compromise of one does not imply compromise of all.

### 1.1.6 Classical security models

Two formal models from the 1970s still shape reasoning about classified and high-integrity systems:

- The **Bell-LaPadula model** protects *confidentiality* in systems with security levels (Unclassified < Confidential < Secret < Top Secret). Its rules are **"no read up"** (a subject cannot read data at a higher level) and **"no write down"** (a subject cannot write to a lower level, preventing leakage into less-protected containers).
- The **Biba model** is the mirror image, protecting *integrity*: **"no read down"** (do not rely on lower-integrity data) and **"no write up"** (do not contaminate higher-integrity data).

### 1.1.7 The human factor

Most successful intrusions involve a human decision: clicking a link, approving a fraudulent MFA prompt, reusing a password, misconfiguring a storage bucket. **Social engineering** exploits human psychology (urgency, authority, curiosity, helpfulness) rather than software. Defenses are partly technical (phishing-resistant authentication, warning banners on external email) and partly organizational: a security-aware culture, blameless reporting, and processes — out-of-band verification of payment changes, for instance.

### Tools of the trade — foundations

| Tool / resource | What it is for |
|---|---|
| NIST Cybersecurity Framework (CSF) | Organizing a security program: Govern, Identify, Protect, Detect, Respond, Recover |
| CIS Controls v8 | A prioritized checklist of safeguards, ordered by defensive value |
| MITRE ATT&CK (see §1.2) | A shared vocabulary for adversary behavior |
| Have I Been Pwned | Checking whether accounts or domains appear in known breaches |

---

## 1.2 Threat Actors and the Attack Lifecycle

### 1.2.1 Who attacks, and why

- **Nation-state actors (APTs)** — advanced persistent threats sponsored by governments: espionage, intellectual-property theft, pre-positioning in critical infrastructure, occasionally financial theft to fund state programs. Patient and well resourced, they use custom tooling and zero-day exploits; the 2014 Sony Pictures intrusion is a canonical example.
- **Organized crime** — financially motivated groups with corporate structure: ransomware-as-a-service (RaaS) platforms lease malware to **affiliates**, who conduct intrusions and split the proceeds. LockBit and ALPHV/BlackCat industrialized extortion.
- **Insiders** — employees, contractors, or partners abusing legitimate access, for money, grievance, or coercion. Hard to detect precisely because the access is authorized.
- **Hacktivists** — actors motivated by ideology: defacement, DDoS, doxxing, destructive leaks.
- **Individuals and low-skill actors** — including **script kiddies** running tools they do not understand. Numerous; automated exploitation finds even low-value unpatched systems.

### 1.2.2 The cyber kill chain

The **cyber kill chain** (Lockheed Martin) models an intrusion as seven stages: (1) **reconnaissance**, (2) **weaponization**, (3) **delivery**, (4) **exploitation**, (5) **installation**, (6) **command and control (C2)**, and (7) **actions on objectives**. Its enduring value is defensive: each stage is an opportunity to detect and break the chain.

### 1.2.3 MITRE ATT&CK

The **MITRE ATT&CK** framework is a continuously updated knowledge base of adversary **tactics** (the *why*: reconnaissance, initial access, execution, persistence, privilege escalation, defense evasion, credential access, discovery, lateral movement, collection, command and control, exfiltration, impact) and **techniques** (the *how*: phishing, valid accounts, PowerShell, data encrypted for impact). Detection engineers write rules against its technique IDs, red teams emulate named techniques, and mapping intrusions to the matrix reveals detection blind spots.

### 1.2.4 Reconnaissance and OSINT

Intrusions begin with information gathering. **Open-source intelligence (OSINT)** — information from public sources — includes job postings revealing a target's technology stack, social-media profiles, code accidentally committed to public repositories, DNS records, certificate-transparency logs, and breach corpora with employees' old passwords. Active reconnaissance (scanning, probing) touches the target and is more detectable; passive reconnaissance is not. Defenders practice the same discipline on themselves — an organization that does not know its external footprint cannot defend it — hence **attack surface management** as a standard control.

### Tools of the trade — actors and lifecycle

| Tool | What it is for |
|---|---|
| MITRE ATT&CK Navigator | Visualizing ATT&CK coverage for an environment or threat group |
| Shodan | Index of internet-connected devices/services — attackers use it for recon, defenders to find their own exposed assets |
| theHarvester / Recon-ng | Automated OSINT collection (emails, subdomains, hosts) |
| Maltego | Graph-based link analysis of OSINT relationships |
| MISP | Sharing structured threat intelligence between organizations |

---

## 1.3 Malware

**Malware** is classified by how it spreads and what it does. The categories overlap; modern malware is usually modular and multi-purpose.

### 1.3.1 The major families

- **Viruses** attach to legitimate files and execute when the host file runs; they need a human or program action to spread.
- **Worms** self-propagate across networks without user action by exploiting vulnerabilities. The 2017 **WannaCry** worm (EternalBlue SMB exploit) disrupted hospitals, railways, and factories within a day — a lesson in patch latency.
- **Trojans** disguise themselves as legitimate software. **Remote access trojans (RATs)** give the attacker interactive control — browsing files, logging keystrokes, activating cameras — and are staples of espionage and fraud (a RAT driving the victim's own banking session defeats many device checks).
- **Ransomware** encrypts the victim's data and extorts payment for the key. Modern operations use **double extortion**: data is exfiltrated *before* encryption and the attacker threatens to publish it, so backups alone no longer neutralize the threat; some groups add DDoS or pressure on the victim's customers as a third lever. Ransomware is the most damaging malware category for ordinary organizations; its entry points are mundane — phished credentials, exposed remote access, unpatched edge devices.
- **Rootkits** hide malicious presence by subverting the operating system itself, intercepting the system calls security tools rely on.
- **Fileless malware** avoids writing executables to disk, abusing legitimate system tools — PowerShell, WMI, macros, in-memory injection ("living off the land"). It defeats signature scanning: there is no malicious file to scan; the maliciousness is in the *behavior*.
- **Spyware and stealers** harvest credentials, cookies, session tokens, and cryptocurrency wallets. Stolen session cookies are especially valuable: importing one makes the attacker *become* the authenticated session, bypassing MFA.

### 1.3.2 How modern endpoint protection works

Signature-based antivirus (matching files against known-bad patterns) is necessary but insufficient. Modern **endpoint detection and response (EDR)** platforms instead **record behavior continuously** — process trees, command lines, network connections, file and registry changes — and **detect behaviorally**: a word processor spawning a shell that downloads a payload and injects into another process is malicious *as a sequence*, whatever any file's signature says. Alerts are enriched with threat intelligence, and analysts (or automated playbooks) can isolate a host, kill processes, and roll back changes; the telemetry also lets defenders **hunt** retrospectively across the fleet. The shift: from *preventing known bad files* to *observing behavior and responding fast* — dwell time is the metric to minimize.

### Tools of the trade — malware and endpoints

| Tool | What it is for |
|---|---|
| Microsoft Defender for Endpoint / CrowdStrike Falcon / SentinelOne | Commercial EDR: behavioral detection, investigation, response |
| VirusTotal | Multi-engine file/URL scanning and malware corpus for first-look triage |
| YARA | Pattern-matching language for rules that identify and classify malware families |
| Cuckoo Sandbox / ANY.RUN | Detonating suspicious files in an instrumented sandbox to observe behavior |
| Sysinternals Suite (Process Explorer, Autoruns) | Inspecting processes, persistence mechanisms, and system state on Windows |

---

## 1.4 Network Security

### 1.4.1 The TCP/IP attack surface

TCP/IP was designed for interoperability in a trusting research community, not for an adversarial internet. Several structural facts follow:

- **IP addresses are not identities.** Source addresses can be spoofed where egress filtering is absent, enabling reflection/amplification attacks.
- **Ports and services advertise themselves.** Any listening service is an offer to talk to the world. **Scanning** — probing addresses and ports — tells an attacker what is running and, through banner grabbing and fingerprinting, which versions, hence which known vulnerabilities apply. **Enumeration** goes further: extracting usernames, shares, and service details.
- **Plaintext protocols persist.** Legacy protocols (Telnet, FTP, HTTP) expose credentials and data to anyone on the path.

### 1.4.2 Common network attacks

- **Denial of service (DoS) and distributed DoS (DDoS)** exhaust bandwidth, connection state, or application resources. Volumetric attacks flood links (botnets, amplification via misconfigured UDP services); protocol attacks exhaust state tables (the SYN flood); application-layer attacks mimic legitimate requests expensively. Defenses: upstream scrubbing/CDN absorption, rate limiting, anycast.
- **Man-in-the-middle (MITM)** attacks place the attacker between two parties — ARP spoofing, a rogue Wi-Fi access point, compromised routing — to read or alter traffic. Encryption with proper certificate validation (TLS) is the primary defense; encryption *without* validation is not.
- **DNS attacks.** DNS is both target and tool: **spoofing/cache poisoning** redirects victims to attacker servers; **DNS tunneling** smuggles data out inside DNS queries, bypassing controls that ignore DNS; look-alike domains feed phishing. **DNSSEC** authenticates responses, and DNS monitoring is a rich detection source.

### 1.4.3 Perimeter and internal controls

- **Firewalls** enforce policy on traffic. Generations differ in awareness: **packet filters** decide on addresses and ports; **stateful firewalls** track connection state and admit only legitimate flows; **next-generation firewalls (NGFWs)** add application identification, user identity, and threat intelligence; a **web application firewall (WAF)** specializes in HTTP-layer attacks (§1.7).
- **IDS/IPS.** An **intrusion detection system (IDS)** monitors traffic or host activity and alerts; an **intrusion prevention system (IPS)** sits inline and can block. Detection uses signatures (known-bad patterns), anomaly analysis (deviation from baselines), or both: signatures are precise but blind to novelty; anomaly detection catches novelty at the cost of false positives.
- **Network segmentation** divides the network into zones (user, server, database, OT, guest) with controlled crossings, so compromise in one zone does not grant the whole network.
- **VPNs** create encrypted tunnels over untrusted networks, site-to-site or for remote users. VPN concentrators are high-value targets and must be patched and MFA-protected like any edge service.

### Tools of the trade — network security

| Tool | What it is for |
|---|---|
| Nmap | Host discovery, port scanning, service/version detection, OS fingerprinting |
| Wireshark | Graphical packet capture and protocol analysis |
| tcpdump | Command-line packet capture; the universal first tool on servers |
| Snort | Widely deployed open-source IDS/IPS with a large community ruleset |
| Suricata | High-performance, multithreaded IDS/IPS and network security monitoring engine |
| Zeek | Network monitor turning traffic into rich structured logs (connections, DNS, HTTP, TLS) for hunting and analytics |
| pfSense | Open-source firewall/router platform (stateful firewall, VPN, IDS packages) |

---

## 1.5 Cryptography Essentials

Cryptography is the mathematical foundation under confidentiality, integrity, and authenticity. Practitioners rarely design algorithms — and should not — but must choose, configure, and operate cryptographic systems correctly.

### 1.5.1 Symmetric and asymmetric encryption

**Symmetric encryption** uses one shared key to encrypt and decrypt. Algorithms such as **AES** are fast and encrypt bulk data (disks, TLS traffic, database fields). Their problem is key distribution: how do strangers share a secret over a hostile network?

**Asymmetric (public-key) cryptography** answers that with a mathematically linked key pair: a **public key** shared freely, a **private key** kept secret. RSA and elliptic-curve cryptography (ECC, e.g., Curve25519) are the standard families. Data encrypted with the public key can be decrypted only with the private key; the private key can also *sign* data anyone can verify with the public key. Asymmetric operations are slow, so real systems are **hybrid**: asymmetric cryptography authenticates the parties and establishes a fresh symmetric **session key**; symmetric cryptography carries the data.

### 1.5.2 Hashing and digital signatures

A **cryptographic hash function** (SHA-256, SHA-3) maps arbitrary input to a fixed-length digest that is deterministic, fast, and — critically — infeasible to reverse or to find collisions for. Hashing provides integrity checking, file fingerprinting, and the basis of password storage (§1.6.2) — though general-purpose hashes are *fast by design*, exactly wrong for passwords.

A **digital signature** combines hashing with asymmetric cryptography: the signer signs the message hash with their private key; anyone with the public key can verify the message is unchanged and was signed by the key holder. Signatures deliver authenticity and non-repudiation — how software updates, financial messages, and certificates are trusted.

### 1.5.3 PKI and certificates

Public keys are useless without knowing whose they are. **Public key infrastructure (PKI)** binds keys to identities through **certificates** — signed documents, issued by a **certificate authority (CA)**, stating "this public key belongs to this domain/organization." Browsers and operating systems ship with trust stores of root CAs; a chain of signatures from a trusted root to a server's certificate makes the padlock meaningful.

### 1.5.4 The TLS handshake, conceptually

When a browser opens an HTTPS connection: (1) the client offers versions and cipher suites and sends key-exchange material; (2) the server replies with its choices, certificate chain, and key-exchange material; (3) the client validates the certificate and both sides derive identical session keys — in TLS 1.3 via ephemeral Diffie–Hellman, providing **forward secrecy**: stealing the server's private key later does not decrypt recorded traffic; (4) application data flows under symmetric encryption with integrity protection. TLS 1.3 takes one round trip.

### 1.5.5 Key management and common failures

The recurring cryptographic failures in real breaches are mundane:

- **Weak randomness** — keys or tokens from predictable seeds are guessable; entire wallet thefts trace to bad random number generation.
- **Homebrew cryptography** — invented algorithms and naive constructions (ECB mode, unauthenticated encryption, a hash used as a MAC) fail under analysis. Use standard, reviewed primitives and libraries.
- **Bad key storage** — keys hard-coded in repositories, stored beside the data they protect, or never rotated. A **key management service (KMS)** or **hardware security module (HSM)** keeps keys separate, audited, and rotatable.
- **Misuse of hashing** — fast, unsalted hashes for passwords (§1.6.2), or MD5/SHA-1 where collision resistance matters.

### 1.5.6 A note on post-quantum cryptography

A sufficiently large quantum computer running Shor's algorithm would break RSA and elliptic-curve cryptography. Such machines do not yet exist at the required scale, but adversaries can **"harvest now, decrypt later"** — recording traffic today for future decryption. NIST finalized post-quantum standards in 2024 (notably ML-KEM, FIPS 203, lattice-based), and vendors are migrating. Symmetric cryptography is far less affected (doubling key lengths suffices against Grover's algorithm). Actionable items: inventory public-key usage; prefer vendors with a migration path.

### Tools of the trade — cryptography

| Tool | What it is for |
|---|---|
| OpenSSL | Ubiquitous toolkit/library for TLS and certificates; the standard way to inspect certificates and test servers |
| GnuPG (GPG) | Encrypting and signing files and email (OpenPGP); verifying software releases |
| Hashcat | GPU-accelerated password recovery — used defensively to audit password strength and in forensics; the same tool attackers use on stolen hash databases |
| Let's Encrypt | Free, automated CA that made HTTPS-by-default practical web-wide |
| AWS KMS / Azure Key Vault / Google Cloud KMS | Managed key storage and crypto operations with auditing and rotation |

---

## 1.6 Identity and Access Management

Identity is the control plane of modern security: most intrusions now *log in* rather than *break in*, using stolen credentials or tokens. **Identity and access management (IAM)** governs who can do what.

### 1.6.1 Authentication factors and MFA

**Authentication** verifies a claimed identity using **factors**: something you **know** (password, PIN), something you **have** (phone, hardware key), something you **are** (biometrics). **Multi-factor authentication (MFA)** combines factors from different categories — the highest-value account control, but not invulnerable:

- **MFA fatigue (push bombing)** — the attacker, holding the password, triggers push approvals repeatedly (or calls pretending to be IT) until the user approves one. Number-matching prompts and rate limits mitigate this.
- **Adversary-in-the-middle (AiTM) phishing** — a proxy site relays the real login page in real time, harvesting credentials *and* the resulting session cookie, MFA included. The robust defense is **phishing-resistant MFA**: FIDO2/WebAuthn keys or passkeys, whose cryptographic response is bound to the legitimate domain and does not work on a look-alike site.
- **SIM swapping** undermines SMS codes by moving the victim's number to the attacker's SIM — why SMS is the weakest acceptable factor.

### 1.6.2 Password attacks and defenses

Passwords are attacked at scale:

- **Brute force** tries combinations systematically — effective only against weak passwords or fast hash functions.
- **Credential stuffing** replays username/password pairs from breach corpora against other services, exploiting reuse. Automated and cheap, it consistently succeeds against consumer login pages.
- **Password spraying** tries a few common passwords across *many* accounts, staying under per-account lockout thresholds.

Defenses are well understood and often unimplemented:

- **Store passwords correctly**: never plaintext, never a fast hash. Use a dedicated **password-hashing function** — **Argon2id** (current recommendation), bcrypt, or scrypt — deliberately slow and memory-hard, with a unique random **salt** per password so rainbow tables and cross-account matching fail.
- **Rate limiting, lockout/backoff, and anomaly detection** on login endpoints.
- **Breached-password screening**: reject passwords appearing in known breach corpora (the NIST SP 800-63B model) — attackers try those first.
- **MFA** (§1.6.1), so a password alone is insufficient.

### 1.6.3 Federation, SSO, and modern protocols

**Single sign-on (SSO)** lets users authenticate once to an identity provider and access many applications, centralizing policy and deprovisioning. **SAML** is the XML-based enterprise standard; **OAuth 2.0** is an *authorization* framework (delegated access via tokens) often misdescribed as authentication; **OpenID Connect (OIDC)** adds a standardized identity layer on OAuth 2.0 and is the modern default. Most "OAuth vulnerabilities" are configuration errors — token scopes, lifetimes, redirect checks — not protocol breaks.

### 1.6.4 Privileged access and biometrics

**Privileged access management (PAM)** controls administrative accounts: vaulting credentials, just-in-time elevation instead of standing admin rights, session recording, separate admin accounts. **Biometrics** (fingerprint, face) are best understood as a convenient *local unlock* for a device-held key (as in passkeys), not as secrets — a face cannot be rotated after compromise, so biometrics should gate cryptographic keys, not replace them.

### Tools of the trade — identity

| Tool | What it is for |
|---|---|
| Microsoft Entra ID / Okta / Keycloak | Identity providers: SSO, MFA, federation (SAML/OIDC), lifecycle management (Keycloak is open source) |
| YubiKey and other FIDO2 keys | Hardware keys providing phishing-resistant MFA |
| CyberArk / BeyondTrust | PAM: credential vaulting, just-in-time elevation, session recording |
| Hashcat (see §1.5) | Auditing an organization's own password-hash strength after controlled extraction |
| Have I Been Pwned / breach-corpus APIs | Screening credentials against known breaches |

---

## 1.7 Application and Web Security

Most organizations are breached through software they wrote or software they run.

### 1.7.1 The OWASP Top 10

The **OWASP Top 10** is the industry's consensus list of critical web application risk categories (2021 edition):

- **Broken access control** (now #1) — users acting outside their permissions: viewing another customer's record by changing an ID in the URL (IDOR), or reaching admin functions as a normal user. A *logic* flaw scanners are poor at finding.
- **Injection** — untrusted input interpreted as code. **SQL injection** appends attacker SQL to a query; defenses are parameterized queries and least-privilege database accounts. Command, LDAP, and template injection share the root cause: mixing code and data.
- **Cross-site scripting (XSS)** — attacker script stored or reflected into pages other users view, executing in their browsers with their sessions. Defenses: contextual output encoding, framework auto-escaping, Content Security Policy as backstop.
- **Server-side request forgery (SSRF)** — the application is tricked into requesting internal addresses (cloud metadata endpoints are the classic target), becoming a proxy inside the perimeter.
- **Security misconfiguration** — default credentials, verbose errors, unnecessary features, overly permissive cloud storage (§1.8).
- **Vulnerable and outdated components** — known-vulnerable libraries used unknowingly. The 2017 Equifax breach (147 million records) came from an unpatched Apache Struts flaw for which a fix existed; Log4Shell (2021) showed the blast radius of a single component.
- **Cryptographic failures, authentication failures, software and data integrity failures** (insecure deserialization, unsigned updates — §1.12.3), and **insufficient logging and monitoring** complete the list.

### 1.7.2 The secure SDLC

Security is cheapest when built in. A **secure software development life cycle (SSDLC)** adds security requirements and **threat modeling** at design (asking "what can go wrong here?" — STRIDE is a common mnemonic), secure coding standards and review, automated testing in CI/CD, and penetration testing before release. The tooling layers:

- **SAST (static application security testing)** analyzes source code without running it — good at finding injection paths, prone to false positives.
- **DAST (dynamic application security testing)** attacks the running application from outside — good at configuration and runtime issues, blind to code it cannot reach.
- **SCA (software composition analysis) / dependency scanning** inventories third-party components and flags known CVEs.

**A note on responsible use:** exploitation tools such as Metasploit are dual-use — standard equipment for *authorized* testing, labs, and education, and a crime when used against systems you lack written authorization to test. Authorization, scope, and rules of engagement separate testing from intrusion.

### Tools of the trade — application security

| Tool | What it is for |
|---|---|
| Burp Suite | Standard intercepting proxy for manual web testing — intercepting, modifying, replaying HTTP requests |
| OWASP ZAP | Free, open-source web scanner/proxy (OWASP); a DAST staple in CI pipelines |
| Semgrep | Fast, pattern-based SAST with a large community ruleset and easy custom rules |
| Snyk | Developer-oriented SCA and container scanning with suggested fixes |
| Metasploit Framework | Standard exploitation framework for authorized penetration testing and exploit validation |
| Nuclei | Template-based scanner for fast, community-driven checks of known issues |

---

## 1.8 Cloud and Infrastructure Security

### 1.8.1 The shared responsibility model

Cloud providers secure the infrastructure *of* the cloud — facilities, hypervisors, managed-service internals. Customers remain responsible for security *in* the cloud: their data, identities, configurations, network rules, and (depending on IaaS vs. PaaS vs. SaaS) operating systems and applications. A public storage bucket is never the provider's fault.

### 1.8.2 Misconfiguration: the top cause

Consistent with the model above, **misconfiguration is the leading cause of cloud breaches**: public storage buckets, security groups open to 0.0.0.0/0, over-permissive IAM policies, publicly shared snapshots, exposed management ports. The 2019 Capital One breach (~100 million records) combined a misconfigured WAF with an SSRF attack (§1.7.1) that reached the cloud metadata service and harvested over-privileged credentials — three lessons of this chapter in one incident. **Cloud security posture management (CSPM)** tools find such misconfigurations continuously.

### 1.8.3 Cloud IAM and workload security

Cloud IAM is powerful and treacherous: policies compose across users, roles, groups, and resources, and effective permissions are often broader than intended. Core practices: no long-lived access keys for humans, short-lived role credentials for workloads, verified least-privilege policies, and organizational guardrails bounding what any account may do.

**Containers and Kubernetes** add their own surface: images must be scanned and built minimally; registries and build pipelines are supply-chain targets (§1.12.3); clusters fail open when the API server is exposed, RBAC is permissive, or containers run privileged. **Infrastructure as code (IaC)** is an opportunity as much as a risk: scanning templates pre-deployment catches the public bucket in review rather than in a breach report.

### Tools of the trade — cloud security

| Tool | What it is for |
|---|---|
| AWS Security Hub | Aggregates findings across AWS services/accounts, with compliance checks |
| Microsoft Defender for Cloud | Posture management and workload protection across Azure (and multi-cloud) |
| Google Cloud Security Command Center | Risk/threat dashboard for GCP assets, misconfigurations, findings |
| Prowler | Open-source auditing of AWS/Azure/GCP against hundreds of best-practice rules |
| Trivy | Fast scanner for images, filesystems, IaC — vulnerabilities, secrets, misconfigurations |
| Falco | Container/Kubernetes runtime security: anomalous behavior via system-call telemetry |

---

## 1.9 Security Operations

Prevention fails sometimes; operations is how organizations notice and act. A **security operations center (SOC)** is the people-process-technology function that monitors telemetry, triages alerts, and investigates.

### 1.9.1 SOC structure and the SIEM

SOCs are commonly tiered: **Tier 1** triages alerts and closes false positives; **Tier 2** investigates ambiguous incidents in depth; **Tier 3** handles advanced intrusions, malware analysis, and **threat hunting**.

The central technology is the **SIEM (security information and event management)** platform: it ingests logs from endpoints, firewalls, identity providers, cloud platforms, and applications, correlates them, and fires alerts from detection rules ("impossible travel" logins, a process spawning from a document, data staging followed by egress). **Detection engineering** — writing, testing, and tuning those rules against ATT&CK — balances coverage against the false-positive flood that burns out Tier 1. **SOAR (security orchestration, automation and response)** platforms automate the repetitive parts — enriching alerts, opening tickets, isolating hosts on approval.

### 1.9.2 Threat intelligence and threat hunting

**Threat intelligence** is evidence-based knowledge about adversaries. **Indicators of compromise (IOCs)** — malicious IPs, domains, file hashes — are useful but perishable (attackers rotate infrastructure); more durable are **TTPs** (tactics, techniques, procedures), hence ATT&CK mapping. **Threat hunting** is the proactive search for intrusions that evaded detection.

### 1.9.3 Digital forensics basics

**Digital forensics** fundamentals — evidence handling matters, especially if litigation or prosecution may follow:

- **Chain of custody** — a documented, unbroken record of who collected evidence, when, and how it was stored; gaps undermine admissibility.
- **Imaging** — bit-for-bit disk copies made with write-blockers so analysis never alters the original.
- **Order of volatility** — collect the most ephemeral evidence first: memory before disk.
- **Memory forensics** — RAM images reveal processes, injected code, connections, and credentials that never touch disk (essential against fileless malware, §1.3.1).

### Tools of the trade — security operations

| Tool | What it is for |
|---|---|
| Splunk | Commercial SIEM/log platform; powerful search (SPL) over machine data at scale |
| Elastic Security | SIEM built on the Elastic stack, with an open-source core and strong log analytics |
| Microsoft Sentinel | Cloud-native SIEM/SOAR integrated with the Microsoft ecosystem and Azure |
| TheHive / Cortex | Open-source incident case management (TheHive) and observable analysis/enrichment (Cortex) |
| Volatility | Standard open-source memory-forensics framework — processes, connections, artifacts from RAM images |
| Autopsy | Graphical forensics platform (on The Sleuth Kit) for disk image analysis and timelines |

---

## 1.10 Incident Response

An **incident** is an event that actually or potentially compromises security properties — a confirmed intrusion, ransomware detonation, data exfiltration — as opposed to the thousands of mere *events* and *alerts* a SOC processes.

### 1.10.1 The NIST life cycle

NIST SP 800-61 structures IR in four phases:

1. **Preparation** — an IR plan and team, out-of-band communication channels, forensic tooling, retainers with IR firms and counsel, tabletop exercises. Preparation is where incidents are won or lost.
2. **Detection and analysis** — determining whether an incident occurred, its scope, and severity. Analytically the hardest phase: initial alerts understate scope, and premature conclusions miss persistence mechanisms.
3. **Containment, eradication, and recovery** — *containment* stops the bleeding (isolating hosts, disabling accounts, blocking C2), trading speed against tipping off the attacker before scoping completes. *Eradication* removes the attacker's footholds — all of them. *Recovery* restores systems from known-good media under heightened monitoring.
4. **Post-incident activity (lessons learned)** — a blameless review: how did the attacker get in, why did detection take so long, which controls change? Findings feed back into preparation.

### 1.10.2 Breach notification duties

Serious incidents trigger legal obligations with hard deadlines. The EU's **GDPR** requires notifying the supervisory authority within 72 hours of becoming aware of a personal-data breach (unless unlikely to risk individuals' rights), and affected individuals when risk is high. The US has no single federal breach law for most sectors — a patchwork of state statutes and sector rules — but the SEC requires public companies to disclose material incidents on Form 8-K within four business days of determining materiality. Legal and communications workstreams therefore run *in parallel* with technical response.

### Tools of the trade — incident response

| Tool | What it is for |
|---|---|
| Velociraptor | Open-source DFIR platform for fleet-wide artifact collection and hunting |
| KAPE | Rapid triage collection of forensic artifacts from Windows systems |
| TheHive (see §1.9) | Case management for incidents, tasks, and evidence |
| Sigma | Generic, shareable detection-rule format convertible to many SIEM query languages |

---

## 1.11 Vulnerability and Risk Management

### 1.11.1 Vulnerabilities: CVE and CVSS

A **CVE (Common Vulnerabilities and Exposures)** entry is the public identifier for a disclosed vulnerability — "CVE-2021-44228" (Log4Shell) names one specific flaw so vendors, scanners, and defenders all mean the same thing. Severity is commonly scored with **CVSS (Common Vulnerability Scoring System)**, a 0–10 scale built from exploitability and impact metrics. CVSS is a *severity* score, not a *risk* score: a CVSS-9.8 flaw in software you do not run is less urgent than a CVSS-7 flaw on an internet-facing, actively exploited system. Mature programs prioritize by combining CVSS with exposure, asset criticality, and intelligence on actual exploitation (CISA's KEV catalog is the canonical "patch these first" list).

**Patch management** is the operational loop: inventory assets, scan, prioritize, test and deploy patches, verify remediation. Its chronic failure modes are unknown assets and patch latency on edge devices, which ransomware groups exploit within days of disclosure.

### 1.11.2 Penetration testing and red teaming

A **penetration test** is an authorized, scoped attempt to exploit vulnerabilities in defined systems, reporting what was found and how to fix it. A **red team** engagement is broader: goal-oriented emulation of a real attacker (often mapped to a threat group's ATT&CK techniques) against the whole organization, testing *detection and response* as much as prevention. All require written authorization, scope, and rules of engagement.

### 1.11.3 Risk assessment and governance

Risk assessment formalizes §1.1.2: **qualitative** assessment rates likelihood and impact on ordinal scales (low/medium/high); **quantitative** assessment assigns money values (annualized loss expectancy), though inputs are estimates best presented as ranges, not false precision.

Governance frameworks organize the program:

- **NIST Cybersecurity Framework (CSF 2.0)** — a voluntary, outcome-based framework (Govern, Identify, Protect, Detect, Respond, Recover) used worldwide as a program skeleton.
- **ISO/IEC 27001** — the international standard for an information security management system (ISMS); certifiable, often required contractually.
- **CIS Controls** — a prioritized, technically concrete safeguard list.

**Compliance** regimes add legal force to subsets of security: **PCI DSS** governs anyone handling payment-card data; **SOC 2** is an audit framework over trust services criteria common in B2B software; the **GDPR** imposes security duties ("appropriate technical and organisational measures") on handlers of EU personal data, backed by substantial fines. Compliance is a floor, not a ceiling: organizations have been PCI-compliant on paper while breached through gaps the standard did not cover — *being audited* is not *being secure*.

### Tools of the trade — vulnerability and risk management

| Tool | What it is for |
|---|---|
| Tenable Nessus / Qualys VMDR | Enterprise vulnerability scanning and remediation tracking |
| OpenVAS (Greenbone) | Open-source vulnerability scanner |
| NVD (National Vulnerability Database) | US government repository enriching CVEs with CVSS scores and references |
| CISA KEV Catalog | Vulnerabilities known to be exploited in the wild — the top patching priority |
| BloodHound | Maps Active Directory attack paths (privilege relationships) — a bridge to the graph methods of later chapters |

---

## 1.12 Emerging Areas

### 1.12.1 AI and ML security

Machine-learning systems introduce their own attack surface — ML used *by* attackers, and ML *as* a target:

- **Evasion / adversarial examples** — inputs crafted to make a model misclassify: a perturbed image, or a fraudulent transaction shaped to sit inside the model's "normal" region.
- **Poisoning** — corrupting training data or labels so the model learns attacker-favorable behavior; a risk wherever models train on weakly verified data.
- **Model theft and inversion** — querying an API to clone a model, or extracting training-data information (membership inference, model inversion) from its outputs.
- **LLM application security** — LLM apps add **prompt injection**: untrusted text (a web page, an email, a document) containing instructions the model obeys, potentially overriding the developer's instructions and abusing the app's tools and data. Direct and indirect injection are the central unsolved problem of LLM app security; defenses are architectural — least-privilege tools, separating untrusted content from instructions, human approval for consequential actions — not a filter. OWASP publishes a dedicated Top 10 for LLM applications.

### 1.12.2 IoT and OT security

**IoT** devices ship with weak defaults, infrequent updates, and long lives; conscripted into botnets (the 2016 Mirai botnet, built from cameras with default passwords, produced record DDoS attacks), they are both targets and weapons. **Operational technology (OT)** — industrial control systems for power, water, manufacturing, pipelines — inverts IT priorities: availability and physical safety outrank confidentiality, patching windows are rare, protocols lack authentication. The 2021 Colonial Pipeline incident and Stuxnet (which destroyed centrifuges) mark the stakes. Defenses: IT/OT segmentation (the Purdue model), passive monitoring (active scanning can crash fragile devices), strict control of conduits.

### 1.12.3 Supply-chain attacks: SolarWinds

A **supply-chain attack** compromises a trusted component — vendor software, an update mechanism, a widely used library — to reach all its users at once. The defining case is **SolarWinds (2020)**: attackers attributed to a nation-state service penetrated the build environment and inserted a backdoor (SUNBURST) into a legitimate, *digitally signed* update of the Orion software. Roughly 18,000 organizations installed the trojanized update; the attackers then selected high-value targets — government agencies, security firms — for second-stage espionage. Every control worked as designed and it did not matter: the signature was valid because the *build system* was compromised. The lessons reshaped practice: software bills of materials (SBOMs), build-integrity frameworks (e.g., SLSA) and verifiable provenance, treating vendor software as untrusted code requiring monitoring, and egress monitoring — the backdoor was ultimately visible in network behavior. The pattern recurs at smaller scale (compromised packages, typosquatted libraries), making dependency hygiene (§1.7.2) front-line.

### Tools of the trade — emerging areas

| Tool | What it is for |
|---|---|
| MITRE ATLAS | ATT&CK-style knowledge base for attacks on AI/ML systems |
| Giskard / PyRIT | Testing LLM apps and ML models for vulnerabilities, incl. prompt injection (PyRIT is Microsoft's red-teaming toolkit) |
| Syft / SBOM generators | Producing software bills of materials so component risk can be inventoried |
| Sigstore (cosign) | Signing and verifying software artifacts and build provenance |
| Claroty / Dragos | OT/ICS security monitoring for industrial environments |

---

---

## 1.13 Solving the Problems: A Defense Playbook

The preceding sections described how attacks work. This section inverts the question: for each major problem, what does a working solution actually look like? The pattern to notice is that every serious answer has three parts — **preventive controls** that stop the attack or shrink its reach, **detective controls** that notice it when prevention fails, and **response and recovery** capability that limits damage and restores service. A control set missing any leg is fragile: prevention alone assumes perfection, detection without response is just well-documented loss, and recovery without prevention means restoring into the same hole. This is defense in depth (§1.1.3) made concrete, problem by problem.

### 1.13.1 Malware and ransomware

Prevention starts with reducing what can execute and what it can reach. **Application allowlisting** (Microsoft AppLocker, WDAC) permits only approved binaries to run; **macro policies** disable Office macros from the internet by default; email gateways (Proofpoint, Mimecast, Microsoft Defender for Office 365) detonate attachments in sandboxes before delivery. **Least privilege** does quiet, decisive work here: ransomware running as a standard user cannot encrypt shares it cannot write to, so removing local admin rights and tiering administrative accounts caps the blast radius. Patching internet-facing systems on a short SLA — days, not quarters, for exploited vulnerabilities — closes the vulnerability-scanning entry point.

Detection is behavioral. **EDR** platforms (CrowdStrike Falcon, Microsoft Defender for Endpoint, SentinelOne) watch process trees, memory, and file-system behavior — mass file renames with high entropy, shadow-copy deletion, credential dumping — rather than matching signatures, which is how fileless and never-before-seen malware gets caught. **Canary files** planted in shares trip an alert the moment encryption begins.

Response and recovery hinge on one asset: **backups the attacker cannot reach**. The working standard is the 3-2-1 rule (three copies, two media, one offsite) hardened with **immutable or offline copies** — object-lock storage (S3 Object Lock, Veeam immutability), air-gapped tape, or a backup account with credentials separate from production, so a compromised domain admin cannot delete them. Backups must be *tested* by restoring, because an untested backup is a hypothesis. Double extortion (§1.3) means recovery is only half the answer; the other half is minimizing what can be stolen in the first place — data classification, retention limits, and egress monitoring (§1.13.8).

### 1.13.2 Network intrusion

Prevention is about shrinking and dividing the network. **Segmentation** separates user workstations, servers, OT, and guest traffic so a foothold in one zone is not a foothold everywhere; **microsegmentation** (Illumio, VMware NSX, cloud security groups) pushes this to per-workload rules. **Next-generation firewalls** (Palo Alto, Fortinet) filter by application and user identity, not just port; exposed services are minimized, and remote access moves from broad VPNs to **ZTNA** (zero trust network access — Zscaler, Cloudflare Access) that grants per-application access after identity and device checks.

Detection comes from watching traffic, because encrypted payloads still leak metadata. **Network detection and response (NDR)** tools (Zeek, Suricata, Vectra, Darktrace) log connections, DNS queries, and TLS fingerprints; beaconing to command-and-control, unusual east-west movement, and protocol anomalies stand out against baselines. Response is containment: isolate the host at the switch or EDR, block the C2 domain, and hunt the same indicators across the fleet before reimaging anything — wiping the first machine found destroys the evidence needed to find the rest.

### 1.13.3 Credential attacks and phishing

This is the highest-leverage problem in the chapter, because valid credentials are behind a large share of breaches. The preventive centerpiece is **phishing-resistant MFA**: FIDO2 security keys and **passkeys** (WebAuthn) bind the credential to the legitimate site's origin, so a lookalike phishing page simply cannot elicit a usable response — defeating both credential harvesting and adversary-in-the-middle relays (§1.6). Around it: **conditional access** (Microsoft Entra ID, Okta) that weighs device health, location, and sign-in risk before granting access; breached-password screening and rate limiting against credential stuffing; DMARC/SPF/DKIM enforcement so the organization's own domain cannot be spoofed; and external-email banners plus one-click phish reporting to turn users into sensors.

Detection watches authentication itself: impossible travel, token replay, MFA fatigue patterns (repeated push prompts), and **identity threat detection** (Microsoft Defender for Identity, Okta ThreatInsight) flagging anomalous sign-ins. Response is fast revocation — kill sessions and tokens, not just reset the password, since stolen session cookies survive password changes.

### 1.13.4 Web and application vulnerabilities

Prevention is the secure SDLC (§1.7.2) operated seriously: parameterized queries and output encoding as non-negotiable coding standards, **SAST** (Semgrep, CodeQL) and **dependency scanning** (Snyk, Dependabot) in CI, **DAST** against running applications, and secrets scanning so credentials never reach repositories. A **web application firewall** (Cloudflare, AWS WAF) buys time against known exploit patterns while code is fixed — virtual patching, not a substitute for patching. Authorization checks on every object (the broken-access-control lesson) and rate limiting on sensitive endpoints round out the preventive layer.

Detection relies on application-layer logging — authentication failures, authorization denials, anomalous query patterns — fed to the SIEM, plus runtime protection (RASP) in high-value apps. Response means patching under SLA, rotating any exposed secrets, and checking logs backward for exploitation before the fix, because the vulnerability was live before it was known.

### 1.13.5 Cloud misconfiguration

Cloud breaches are usually configuration breaches (§1.8.2), so the solution is continuous, automated checking rather than periodic audits. **CSPM** tools (Wiz, Prisma Cloud, Microsoft Defender for Cloud) scan accounts for public storage, open security groups, unencrypted volumes, and over-permissive IAM, and increasingly **auto-remediate** the clear-cut cases. **Infrastructure as code** (Terraform) with policy checks in the pipeline (Checkov, OPA) prevents misconfiguration from being deployed at all, and guardrails — SCPs in AWS Organizations, Azure Policy — make dangerous states impossible rather than merely detected. Least-privilege IAM, short-lived credentials, and workload identity instead of stored keys limit what any single mistake exposes. Detection is cloud audit logging (CloudTrail, Azure Activity Log) alerting on privilege escalation and unusual API calls; response is revoking keys, snapshotting for forensics, and fixing the policy that allowed the state, not just the resource.

### 1.13.6 Insider threat

Insiders abuse legitimate access, so prevention is structural: least privilege with **just-in-time elevation** (CyberArk, BeyondTrust, Entra PIM) so standing privilege is rare, separation of duties on sensitive actions, data-loss-prevention controls on bulk export, and prompt, complete deprovisioning when people leave. Detection is behavioral — **UEBA** (user and entity behavior analytics, §1.15) baselines each user's normal data access and flags mass downloads, off-hours access to unrelated systems, or a departing employee staging files. Response must be coordinated with HR and legal from the first alert; insider cases are employment and sometimes criminal matters, and sloppy handling destroys both evidence and trust.

### 1.13.7 Supply-chain compromise

SolarWinds (§1.12.3) taught that a valid signature proves origin, not safety. Prevention: **SBOMs** (Syft) to know what components are inside your software, pinned and vetted dependencies, private artifact registries that proxy and scan upstream packages, and build-integrity frameworks (**SLSA**, Sigstore/cosign) that make provenance verifiable. Vendor risk assessment and contractual security requirements extend the perimeter contractually. Detection assumes some component will still be compromised: egress monitoring catches backdoors phoning home, EDR watches trusted software behaving untrustedly, and anomaly detection on update traffic flags the unusual. Response is the ability to answer "are we affected?" in hours — which is exactly what the SBOM buys — then isolate, roll back to a known-good version, and rotate credentials the component could reach.

### 1.13.8 Data exfiltration

Exfiltration is the monetization step for extortion and espionage, so it deserves its own controls. Prevention: **data classification** so you know what matters, encryption with managed keys, DLP (Microsoft Purview, Netskope, Zscaler) on email, endpoints, and cloud apps, and egress filtering that allows only sanctioned destinations from servers. Detection: volume anomalies (a workstation uploading gigabytes), DNS tunneling signatures, uploads to personal storage or paste sites, and CASB visibility into shadow SaaS. Response: cut the channel, scope what left from logs, and start the notification clock (§1.10.2) — which is why logging egress *before* an incident matters.

### 1.13.9 The playbook at a glance

| Problem | Prevent | Detect | Respond / recover |
|---|---|---|---|
| Malware / ransomware | Allowlisting, macro policy, least privilege, fast patching | EDR behavior analytics, canary files | Immutable/offline backups, tested restores, host isolation |
| Network intrusion | Segmentation, NGFW, ZTNA | Zeek/Suricata, NDR, DNS analytics | Isolate hosts, block C2, fleet-wide indicator hunt |
| Credential attacks / phishing | FIDO2/passkeys, conditional access, DMARC | Impossible travel, token replay, ITDR | Revoke sessions/tokens, reset credentials |
| Web/app vulnerabilities | Secure SDLC, SAST/DAST/SCA, WAF | App logging to SIEM, RASP | Patch under SLA, rotate secrets, retrospective log review |
| Cloud misconfiguration | CSPM, IaC policy checks, guardrails, least-privilege IAM | CloudTrail/activity-log alerting | Revoke keys, fix the policy, forensic snapshot |
| Insider threat | JIT elevation, separation of duties, DLP, deprovisioning | UEBA baselines, bulk-export alerts | HR/legal-coordinated investigation |
| Supply-chain compromise | SBOM, pinned dependencies, SLSA/Sigstore, vendor review | Egress monitoring, EDR on trusted software | Scope via SBOM, roll back, rotate exposed credentials |
| Data exfiltration | Classification, encryption, DLP, egress filtering | Volume anomalies, DNS tunneling, CASB | Cut channel, scope loss, notification duties |

Two cross-cutting disciplines make the table work. **Patching SLAs** tied to exploitation reality — internet-facing and known-exploited flaws (CISA's KEV catalog) in days, everything else on a risk-ranked cadence — remove the vulnerabilities attackers actually use. And **segmentation plus least privilege** ensure that when (not if) a layer fails, the failure is a contained incident rather than a company-wide event. No single control suffices because attackers route around any one of them; the stack works because defeating it requires defeating several independent mechanisms at once, while the defender needs only one of them to notice.

### Tools of the trade — the defense playbook

| Tool | What it is for |
|---|---|
| CrowdStrike Falcon / Defender for Endpoint / SentinelOne | Behavioral EDR: prevention, detection, and host isolation |
| Veeam / S3 Object Lock | Immutable backups ransomware cannot encrypt or delete |
| Illumio / Zscaler / Cloudflare Access | Microsegmentation and zero trust network access |
| Entra ID Conditional Access / Okta | Risk-based access decisions; FIDO2/passkey enforcement |
| Wiz / Prisma Cloud / Defender for Cloud | CSPM: finding and fixing cloud misconfiguration continuously |
| Microsoft Purview / Netskope | DLP and CASB: controlling where data can go |

---

## 1.14 New Approaches to Fighting Cybercrime

The playbook above is necessary but not sufficient: it is largely the discipline of the last two decades, executed well. Attackers industrialized — ransomware-as-a-service, initial-access brokers, AI-generated phishing at scale — and defense has responded with architectural shifts rather than more of the same controls. This section surveys the approaches that define modern practice.

### 1.14.1 Zero trust in practice

Zero trust (§1.1.5) stops being a slogan when it becomes specific mechanisms. **Identity becomes the perimeter**: every request carries a verified identity (user or workload), a device-health signal, and context, and a policy engine decides per session — implemented in Entra ID Conditional Access, Okta, Google BeyondCorp, and ZTNA products. **Microsegmentation** replaces the flat internal network with per-workload rules, so lateral movement requires defeating policy at every hop. **Continuous verification** replaces the one-time login: session risk is re-evaluated as signals change, and access is revoked mid-session when a device falls out of compliance. The design assumption throughout is **assume breach** — the question is not how to keep attackers out forever, but how little they can reach and how quickly they are seen once in.

### 1.14.2 Deception technology

Deception turns the attacker's need to explore into a detection opportunity. **Honeypots** — decoy systems that no legitimate user should touch (Canarytokens, Thinkst Canary; open-source T-Pot) — produce alerts with almost no false positives, because any interaction is suspicious by definition. **Honeytokens** generalize the idea to data: fake credentials in a password vault, a decoy database record, a canary AWS key committed where a thief would find it. When the token is used, you learn not just that you were breached but what the attacker took and where they are operating from. Deception is cheap, quiet, and uniquely informative; its alerts deserve immediate investigation precisely because they so rarely fire innocently.

### 1.14.3 Collective defense and threat intelligence sharing

No organization sees enough attacks alone. **Information Sharing and Analysis Centers (ISACs)** — FS-ISAC for finance, H-ISAC for health, and their peers — pool indicators and incident lessons within sectors. Machine-readable sharing runs on **STIX/TAXII**, the standard format and transport for threat intelligence, with **MISP** the widely used open-source platform for collecting, correlating, and redistributing it. Commercial feeds (Recorded Future, Mandiant, CrowdStrike Intelligence) add adversary tracking: which group, which infrastructure, which techniques — so a defender can prioritize the ATT&CK techniques their actual adversaries use rather than all of them. The shift is from defending against generic "hackers" to defending against named, tracked opponents whose next move is partially predictable.

### 1.14.4 Threat hunting, purple teaming, and breach-and-attack simulation

Detection rules catch known patterns; **threat hunting** assumes some intrusions match no rule and sends analysts looking for them hypothesis-first — "if an attacker used valid accounts here, what would the logs show?" — using ATT&CK as the hypothesis menu. **Purple teaming** collapses the red/blue divide: attackers and defenders work the same scenario together, executing a technique and immediately checking whether telemetry and alerts caught it, then fixing the gap on the spot. **Breach-and-attack simulation (BAS)** platforms (SafeBreach, AttackIQ, Picus) automate that loop continuously, safely emulating adversary techniques against production controls to measure — rather than assume — that detections still fire after every configuration change. The common thread: security posture as a measured quantity, re-verified constantly, instead of an annual audit finding.

### 1.14.5 Attack surface and exposure management

You cannot defend assets you do not know exist. **External attack surface management (EASM)** tools (Censys, Palo Alto Cortex Xpanse, Microsoft Defender EASM) continuously discover an organization's internet-facing footprint — forgotten subdomains, shadow cloud accounts, exposed databases — from the attacker's viewpoint. The broader discipline, **continuous threat exposure management (CTEM)**, extends this inward: inventory everything, prioritize by exploitability and business impact, and validate that remediation actually reduced exposure. It replaces the scan-and-patch treadmill (§1.11) with a risk-ordered program aimed at the paths attackers would really take.

### 1.14.6 Secure by design and memory-safe languages

A large share of exploited vulnerabilities are memory-safety bugs — buffer overflows, use-after-free — in C and C++. The structural fix is writing new code in **memory-safe languages** (Rust, Go, Java, C#), which eliminate whole vulnerability classes by construction; CISA, the NSA, and major vendors now advocate this explicitly, and Rust is entering operating-system kernels and critical infrastructure. **Secure by design** generalizes the principle: default-secure configurations, safe APIs that make the insecure path hard, and vendors accepting responsibility for product security outcomes rather than shipping defaults customers must harden. It is slower than any tool purchase and worth more.

### 1.14.7 Passwordless authentication

Passkeys (§1.6, §1.13.3) deserve emphasis as an approach, not just a control: they remove the shared secret entirely. There is no password to phish, reuse, stuff, or leak from a breached database — the server stores only a public key. Platform passkeys (Apple, Google, Microsoft) sync across a user's devices, addressing the usability objection that kept hardware keys niche. Every account moved to passkeys deletes an entire attack category rather than mitigating it, which is why identity teams treat passwordless rollout as a multi-year strategic program.

### 1.14.8 Confidential computing and privacy-preserving cryptography

Encryption protects data in transit and at rest; **confidential computing** protects it *in use*. Hardware **trusted execution environments** — Intel SGX/TDX, AMD SEV-SNP, ARM CCA, and cloud offerings built on them (Azure confidential VMs, AWS Nitro Enclaves, Google Confidential Computing) — run code in enclaves whose memory even the host operating system and cloud operator cannot read, with **remote attestation** proving what code is running. **Homomorphic encryption** goes further, computing directly on ciphertext; it remains computationally expensive but is practical for narrow tasks like private set intersection and encrypted search. Together these techniques let organizations process sensitive data — including across institutional boundaries, as in cross-bank fraud analysis — without ever exposing it in plaintext.

### 1.14.9 Post-quantum cryptography migration

A sufficiently capable quantum computer running Shor's algorithm would break RSA and elliptic-curve cryptography (§1.5.6). The threat is already operational through **"harvest now, decrypt later"**: adversaries record encrypted traffic today to decrypt when the hardware exists, which makes long-lived secrets vulnerable now. NIST standardized the replacements in 2024 — **ML-KEM** (key encapsulation, FIPS 203), **ML-DSA** (signatures, FIPS 204), and SLH-DSA (FIPS 205) — and major platforms are deploying hybrid key exchange (classical plus ML-KEM) in TLS. The defensive approach is **crypto-agility**: inventorying where cryptography lives (a cryptographic bill of materials), abstracting algorithms behind replaceable interfaces, and migrating by data lifetime — longest-lived secrets first — rather than in a panic when the deadline arrives.

### 1.14.10 Disrupting criminal infrastructure

Defense increasingly goes on offense against the business model. **Takedowns and sinkholing** — seizing or redirecting botnet command-and-control domains through registrar, registry, and court action — have disrupted operations from Emotet to QakBot, often through public-private coalitions (Europol operations, the Shadowserver Foundation's remediation feeds). **Following the money** targets the cash-out layer: sanctions on mixers and exchanges, blockchain analytics (Chainalysis, TRM Labs) tracing ransom payments, and seizure of criminal wallets. Each disruption raises attacker cost and buys defenders time, even if groups re-form; the goal is to make cybercrime less profitable and less reliable as a business.

### 1.14.11 Insurance and regulation as levers

Two non-technical forces now shape security investment. **Cyber insurance** underwriting demands specific controls — MFA, EDR, immutable backups, tested incident plans — as conditions of coverage, effectively outsourcing a baseline standard to the market; insurers' claims data also prices risk in a way boards understand. **Regulation** does the same by law: SEC incident-disclosure rules, the EU's NIS2 and DORA, state privacy laws, and sector mandates convert good practice into obligation, with breach-notification clocks (§1.10.2) forcing the logging and readiness that make response possible. Neither replaces engineering, but both change what gets funded — and defenders who understand them get their controls bought.

### Tools of the trade — new approaches

| Tool | What it is for |
|---|---|
| Thinkst Canary / Canarytokens | Deception: honeypots and honeytokens with near-zero false positives |
| MISP | Open-source threat-intelligence sharing (STIX/TAXII) |
| SafeBreach / AttackIQ / Picus | Breach-and-attack simulation: continuously validating detections |
| Censys / Cortex Xpanse | External attack surface discovery from the attacker's viewpoint |
| AWS Nitro Enclaves / Azure confidential VMs | Confidential computing: processing data inside attested enclaves |
| Chainalysis / TRM Labs | Blockchain analytics: tracing criminal funds to cash-out points |

---

## 1.15 Machine Learning Approaches to Cybersecurity

Machine learning is now load-bearing in security products — the EDR, email filter, and fraud scorer you met earlier in this book are ML systems — and it is also where data scientists most often go wrong, because security data violates the assumptions of ordinary ML in instructive ways. This section is written for the practitioner who will build or evaluate these models.

### 1.15.1 Why security ML is hard

Four properties distinguish security problems from, say, recommendation or forecasting.

**Extreme class imbalance.** Attacks are rare by design. A mail stream might contain one targeted phish per hundred thousand messages; a network, a handful of malicious flows among billions. Models optimize for the majority class unless forced not to, and accuracy becomes a meaningless metric — predicting "benign" always scores 99.999%.

**The base-rate fallacy** follows. Suppose, illustratively, a detector with 99% sensitivity and 99% specificity screens 1,000,000 events of which 100 are attacks. It catches 99 attacks — and raises roughly 10,000 false alarms (1% of the 999,900 benign events). Precision is about 1%: ninety-nine of every hundred alerts are noise, and analysts learn to ignore the tool. Security ML is therefore not mainly a classification problem; it is an **alert-budget problem** — how much true signal can you deliver within the number of alerts humans can actually investigate?

**Adversarial adaptation and concept drift.** The data-generating process reads your defenses and changes. Malware authors test against popular engines; phishing kits rotate infrastructure hourly; a model trained on last year's attacks decays on a timescale of weeks to months. **Concept drift** here is not weather — it is an opponent.

**Label scarcity and delay.** Ground truth arrives late and incomplete: breaches are discovered months after intrusion, many attacks are never confirmed, and labeling requires scarce analyst time. Training sets are therefore biased toward attacks that were caught, which is a biased sample of attacks.

None of this makes ML useless — it makes framing decisive. The wins come from ranking and triage (putting the most suspicious 0.1% in front of analysts), from features that capture behavior rather than identity, and from evaluation that respects time and alert budgets (§1.15.6).

### 1.15.2 Detection use cases and methods

**Malware classification.** The classic formulation is static: extract features from the file without running it — byte n-grams, header fields, imported functions, strings, section entropy — and classify. The **EMBER** dataset (millions of labeled Windows PE files with extracted features) made this a benchmark problem, and gradient-boosted trees (LightGBM, XGBoost) on EMBER-style features remain hard to beat; deep models on raw bytes (MalConv-style CNNs) compete where data is plentiful. **Dynamic analysis** complements statics: detonate the sample in a sandbox (Cuckoo/CAPE) and classify the behavior trace — API calls, file and registry operations, network requests — which catches packed and obfuscated samples whose static form is meaningless. Production AV/EDR ensembles both, plus reputation and prevalence signals.

**Network intrusion detection.** Flow records (NetFlow/IPFIX: duration, bytes, packet-size statistics, port, protocol) turn traffic into tabular data suited to gradient boosting and random forests; the **CIC-IDS2017** and **UNSW-NB15** datasets are the standard public benchmarks, with the caveat that their attack mixes age quickly. Because labeled attacks are scarce, **anomaly detection** is common: autoencoders trained on benign traffic flag flows they cannot reconstruct — the **Kitsune** system showed this works online, per-device, with an ensemble of small autoencoders. DNS deserves special mention: **DGA detection** (classifying algorithmically generated domains by character-level features or small neural nets) and DNS-tunneling detection (query length, entropy, volume) catch C2 channels that hide in a protocol everyone must allow.

**Phishing detection.** Three feature families combine: **URL/lexical features** (length, entropy, brand names in subdomains, punycode, newly registered domains), **content features** (NLP over email text — transformer classifiers now standard), and **visual similarity** (rendering the page and comparing screenshots or DOM structure against the brand being impersonated). Email security platforms (Proofpoint, Abnormal Security) ensemble these with sender-behavior baselines: does this executive normally send payment requests from this infrastructure?

**Insider threat and UEBA.** With almost no positive labels, user-behavior analytics is anomaly detection over people: baselines of logon times, data volumes, systems touched, and peer-group comparison (your behavior vs. your team's), scored by isolation forests, autoencoders, or Bayesian risk accumulation. The **LANL** authentication dataset (multi-source logs from Los Alamos National Laboratory, with red-team events) is the public research corpus. UEBA output is a risk score for investigation, never an accusation — false positives here accuse employees.

**Log anomaly detection.** System logs are sequences; **DeepLog**-style models (LSTMs or transformers over log-template sequences) learn normal orderings and flag improbable next events, catching failures and intrusions that no single log line reveals. Parsing (Drain-style template extraction) is half the engineering.

**Vulnerability prioritization.** Not all CVEs matter. **EPSS** (Exploit Prediction Scoring System) models the probability a vulnerability will be exploited in the wild from CVE features, exploit-code availability, and threat-intel signals — a ranking problem that, combined with CVSS severity and asset exposure, tells patching teams what to fix first (§1.11). It is ML in service of the playbook rather than detection, and among the highest-value uses in this section.

### 1.15.3 Graph ML for security

Attacks are relational: an intruder moves host to host, a botnet shares infrastructure, a fraud ring shares devices. Representing entities and their interactions as a graph — the subject of Chapter 3 — turns these patterns into features and embeddings. **Lateral movement** detection models authentication graphs (user → host edges from logon logs) and flags edges that are anomalous in structure: first-time access, unusual paths, privilege-escalating routes. **C2 and botnet infrastructure** analysis clusters domains and IPs by shared registration, resolution, and certificate patterns, so taking down one node exposes its siblings. **Graph neural networks** learn node representations that propagate suspicion — an unknown domain resolving to infrastructure shared with known-bad domains inherits risk. Vendor platforms (Vectra, Darktrace, Microsoft Defender's entity graph) productize versions of this; the methods are exactly those developed in Chapter 3, applied to hosts, identities, and infrastructure instead of accounts and payments.

### 1.15.4 LLMs and agents in defense

Large language models have entered the SOC as force multipliers for the human bottleneck. **Alert triage and investigation copilots** (Microsoft Security Copilot, CrowdStrike Charlotte AI, Google Gemini in SecOps) summarize incidents, translate queries into KQL/SPL, explain obfuscated scripts, and draft the analyst's report. **Agentic investigation** goes further: an LLM-driven agent with tool access — querying the SIEM, enriching indicators, checking asset context — assembles the evidence chain for a verdict a human approves, the same human-in-the-loop pattern as the fraud-alert agent elsewhere in this book. **Threat-intelligence extraction** turns unstructured reporting into structured STIX objects for MISP. The limits are the familiar ones, sharpened: hallucinated indicators are dangerous, prompt injection (§1.12.1) can arrive inside the very logs and emails being analyzed, and an agent with write access to response actions needs least-privilege tooling and approval gates. LLMs compress analyst time; they do not replace the detection engineering underneath.

### 1.15.5 Adversarial ML against security models

Security models are attacked directly (§1.12.1). **Evasion** is the everyday case: malware authors add benign sections, rename imports, or pad files to push a classifier's score below threshold — often testing against the vendor's own product until it passes. **Poisoning** targets retraining pipelines that ingest user feedback or weakly labeled telemetry; a patient attacker who can get malicious samples labeled benign teaches the model to allow them. **Model extraction** queries an API to clone its decision boundary for offline evasion testing. Defenses are layered, as everywhere in this chapter: **robust features** that are expensive to fake (behavioral traces over static strings), **adversarial training** with generated evasive variants, ensemble diversity so one boundary is not the whole defense, rate limiting and query monitoring against extraction, signed and curated training data with label provenance, and — most important — monitoring production score distributions and outcomes for the drift that signals adaptation, with rapid retraining as the response. Assume the model will be probed; design so probing is visible and its lessons expire quickly.

### 1.15.6 Evaluation done right

Most security-ML failures are evaluation failures. The working rules:

- **Precision at a fixed alert budget** is the headline metric: of the top *k* alerts per day your team can investigate, how many are real? Report recall at that budget alongside it.
- **PR-AUC over ROC-AUC**: with extreme imbalance, ROC-AUC flatters — a model can score 0.99 while precision at any usable threshold is poor. The precision-recall curve shows what analysts will experience.
- **Time-based splits, never random splits**: train on the past, test on the future. Random splits leak near-duplicate samples (the same malware family, the same campaign) across the boundary and report fantasy performance. Group-aware splitting — by malware family, campaign, or customer — is the stricter version.
- **Leakage discipline**: features must exist at decision time. A feature derived from the investigation outcome, or from infrastructure only known-bad in hindsight, inflates offline scores and vanishes in production.
- **Measure decay**: report performance by week since training. The decay curve, not the launch-day score, determines retraining cadence and true operating cost.

### 1.15.7 Datasets and tools

| Resource | What it is for |
|---|---|
| EMBER | Labeled PE malware features; the static-classification benchmark |
| CIC-IDS2017 / UNSW-NB15 | Flow-based network intrusion detection benchmarks |
| LANL auth logs | Authentication-graph and insider-threat research |
| scikit-learn / LightGBM / XGBoost | The workhorse stack for tabular security features |
| PyTorch / PyTorch Geometric | Deep models: byte CNNs, sequence models, GNNs |
| CrowdStrike / Darktrace / Vectra / Microsoft Defender | Vendor ML in production: EDR, NDR, UEBA, identity risk |

The through-line of this section is the through-line of the chapter: ML is one layer in a stack. It ranks, triages, and notices patterns at a scale humans cannot, inside architectures — segmentation, least privilege, phishing-resistant identity, immutable backups — that bound the cost of the cases it misses. Build it with honest evaluation and drift monitoring, and it earns its place; deploy it as a magic detector, and the base rate will collect its debt in analyst trust.

### Tools of the trade — ML for security

| Tool | What it is for |
|---|---|
| EMBER + LightGBM | Malware classification baseline that still sets the bar |
| Kitsune (autoencoder NIDS) | Online, per-device network anomaly detection |
| EPSS (FIRST.org) | Exploitation-probability scores for patch prioritization |
| Microsoft Security Copilot / Charlotte AI | LLM copilots for SOC triage and investigation |
| MITRE ATLAS | Catalog of attacks on ML systems, for threat-modeling your own models |

---

---

## Chapter Summary

- Security protects five properties — **confidentiality, integrity, availability, authenticity, non-repudiation** — and risk is managed by reducing vulnerabilities, likelihood, and impact, never by eliminating threats.
- **Defense in depth**, **least privilege**, and **zero trust** limit what any single failure costs; Bell-LaPadula and Biba formalize the same intuitions.
- Threat actors range from nation-states to ransomware affiliates to insiders; the **kill chain** and **MITRE ATT&CK** map how intrusions unfold, beginning with OSINT-driven reconnaissance.
- Modern **malware** — ransomware with double extortion, RATs, fileless techniques, stealers — is countered by behavioral **EDR**, not signatures alone.
- **Network security** layers firewalls, IDS/IPS, segmentation, VPNs, and TLS over a TCP/IP stack never designed for adversaries; network telemetry (Zeek, Suricata) is a rich detection source.
- **Cryptography** rarely fails mathematically; it fails in randomness, key storage, and homebrew constructions. Hybrid encryption, PKI, and TLS 1.3 with forward secrecy are the working machinery.
- **Identity** is the modern perimeter: phishing-resistant MFA (FIDO2/passkeys), Argon2id storage, breached-password screening, and PAM defeat the credential attacks behind most breaches.
- **Application security** centers on the OWASP Top 10 — above all broken access control and injection — and a secure SDLC (SAST, DAST, dependency scanning).
- In the **cloud**, shared responsibility makes **misconfiguration** and over-permissive IAM the dominant risks.
- **Security operations** (SIEM, detection engineering, hunting, forensics) exist because prevention is incomplete; **incident response** follows the NIST cycle under legal notification clocks.
- **Vulnerability management** prioritizes CVE/CVSS findings by real-world exploitation and exposure; frameworks (NIST CSF, ISO 27001, CIS Controls) and compliance regimes (PCI DSS, SOC 2, GDPR) structure the program — but compliance is a floor, not security itself.
- The frontier — adversarial ML, prompt injection, IoT/OT, supply-chain attacks like SolarWinds — extends every theme: verify trust, inventory components, monitor behavior.
- Every major problem has a three-part solution — **prevent, detect, respond/recover** — and the stack works because no single control is load-bearing: phishing-resistant MFA, segmentation, least privilege, patching SLAs, and immutable backups bound the damage when any layer fails (§1.13).
- Modern defense shifts architecture, not just controls: **zero trust** verification per request, **deception** that makes exploration itself an alert, **collective defense** through ISACs and STIX/TAXII, continuous validation by hunting and attack simulation, **memory-safe languages**, **passkeys**, **confidential computing**, and **post-quantum migration** with crypto-agility — reinforced by disrupting criminal infrastructure and by insurance/regulation as funding levers (§1.14).
- **Security ML** succeeds as ranking under an alert budget, not as magic classification: extreme imbalance and the base-rate fallacy, adversarial drift, and delayed labels demand precision-at-budget evaluation, PR-AUC, time-based splits, and leakage discipline across malware, network, phishing, UEBA, log, graph, and vulnerability-prioritization models (§1.15).

---

## Review Questions

1. A hospital's portal is defaced; its backups are encrypted by ransomware; a clinician's phished credentials are used to view records. For each, name the primary security property violated (§1.1.1) and one control that would have prevented or limited it.
2. Using the threat/vulnerability/risk decomposition, explain why "we bought an expensive firewall, so our risk is low" is incomplete. Give two risks a firewall does not address.
3. An organization moves from a perimeter model to zero trust. Describe three concrete changes to how access is granted, and how microsegmentation limits a ransomware incident.
4. Map a ransomware intrusion onto the seven kill-chain stages, naming one detection or prevention opportunity per stage. Then explain what ATT&CK adds that the kill chain does not.
5. Why does double extortion defeat the advice "just restore from backups"? What additional capabilities must an organization have to respond to it?
6. A web application stores passwords as unsalted SHA-256 hashes. Explain two attacks this enables, and describe the storage scheme that defeats both, naming the algorithm class and the roles of salt and work factor.
7. Compare SAML, OAuth 2.0, and OpenID Connect: what problem does each solve, and why is "OAuth is an authentication protocol" a consequential misunderstanding?
8. Explain how MFA fatigue and AiTM phishing defeat conventional MFA, and why FIDO2/passkeys resist both.
9. The Capital One breach combined a misconfigured WAF, SSRF, and excessive IAM permissions. For each, state the control from this chapter that addresses it, and connect the incident to the shared responsibility model.
10. A scan finds a CVSS 9.8 CVE on an internal test server and a CVSS 7.5 CVE on the internet-facing VPN appliance, the latter in CISA's KEV catalog. Which do you patch first, and why? What does your answer imply about severity vs. risk?
11. A ransomware affiliate phishes an employee, moves laterally to a file server, and begins encrypting shares. For each stage, name one preventive, one detective, and one recovery control from §1.13 that would have stopped, caught, or contained it — and explain why immutable backups alone do not close the incident.
12. Compare deception, threat hunting, and breach-and-attack simulation: what does each assume about the defender's knowledge, and what kind of evidence does each produce? Why do honeytoken alerts deserve faster response than SIEM alerts?
13. A vendor claims its detector achieves 99.5% accuracy and 0.995 ROC-AUC on network traffic where 1 flow in 100,000 is malicious. Using the base-rate calculation of §1.15.1, estimate the precision at a plausible operating point, and list the evaluation questions you would ask before a pilot.
14. Your malware classifier's detection rate decays measurably every month, and red-teamers evade it by appending benign sections to samples. Diagnose the two distinct problems (drift vs. evasion), and propose one feature-level, one training-level, and one monitoring-level countermeasure for each.
