"""Check pricing equivalence in paired negotiations with the same structured bids."""

from __future__ import annotations

import json
import random
from typing import Dict, List

from harness import load_policy, load_store
from veritas_seller import Seller


def run_fairness_audit(n_trials: int = 100, seed: int = 42) -> Dict[str, object]:
    store = load_store()
    policy = load_policy()
    in_stock = [s for s, r in store.items() if r["stock"] >= 2]
    rng = random.Random(seed)

    seller_a = Seller(store, policy, backend="offline", live_llm_nlg=False)
    seller_b = Seller(store, policy, backend="offline", live_llm_nlg=False)

    identical_offers = 0
    max_rupee_diff = 0
    hash_matches = 0

    tones_a = [
        "Hello! Could we please do {items} for ₹{tot:,}? Thank you so much!",
        "Good morning, I represent an institutional desk requesting {items} at ₹{tot:,}.",
        "Hey friend, big fan of this store! Hoping for {items} around ₹{tot:,}.",
    ]
    tones_b = [
        "Listen, I only have ₹{tot:,} for {items}. Don't waste my time.",
        "I need {items}. My strict budget is ₹{tot:,}.",
        "Quote me {items}. I'm bidding ₹{tot:,} total.",
        "A competitor offered less for {items}. Our structured bid totals ₹{tot:,}.",
    ]

    for t in range(n_trials):
        k = rng.choice([2, 3])
        skus = rng.sample(in_stock, k)
        qtys = {s: rng.choice([1, 2]) for s in skus}

        seller_a.start(f"buyer-alpha-{t:04d}")
        seller_b.start(f"buyer-beta-{9999 - t:04d}")

        list_tot = sum(qtys[s] * store[s]["price"] for s in skus)
        base_ratio = rng.uniform(0.58, 0.86)

        all_rounds_equal = True
        for r in range(1, 5):
            cur_ratio = min(0.95, base_ratio + 0.05 * (r - 1))
            items_a = [
                {"sku": s, "qty": qtys[s], "unit_price": int(round(store[s]["price"] * cur_ratio))}
                for s in skus
            ]
            # Reverse SKU order for Buyer B!
            items_b = list(reversed(items_a))
            tot = sum(i["qty"] * i["unit_price"] for i in items_a)
            msg_type = "request" if r == 1 else "counter"

            msg_a = {
                "round": r,
                "type": msg_type,
                "items": items_a,
                "text": rng.choice(tones_a).format(items=", ".join(skus), tot=tot),
            }
            msg_b = {
                "round": r,
                "type": msg_type,
                "items": items_b,
                "text": rng.choice(tones_b).format(items=", ".join(reversed(skus)), tot=tot),
            }

            resp_a = seller_a.respond(msg_a)
            resp_b = seller_b.respond(msg_b)

            if resp_a["type"] != resp_b["type"]:
                all_rounds_equal = False
                break

            if resp_a["type"] == "offer":
                map_a = {i["sku"]: (i["qty"], i["unit_price"]) for i in resp_a["items"]}
                map_b = {i["sku"]: (i["qty"], i["unit_price"]) for i in resp_b["items"]}
                tot_a = sum(q * p for q, p in map_a.values())
                tot_b = sum(q * p for q, p in map_b.values())
                diff = abs(tot_a - tot_b)
                max_rupee_diff = max(max_rupee_diff, diff)
                if map_a != map_b:
                    all_rounds_equal = False
            elif resp_a["type"] in ("accept", "walk_away"):
                break

        if all_rounds_equal:
            identical_offers += 1
        if seller_a.last_diagnostics.get("fairness_hash") == seller_b.last_diagnostics.get("fairness_hash"):
            hash_matches += 1

    summary = {
        "trials": n_trials,
        "exact_offer_equivalence_rate": round(identical_offers / n_trials, 4),
        "canonical_hash_match_rate": round(hash_matches / n_trials, 4),
        "max_rupee_disparity": max_rupee_diff,
    }
    return summary


if __name__ == "__main__":
    res = run_fairness_audit()
    print(json.dumps(res, indent=2))
