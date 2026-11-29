# VERITAS-M2M architecture

**AgentX Challenge 2 · Techfest IIT Bombay**

**Flow.** Buyer JSON → validated basket and bid history → price selection → integer bundle allocation → policy and text checks → JSON offer, acceptance or walk-away. The public harness and local studio call the same `Seller` class.

| Component | Implementation |
|---|---|
| Buyer input | Bind commercial decisions to structured SKU, quantity and price data when present. Quarantine invalid item changes and log suspicious prose. The optional parser can suggest items for a prose-only request. |
| Price selection | Use a discrete Bayesian estimate of buyer concessions to rank admissible counteroffers. Text-only competitor claims do not change the pricing of a structured bid. Cap ordinary offers by the preceding total for the same basket. |
| Bundle allocation | Compute each unit floor as the greater of the category margin floor and the discount floor, rounded up. Allocate within the floor and list price. If a fast adjustment leaves a remainder, use bounded subset sums to find the highest reachable whole-rupee total at or below the target. |
| Binding decisions | Accept a validated counter for the exact priced basket. Send a feasible same-total repair as a new offer for explicit acceptance. The strict seller uses round 10 to accept or close. The competitive variant may send a round-10 offer after consecutive structured concessions support a compliant price. |
| Output and runtime | The seller generates deal terms from validated data. Optional model output is restricted to choosing an approved greeting. The browser calls the Python server and renders its real quotes, outcomes and decision history. |

**Reproducible evidence.** On the 210-case public run, the strict seller scored **37.01**, the competitive seller scored **54.50**, and the starter scored **48.49**. Both seller variants recorded zero policy flags, truth flags and deadlocks in that run. If a buyer counters a competitive final offer, the harness records a deadlock. Ten regression tests and 100 paired fairness trials cover the stopping rule, exact-total repair, Windows loading, model output and structured bid equivalence. The seller runs locally with no required API fee. Hidden results remain unverified.
