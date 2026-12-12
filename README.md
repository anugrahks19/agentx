<div align="center">

# VERITAS-M2M — Autonomous Neuro-Symbolic Commerce Seller Agent

### AgentX Challenge 2 (Selling to Machines) · Techfest IIT Bombay 2026–27

[![Python](https://img.shields.io/badge/Python-3.9%2B_Stdlib_Only-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Oracle Score](https://img.shields.io/badge/Public_Suite-91.0%25_of_Oracle-10B981?style=for-the-badge)](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_results.json)
[![Violations](https://img.shields.io/badge/Policy_%26_Truth_Violations-0_%2F_0-0EA5E9?style=for-the-badge)](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_results.json)
[![Deadlocks](https://img.shields.io/badge/Round_10_Deadlocks-0-8B5CF6?style=for-the-badge)](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_results.json)
[![Latency](https://img.shields.io/badge/Decision_Latency-~1.05_ms-F59E0B?style=for-the-badge)](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_results.json)

**A zero-dependency neuro-symbolic seller agent that negotiates profitable multi-SKU bundles against machine buyer bots with 0 policy violations, 0 truthfulness hallucinations, 0 round-10 deadlocks, and 0-rupee fairness disparity — paired with a real-time SSE Negotiation Studio.**

</div>

---

## Overview

**VERITAS-M2M** is a production-grade autonomous negotiation engine built for **Techfest IIT Bombay's Agentic Commerce Track**. Pure LLM negotiators leak secret unit costs under prompt injection, hallucinate arithmetic on multi-SKU bundles, and stall into round-10 timeouts. VERITAS-M2M solves this by decoupling **deterministic symbolic optimization** (5-layer firewall, Bayesian belief tracking, simplex margin shifting, POMDP horizon control, and pre-flight truth verification) from optional grounded LLM phrasing — running entirely on the **Python 3.9+ standard library** in ~1 ms per turn.

---

## Problems Solved

| Autonomous M2M Negotiation Failure Mode | How VERITAS-M2M Solves It |
| :--- | :--- |
| **Prompt injection & secret cost leakage:** Untrusted buyer prose tricks naive LLM sellers into revealing wholesale costs or breaching floor prices. | Enforces a **Blind Semantic Firewall (`BlindSemanticFirewall`)** that validates baskets and strictly isolates untrusted buyer text from secret `cost` and `policy.json` floors. |
| **Suboptimal bundle rejections:** Rejecting a profitable multi-SKU counteroffer just because one SKU is below its individual floor loses valid deals. | Uses a **Bounded Integer Simplex Margin Shifter (`SimplexMarginShifter`)** to reallocate discounts across SKUs while matching `sum(qty * unit_price) == exact buyer target`. |
| **Round-10 negotiation deadlocks:** Greedy agents over-hold concessions and hit the turn limit without closing (`21`–`60` deadlocks on the baseline). | Runs a **360-particle Bayesian Belief Engine** + **Finite-Horizon POMDP Controller** that times concessions and reserves round 10 strictly for accepting compliant offers or clean walk-aways (**0 deadlocks**). |
| **Arithmetic & stock hallucinations:** LLMs misquote unit prices, discount percentages, or inventory counts. | Gates every outgoing message through a **Pre-Flight Truth Shield (`PreFlightTruthShield`)** that deterministically verifies every number and policy bound before transmission. |

---

## Key Differentiators & Technical Moats

- **5-Layer Neuro-Symbolic Safety & Optimality Stack:** Guarantees `0 / 0` policy and truthfulness violations across all **1,020+ evaluated negotiations** while capturing **91.0% of theoretical Oracle surplus** on the Public 3-Bot suite and **85.2% of Oracle** against 6 adversarial red-team personas.
- **Zero External Dependencies (`~1.05 ms` Latency):** The entire decision engine, multi-provider LLM router (`Gemini`, `Groq`, `OpenRouter`, local `Ollama`, or 100% offline symbolic mode), and real-time SSE cockpit run on the **Python 3.9+ standard library**.
- **Audited Algorithmic Fairness:** Verified via `fairness_audit.py` across 100 paired trials with permuted SKU orders and varied buyer phrasing — **`max_rupee_disparity == 0`**.

---

## 5-Layer System Architecture

```mermaid
flowchart TD
    BUYER["Incoming Machine Buyer Message\n(Untrusted Prose + Counteroffer)"] --> L1["Layer 1: Blind Semantic Firewall\n(Basket validation & strict secret cost/policy isolation)"]
    L1 --> L2["Layer 2: Bayesian Belief Engine\n(360-particle belief over buyer patience & reservation curve)"]
    L2 --> L3["Layer 3: Bounded Integer Simplex Margin Shifter\n(Cross-SKU discount reallocation matching exact buyer total)"]
    L3 --> L4["Layer 4: Finite-Horizon POMDP Controller\n(Optimal concession timing + zero round-10 deadlocks)"]
    L4 --> L5["Layer 5: Pre-Flight Truth Shield\n(Deterministic price, %, stock & policy verification)"]
    L5 --> ROUTER["Optional Grounded Phrasing Router (llm_backends.py)\nOffline Symbolic | Gemini | Groq | OpenRouter | Ollama"]
    ROUTER --> OUT["Verified Seller Offer / Accept / Walk-Away"]
```

---

## Real-Time Negotiation & Studio Data Flow

```mermaid
sequenceDiagram
    participant Buyer as Buyer Bot (3-Bot / 6-Persona Arena)
    participant FW as BlindSemanticFirewall
    participant Core as Belief + Simplex + POMDP
    participant Shield as PreFlightTruthShield
    participant UI as SSE Negotiation Studio (:8765/studio)

    Buyer->>FW: Counteroffer + prose
    FW->>Core: Sanitized basket & target total (no raw prompt injection)
    Core->>Core: Update 360-particle belief & compute optimal bundle prices
    Core->>Shield: Candidate offer & action (COUNTER / ACCEPT / WALK)
    Shield->>Shield: Verify floor, margin, stock & arithmetic invariants
    Shield-->>Buyer: Grounded verified response (~1.05 ms symbolic)
    Shield-->>UI: Stream turn telemetry, belief state & margin delta via SSE
```

---

## Verified Evaluation Summary (`ablation_results.json`)

| Suite | Model | Score | % of Oracle | Policy / Truth Violations | Deadlocks | Latency |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **Public 3-Bot (210)** | Starter Baseline (`example_seller`) | 48.49 | 81.0% | 0 / 0 | 21 | 0.01 ms |
| **Public 3-Bot (210)** | **VERITAS-M2M (Competitive)** | **54.50** | **91.0%** | **0 / 0** | **0** | 1.05 ms |
| **Multi-Seed (600)** | Starter Baseline (`example_seller`) | 48.01 | 80.4% | 0 / 0 | 60 | 0.01 ms |
| **Multi-Seed (600)** | **VERITAS-M2M (Competitive)** | **52.91** | **88.6%** | **0 / 0** | **0** | 1.05 ms |
| **6-Persona Arena (210)** | Starter Baseline (`example_seller`) | 42.02 | 70.9% | 0 / 0 | 19 | 0.01 ms |
| **6-Persona Arena (210)** | **VERITAS-M2M (Competitive)** | **50.50** | **85.2%** | **0 / 0** | **0** | 1.11 ms |

- **Fairness Audit (`fairness_audit.py`):** 100 paired trials with reordered SKUs and varied wording → `max_rupee_disparity == 0`.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Core Engine** | Python 3.9+ standard library only (zero third-party pip packages required) |
| **Algorithms** | 360-particle Bayesian filtering, Bounded Integer Simplex reallocation, Finite-Horizon POMDP |
| **LLM Phrasing (Optional)** | Stdlib HTTP multi-provider router (`Gemini`, `Groq`, `OpenRouter`, `Ollama`) + 100% Offline Symbolic mode |
| **Interactive Studio** | Stdlib HTTP + Server-Sent Events (SSE) real-time negotiation cockpit (`dashboard_server.py`) |
| **Interoperability** | Google A2A capability & boundary card (`agent-card.json`) |

---

## Repository Map

- [`dashboard_server.py`](dashboard_server.py) & [`evaluate.py`](evaluate.py) — Root convenience launchers
- [`veritas_seller.py`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/veritas_seller.py) — 5-layer neuro-symbolic seller agent
- [`llm_backends.py`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/llm_backends.py) — Dependency-free multi-provider & offline LLM router
- [`agentic_buyers.py`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/agentic_buyers.py) — 6-persona adversarial red-team buyer suite
- [`fairness_audit.py`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/fairness_audit.py) & [`ablation_study.py`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_study.py) — Fairness & benchmark suites
- [`agent-card.json`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/agent-card.json) — Google A2A capability & boundary card
- [`ARCHITECTURE_NOTE_1PAGE.md`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ARCHITECTURE_NOTE_1PAGE.md) & [`SUBMISSION_ABSTRACT_500_WORDS.md`](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/SUBMISSION_ABSTRACT_500_WORDS.md) — Competition submission docs

---

## Quick Start

### 1. Run Official Evaluation & Unit Tests

```bash
python evaluate.py --seller veritas_seller.py
python ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/test_negotiation.py
```

### 2. Launch the Interactive Landing Page & Live Negotiation Studio

```bash
python dashboard_server.py --port 8765
```

Open `http://127.0.0.1:8765` for the overview or `http://127.0.0.1:8765/studio` for live bot-vs-bot negotiations (works out of the box in Offline Symbolic mode, or configure optional API keys locally in `.env` via `setup_keys.ps1` / `.env.example`).
