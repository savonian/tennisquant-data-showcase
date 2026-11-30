# When two match records disagree

From the repository root, run `python -m tennisquant_data` with Python 3.11 or later. The example reads one local JSON file. The first check considers four fictional observations individually. The second compares two claims about the same quarterfinal. [Example input](../examples/fictional.json)

```text
Fictional observations
Match ID     Normalized status    Ordinary state update
demo-01      completed            eligible
demo-02      retirement           excluded
demo-03      walkover             excluded
demo-04      unknown              excluded

Canonical result claims
Single ordinary result: PASS
Both claims: REVIEW_REQUIRED
Reason: conflicting_winners
Effective time (UTC): 2025-04-12T14:00:00+00:00
Records for review: demo-01, demo-conflict
```

## What to look at

1. **A score can be present while the outcome is unknown.** `demo-04` carries the score text `7-5 6-4`. Both the raw status and the winning side are missing. The normalized status stays `unknown`, and the observation is excluded from ordinary rating updates. The eligibility rule screens the source status, winner and score markers. A full tennis scoring validator would need additional rules. [Eligibility check](../tennisquant_data/eligibility.py)
2. **A second ID can change the decision.** The first claim alone passes the uniqueness check. The second reverses the players and uses 17:00 at UTC+03:00 for the first claim's 14:00 UTC. Once the tournament, round, players and instant line up, the claimed winners disagree. The check retains both IDs so a reviewer can trace the conflict. [Result identity check](../tennisquant_data/result_integrity.py)
3. **The identity rule has a deliberate limit.** Move the second claim one second later and it falls into a separate group. In an interview, explain what evidence you would need to link those records safely. Exact UTC matching handles different offsets, while a time discrepancy needs independent evidence. Run `python -m unittest discover -s tests -v` to see both cases exercised. [Regression tests](../tests/test_pipeline.py)
