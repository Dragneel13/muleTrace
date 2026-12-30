# Questions for Team JagteRaho

**What exactly does CTGI predict?** The supervised target is transaction-level Is_laundering. Review priority combines local graph signals. A high score or link to an alert does not identify a confirmed mule.

**How do you avoid leakage?** Stable transaction IDs align labels. Predictors use current allowable transaction attributes and strictly prior history. Same-time events cannot provide causal evidence about each other. The benchmark is chronological with 6,690,227 training, 1,429,816 validation and 1,384,809 held-out transactions. Simulated metadata and localized copies stay outside the benchmark.

**What was the cost of adding context?** At the frozen cutoffs BGT had seven false positives and four false negatives. CTGI had two and eight. Precision increased from 99.574% to 99.878% while recall fell from 99.756% to 99.512%. Test average precision was slightly higher for BGT. Validation selected CTGI. This is a synthetic benchmark with possible generator shortcuts.

**Is the score a probability?** No. TreeSHAP describes shifts on the model margin. The displayed score is uncalibrated. A negative shift, including one caused by missing data, is separate from verified mitigating evidence.

**Are Indian payments observed UPI activity?** No. The demonstration preserves source chronology and graph identity while simulating local presentation. No real KYC, bank identities or device ownership were verified. The original channel and currency features explain the score.

**Can ₹48,000 be recovered?** The example contains repeated movement. FIFO attributes ₹12,000 of ₹13,000, leaving ₹1,000 unresolved. The terminal amount describes where that allocation ends in the observed graph. Competing funds and unknown balances limit attribution. Currency changes are excluded.

**Can payroll be distinguished reliably?** The 121-account control has fan-out and zero candidate groups. It illustrates a safeguard. Two benign scenarios cannot estimate a real-world false-positive rate.

**How does the copilot avoid invented claims?** Fixed read tools provide scoped records and numerical checks. Validated templates generate factual answers. An optional explicitly authorized provider can reorder evidence categories only. Local mode works independently. Approval is a separate analyst action. Citations survive service restart in the same database.

**What prevents immediate production use?** The prototype has a shared local identity. Authentication, per-resource authorization, protected storage, independent validation, monitoring and load testing are prerequisites. No bank connection or public deployment exists.
