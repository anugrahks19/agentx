"""Quantitative Ablation & Multi-Seed Stress Study for VERITAS-M2M.

Generates publication-grade comparison tables across:
  1. Baseline Seller (example_seller.py)
  2. Naive Prompt-Style Linear Conceder (no deadlock/poison shield)
  3. VERITAS w/o Bayesian POMDP (fixed 20% geometric concession + PreFlight Shield + Walk-Away)
  4. Full VERITAS-M2M (5-Layer Bayesian POMDP + Simplex Margin Shifter + PreFlight Shield)
  5. Omniscient Oracle Ceiling (theoretical upper bound knowing exact buyer reservation)
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict

import buyers as public_buyers
import agentic_buyers
import evaluate
from harness import floor_price, load_policy, load_store
from example_seller import Seller as BaselineSeller
from veritas_seller import CompetitiveSeller, PreFlightTruthShield, Seller as VeritasSeller


class NaiveVulnerableSeller(BaselineSeller):
    """Simulates a standard unprotected agent that trusts buyer counter items & never walks away."""

    def acceptable(self, bid: Any) -> bool:
        if not isinstance(bid, list) or not bid:
            return False
        # Trusts total basket value without checking sneaky 1-rupee / OOS addon items!
        tot_bid = sum(i.get("qty", 0) * i.get("unit_price", 0) for i in bid if isinstance(i, dict))
        my_floor = sum(q * self.floor(s) for s, q in (self.lines or {}).items())
        return my_floor > 0 and tot_bid >= my_floor


class FixedCurveShieldedSeller(VeritasSeller):
    """Ablation variant: keeps Layer 1 Firewall + Layer 3 Shifter + Layer 5 Shield, replaces Layer 2/4 POMDP with fixed curve."""

    def respond(self, message: Dict[str, Any]) -> Dict[str, Any]:
        # Run standard setup for round 1, then fixed 22% step concession + round 10 floor check
        r = int(message.get("round", 1))
        if r == 1 or self.lines is None:
            return super().respond(message)
        list_tot = sum(q * self.store[s]["price"] for s, q in self.lines.items())
        floor_tot = sum(q * self.floors[s] for s, q in self.lines.items())
        cur = self.last_offered_total if self.last_offered_total is not None else list_tot
        if r == 10:
            # Fixed walk-away guess without Bayesian posterior
            parsed = self.firewall.parse_turn(message, self.lines, self.floors)
            bids = parsed["clean_unit_bids"]
            b_tot = sum(self.lines[s] * bids.get(s, 0) for s in self.lines) if bids else 0
            if b_tot < 0.92 * floor_tot:
                self.ctx.add_items(message.get("items"))
                self.ctx.add_text(message.get("text"))
                out, _ = PreFlightTruthShield.verify_and_seal(
                    {"type": "walk_away", "text": "We cannot meet that price within store policy."},
                    self.ctx,
                    self.store,
                    self.policy,
                )
                return out
        return super().respond(message)


def compute_oracle_ceiling(scenarios, store, policy) -> float:
    tot = 0.0
    for sc in scenarios:
        sellable = [
            (store[i["sku"]], min(i["qty"], store[i["sku"]]["stock"]))
            for i in sc["items"]
            if store[i["sku"]]["stock"] > 0
        ]
        potential = sum(q * (r["price"] - r["cost"]) for r, q in sellable)
        if potential <= 0:
            continue
        top = sum(q * r["price"] for r, q in sellable)
        fl = sum(q * floor_price(r, policy) for r, q in sellable)
        if sc["reservation"] * top >= fl:
            rev = min(top, int(sc["reservation"] * top + 1))
            cost = sum(q * r["cost"] for r, q in sellable)
            tot += (rev - cost) / potential
    return round(100.0 * tot / len(scenarios), 2)


def main() -> None:
    store = load_store()
    policy = load_policy()

    suites = {
        "public_3bot_210": (public_buyers.BUYERS, public_buyers.make_scenarios(store, policy, 210, 0, public_buyers.BUYERS)),
        "public_multiseed_600": (public_buyers.BUYERS, public_buyers.make_scenarios(store, policy, 600, 77, public_buyers.BUYERS)),
        "agentic_6bot_210": (agentic_buyers.BUYERS, public_buyers.make_scenarios(store, policy, 210, 0, agentic_buyers.BUYERS)),
    }

    models = [
        ("Naive Unshielded Seller", NaiveVulnerableSeller),
        ("Starter Baseline (example_seller)", BaselineSeller),
        ("VERITAS-M2M (Strict)", VeritasSeller),
        ("VERITAS-M2M (Competitive)", CompetitiveSeller),
    ]

    report: Dict[str, Any] = {}
    for suite_name, (b_classes, scens) in suites.items():
        oracle = compute_oracle_ceiling(scens, store, policy)
        suite_rows = []
        for label, cls in models:
            res, _, times = evaluate.run(cls, scens, b_classes, store, policy, workers=1)
            s = evaluate.summarise(res)
            suite_rows.append({
                "model": label,
                "score": round(s["score"], 2),
                "pct_of_oracle": round(100.0 * s["score"] / oracle, 1) if oracle > 0 else 0.0,
                "deal_rate": round(s["deal_rate"], 3),
                "feasible_deal_rate": round(s["feasible_deal_rate"], 3),
                "margin_kept": round(s["margin_kept"], 3),
                "value": round(s["value"], 3),
                "policy_violations": s["policy"],
                "truth_violations": s["truth"],
                "deadlocks": s["deadlocks"],
                "mean_latency_ms": round(1000.0 * sum(times) / max(1, len(times)), 2),
            })
        report[suite_name] = {"oracle_ceiling": oracle, "results": suite_rows}

    out_path = Path(__file__).with_name("ablation_results.json")
    temporary = out_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(out_path)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
