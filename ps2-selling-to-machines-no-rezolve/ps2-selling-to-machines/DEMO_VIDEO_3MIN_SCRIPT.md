# Three-minute recording plan

Start the local studio and open Jury Mode.

```powershell
$env:VERITAS_LLM_BACKEND = 'offline'
python dashboard_server.py --port 8766
```

Open [Jury Mode](http://127.0.0.1:8766/studio?tab=jury). The recording uses the same seller as the benchmark.

| Time | What to show |
|---|---|
| 0:00–0:30 | Explain that a bulk quote can have a viable total and still violate one category’s price floor. |
| 0:30–1:20 | Select S050 and S076, quantity one each. Bid ₹6,300 and ₹1,500. Show the real response of ₹6,238 and ₹1,562 at the same ₹7,800 total, then click **Accept Seller Offer**. |
| 1:20–2:05 | In **Negotiation Demo**, choose **Manipulator**, seed **0**, with both backends set to offline. Click **Start Live Battle**. Show the official buyer's suspicious messages, the seller actions and the final result rendered by the running system. |
| 2:05–2:50 | Show the live **Benchmark & Proof** tab and the evaluator output. Explain the round-10 trade-off and show that the test suite covers the original repeated bid and Windows loader cases. |
