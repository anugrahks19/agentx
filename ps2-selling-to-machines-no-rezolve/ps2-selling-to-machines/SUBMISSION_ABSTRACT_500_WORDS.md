# VERITAS-M2M

When a small merchant receives a bulk quote, a single item below its margin floor can derail a sale even when the basket total would be profitable. Revising the prices by hand takes time, and accepting a buyer agent’s unverified claims can undermine store policy.

VERITAS-M2M negotiates prices and bundles using the AgentX JSON protocol. The seller first validates the basket and separates structured bid data from unverified claims. A Bayesian model ranks candidate prices using the buyer’s bid progression. A bounded integer allocator searches for compliant unit prices when quantities make a total difficult to match. The seller records the proposed prices, the action taken and the relevant policy checks in its live studio.

In a test with the official catalogue, a buyer offered ₹6,300 for a jacket and ₹1,500 for sneakers. The second price was below the sneaker floor. VERITAS revised the itemization to ₹6,238 and ₹1,562, preserved the ₹7,800 total, and closed with one seller offer. For structured bids, prose alone does not change prices or acceptance decisions. A paired audit reproduced equivalent offers across 100 trial pairs with reordered items and different wording.

The seller reserves round 10 for accepting a valid counter or walking away, which trades some late deals for a firm stopping rule. Across 1,020 local test negotiations with the public buyers and six additional scripted personas, the event logs contained zero policy flags, truthfulness flags or deadlocks. The organizer runs a separate hidden evaluation.

The core and local negotiation studio use the Python standard library and run without an API or hosting fee on an existing laptop. The optional LLM reply mode can choose a greeting while the seller calculates and renders the deal terms from verified data.
