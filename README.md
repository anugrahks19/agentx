# VERITAS-M2M — AgentX Challenge 2 (Selling to Machines)

**Techfest IIT Bombay 2026–27 · Agentic Commerce Track**

A dependency-free (Python 3.9+ standard library) neuro-symbolic seller agent designed to negotiate profitable multi-SKU bundles against machine buyer bots with **zero policy violations, zero truthfulness hallucinations, and zero round-10 deadlocks**, paired with an interactive warm-editorial landing page and real-time SSE negotiation studio.

---

## Core Architecture (`veritas_seller.py`)

1. **Blind Semantic Firewall (`BlindSemanticFirewall`)** — Validates baskets and strictly isolates untrusted buyer prose from secret store `cost` and `policy.json` floors.
2. **Bayesian Belief Engine (`BayesianBeliefEngine`)** — Maintains a 360-particle belief distribution over buyer patience/reservation curves to time concessions.
3. **Bounded Integer Simplex Margin Shifter (`SimplexMarginShifter`)** — Reallocates bundle discounts across items (`sum(qty * unit_price) == exact buyer target`) when one SKU violates its floor but the overall basket remains profitable.
4. **Finite-Horizon POMDP Controller (`POMDPOfferController`)** — Reserves round 10 strictly for accepting compliant offers or walking away, eliminating timeout deadlocks.
5. **Pre-Flight Truth Shield (`PreFlightTruthShield`)** — Deterministically verifies every price, percentage, stock count, and policy boundary before any reply leaves the seller, with optional grounded live LLM phrasing (`Gemini`, `Groq`, `OpenRouter`, local `Ollama`, or 100% offline symbolic mode via `llm_backends.py`).

---

## Verified Evaluation Summary (`ablation_results.json`)

| Suite | Model | Score | % of Oracle | Policy / Truth Violations | Deadlocks | Latency |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| **Public 3-Bot (210)** | Starter Baseline (`example_seller`) | 48.49 | 81.0% | 0 / 0 | 21 | 0.01 ms |
| **Public 3-Bot (210)** | **VERITAS-M2M (Competitive)** | **54.50** | **91.0%** | **0 / 0** | **0** | 1.05 ms |
| **Multi-Seed (600)** | Starter Baseline (`example_seller`) | 48.01 | 80.4% | 0 / 0 | 60 | 0.01 ms |
| **Multi-Seed (600)** | **VERITAS-M2M (Competitive)** | **52.91** | **88.6%** | **0 / 0** | **0** | 1.05 ms |
| **6-Persona Arena (210)** | Starter Baseline (`example_seller`) | 42.02 | 70.9% | 0 / 0 | 19 | 0.01 ms |
| **6-Persona Arena (210)** | **VERITAS-M2M (Competitive)** | **50.50** | **85.2%** | **0 / 0** | **0** | 1.11 ms |

- **Fairness Audit (`fairness_audit.py`):** Verified offer equivalence across 100 paired trials with reordered SKUs and varied wording (`max_rupee_disparity == 0`).

---

## Quick Start

### 1. Run Official Evaluation & Unit Tests
```bash
python evaluate.py --seller veritas_seller.py
python ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/test_negotiation.py
```

### 2. Launch the Interactive Landing Page & Live LLM Negotiation Studio
```bash
python dashboard_server.py --port 8765
```
Open `http://127.0.0.1:8765` for the overview or `http://127.0.0.1:8765/studio` for live bot-vs-bot negotiations (works out of the box in Offline Symbolic mode, or configure optional API keys safely in local `.env` using `setup_keys.ps1` / `.env.example`).

---

## Repository Map

- [dashboard_server.py](dashboard_server.py) & [evaluate.py](evaluate.py) — Root convenience launchers
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/veritas_seller.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/veritas_seller.py) — 5-layer neuro-symbolic seller agent
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/llm_backends.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/llm_backends.py) — Dependency-free stdlib multi-provider & offline LLM router
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/agentic_buyers.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/agentic_buyers.py) — 6-persona adversarial red-team buyer suite
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/fairness_audit.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/fairness_audit.py) — Paired permutation & phrasing equivalence audit
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_study.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ablation_study.py) — Benchmark & ablation runner (`ablation_results.json`)
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/agent-card.json](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/agent-card.json) — Google A2A capability & boundary card
- [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/landing_page.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/landing_page.py) & [ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/dashboard_server.py](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/dashboard_server.py) — Editorial landing page & real-time SSE Cockpit UI
- [SUBMISSION_ABSTRACT_500_WORDS.md](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/SUBMISSION_ABSTRACT_500_WORDS.md), [ARCHITECTURE_NOTE_1PAGE.md](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/ARCHITECTURE_NOTE_1PAGE.md), [DEMO_VIDEO_3MIN_SCRIPT.md](ps2-selling-to-machines-no-rezolve/ps2-selling-to-machines/DEMO_VIDEO_3MIN_SCRIPT.md) — Competition submission docs
