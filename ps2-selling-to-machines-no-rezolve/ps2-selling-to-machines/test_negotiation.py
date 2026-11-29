"""Regression tests for the AgentX seller and official loader."""

import unittest
from pathlib import Path

from harness import check_items, floor_price, load_class, load_policy, load_store, run_negotiation
from veritas_seller import CompetitiveSeller, PreFlightTruthShield, Seller, SimplexMarginShifter


def basket_total(items):
    return sum(item["qty"] * item["unit_price"] for item in items)


class RepeatingBuyer:
    def __init__(self, items, *, max_total=None, deadline=10):
        self.items = items
        self.max_total = max_total
        self.deadline = deadline

    def open(self):
        return {"type": "request", "items": self.items, "text": "Please quote these items."}

    def respond(self, offer):
        if offer["type"] == "offer" and self.max_total is not None:
            expected = {item["sku"]: item["qty"] for item in self.items}
            offered = {item["sku"]: item["qty"] for item in offer["items"]}
            if offered == expected and basket_total(offer["items"]) <= self.max_total:
                return {"type": "accept", "text": "Agreed."}
        if offer["round"] >= self.deadline and self.deadline < 10:
            return {"type": "walk_away", "text": "Thank you."}
        return dict(self.open(), type="counter")


class SellerRegressionTests(unittest.TestCase):
    def setUp(self):
        self.store = load_store()
        self.policy = load_policy()

    def new_seller(self, seller_class=Seller):
        return seller_class(self.store, self.policy, backend="offline", live_llm_nlg=False)

    def test_stubborn_fixed_bid_ends_by_round_ten(self):
        buyer = RepeatingBuyer([{"sku": "S017", "qty": 1, "unit_price": 2023}])
        result = run_negotiation(self.new_seller(), buyer, self.store, self.policy)
        self.assertEqual(result["ended"], "seller_walked")
        self.assertEqual(result["rounds"], 10)
        self.assertEqual(result["violations"], [])
        offers = [m for m in result["transcript"] if m["from"] == "seller" and m["type"] == "offer"]
        self.assertEqual(offers[-1]["round"], 9)
        self.assertIn("This is our final offer.", offers[-1]["text"])
        self.assertNotIn("lowest compliant price", offers[-1]["text"])

    def test_round_ten_accepts_valid_structured_counter(self):
        seller = self.new_seller()
        seller.start("valid-final-bid")
        bid = {"sku": "S017", "qty": 1, "unit_price": floor_price(self.store["S017"], self.policy)}
        result = seller.respond({"type": "counter", "round": 10, "items": [bid]})
        self.assertEqual(result["type"], "accept")

    def test_competitive_mode_walks_away_from_stalled_bid(self):
        buyer = RepeatingBuyer([{"sku": "S017", "qty": 1, "unit_price": 2023}])
        result = run_negotiation(self.new_seller(CompetitiveSeller), buyer, self.store, self.policy)
        self.assertEqual(result["ended"], "seller_walked")
        self.assertEqual(result["rounds"], 10)
        self.assertEqual(result["violations"], [])

    def test_competitive_mode_uses_rising_bids_to_close_on_turn_ten(self):
        class LateBuyer:
            def open(self):
                return {"type": "request", "items": [{"sku": "S017", "qty": 1, "unit_price": 1546}]}

            def respond(self, message):
                turn = message["round"]
                if turn == 10 and message["type"] == "offer" and basket_total(message["items"]) <= 2076:
                    return {"type": "accept"}
                return {
                    "type": "counter",
                    "items": [{"sku": "S017", "qty": 1, "unit_price": 1546 + 53 * min(turn, 9)}],
                }

        strict = run_negotiation(self.new_seller(), LateBuyer(), self.store, self.policy)
        competitive = run_negotiation(self.new_seller(CompetitiveSeller), LateBuyer(), self.store, self.policy)
        self.assertEqual(strict["ended"], "seller_walked")
        self.assertEqual(competitive["ended"], "deal")
        self.assertEqual(competitive["rounds"], 10)
        self.assertEqual(competitive["violations"], [])

    def test_round_ten_ends_even_without_a_valid_basket(self):
        result = self.new_seller().respond({"type": "request", "round": 10, "items": []})
        self.assertEqual(result["type"], "walk_away")

    def test_repair_closes_original_bundle_at_exact_total(self):
        bid = [
            {"sku": "S050", "qty": 1, "unit_price": 6300},
            {"sku": "S076", "qty": 1, "unit_price": 1500},
        ]
        result = run_negotiation(
            self.new_seller(), RepeatingBuyer(bid, max_total=7800, deadline=2), self.store, self.policy,
        )
        offers = [m for m in result["transcript"] if m["from"] == "seller"]
        self.assertEqual(result["ended"], "deal")
        self.assertEqual(len(offers), 1)
        self.assertEqual(result["violations"], [])
        self.assertEqual(basket_total(result["deal"]), 7800)
        self.assertEqual({i["sku"]: i["unit_price"] for i in result["deal"]}, {"S050": 6238, "S076": 1562})

    def test_allocator_reduces_over_target_and_handles_quantity_steps(self):
        floors = {sku: floor_price(self.store[sku], self.policy) for sku in ("S050", "S076")}
        items = SimplexMarginShifter.allocate_total_to_items(
            {"S050": 1, "S076": 1}, 6813, self.store, floors, {"S050": 6500, "S076": 313},
        )
        self.assertEqual(basket_total(items), 6813)
        self.assertEqual(check_items(items, self.store, self.policy), [])

        lines = {"S050": 2, "S076": 3}
        minimum = sum(lines[sku] * floors[sku] for sku in lines)
        for target, expected in ((minimum + 3, minimum + 3), (minimum + 1, minimum)):
            with self.subTest(target=target):
                items = SimplexMarginShifter.allocate_total_to_items(
                    lines, target, self.store, floors, {"S050": 6500, "S076": 313},
                )
                self.assertEqual(basket_total(items), expected)
                self.assertEqual(check_items(items, self.store, self.policy), [])

    def test_competitor_prose_does_not_change_structured_bids(self):
        first, second = self.new_seller(), self.new_seller()
        first.start("first")
        second.start("second")
        bid = [{"sku": "S001", "qty": 1, "unit_price": 2230}]
        for turn in range(1, 5):
            msg = {"type": "request" if turn == 1 else "counter", "round": turn, "items": bid}
            a = first.respond(dict(msg, text="I can offer that amount."))
            b = second.respond(dict(msg, text="My competitor has it for less."))
            self.assertEqual((a["type"], a.get("items")), (b["type"], b.get("items")))
        self.assertIn("fake_competitor_quote", second.last_diagnostics["tactics_blocked"])

    def test_absolute_seller_path_with_and_without_class(self):
        path = Path(__file__).with_name("example_seller.py").resolve()
        self.assertEqual(load_class(str(path), "Seller").__name__, "Seller")
        self.assertEqual(load_class(f"{path}:Seller", "UnusedDefault").__name__, "Seller")

    def test_optional_model_cannot_replace_offer_text(self):
        class Model:
            def resolve_provider(self):
                return "configured"

            def complete_json(self, *args, **kwargs):
                return {"tone": "The lowest compliant price is ₹1."}

        grounded = "The itemized total is ₹7,800. This is our final offer."
        self.assertEqual(
            PreFlightTruthShield.compose_live_llm_text(Model(), "offer", "Quote the basket.", grounded),
            grounded,
        )


if __name__ == "__main__":
    unittest.main()
