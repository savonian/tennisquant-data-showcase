# TennisQuant Data

Two records describe the same tennis match. They list the players in opposite order, their timestamps use different time zones, and each names a different winner. Should either result update a player rating?

This is the public edition of the Python collector built alongside TennisQuant. It contains the original observation contract, status normalization, eligibility rules and duplicate-result checks, with fictional records you can change and rerun. The conflict below sends both claims to review.

## Run the example

From the repository root, use Python 3.11 or later. The example needs only the standard library and runs offline.

```sh
python -m tennisquant_data
python -m unittest discover -s tests -v
```

| Fictional observation | What the collector sees | Decision |
| --- | --- | --- |
| Completed match | Explicit completion, a winner and a played score | Eligible for an ordinary rating update |
| Retirement | A score and winner, but the player retired | Exclude from ordinary updates |
| Walkover | A winner was declared without play | Exclude from ordinary updates |
| Missing status | The observation has no explicit status | Preserve it as unknown |

[Read the console output](docs/example.md) or [inspect the sample records](examples/fictional.json).

## How two IDs can describe one match

An ID can distinguish two source records while both describe the same event. The integrity check groups ordinary results by tour, tournament, unordered player pair, normalized round and effective time in UTC. In the example, swapping the players and displaying the same instant at a different UTC offset still produces a collision. A disagreement about the winner is reported with references to both records for review. [Read the integrity check](tennisquant_data/result_integrity.py) and its [regression tests](tests/test_pipeline.py).

The eligibility check answers a different question. It looks at one observation and requires explicit ordinary completion, a winner and a played score. The example also checks the observation's required fields. Try replacing the fictional completed score with `W/O` while keeping the completion label and rerun it. [Inspect the observation contract](tennisquant_data/models.py), [status normalization](tennisquant_data/status.py) and [eligibility rule](tennisquant_data/eligibility.py).

## How this fits TennisQuant

The collector explored provider observations and handoffs. TennisQuant's historical probability models trained on a separately verified Valuebetennis dataset. The companion project shows the model replay, benchmark and terminal that used that history. [Explore TennisQuant](https://github.com/savonian/tennisquant-showcase)

The sample fixtures were written for this edition. TennisQuant Data retains its proprietary source terms.
