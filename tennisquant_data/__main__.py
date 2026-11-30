"""Exercise two collector checks on fictional fixtures supplied with the checkout."""

from datetime import datetime
import json
from pathlib import Path

from .eligibility import played_state_update_eligible
from .models import SourceObservation
from .result_integrity import ResultIdentityReview, require_unique_ordinary_results
from .status import status_from_text


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "fictional.json"


def read_observation(fields: dict) -> SourceObservation:
    """Read the example's explicit observation fields without inferring a winner or date."""
    scheduled_at = fields["scheduled_at"]
    return SourceObservation(**{
        **fields,
        "observed_at": datetime.fromisoformat(fields["observed_at"]),
        "scheduled_at": datetime.fromisoformat(scheduled_at) if scheduled_at else None,
        "status": status_from_text(fields["raw_status"]),
    })


def main() -> None:
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    print("Fictional observations")
    print("Match ID     Normalized status    Ordinary state update")
    for row in example["observations"]:
        obs = read_observation({**example["shared_observation_fields"], **row})
        eligible = not obs.missing_required_fields() and played_state_update_eligible(obs)
        decision = "eligible" if eligible else "excluded"
        print(f"{obs.source_match_id:<12} {obs.status.value:<20} {decision}")

    print("\nCanonical result claims")
    claims = example["canonical_result_claims"]
    first = require_unique_ordinary_results(claims[:1])
    print(f"Single ordinary result: {first['status']}")
    try:
        require_unique_ordinary_results(claims)
    except ResultIdentityReview as review:
        report = review.report
        print(f"Both claims: {report['status']}")
        for sample in report["samples"]:
            print(f"Reason: {sample['reason']}")
            if "context" in sample:
                print(f"Effective time (UTC): {sample['context']['effective_at_utc']}")
            identifiers = [row['source_match_id'] or '(missing ID)' for row in sample['rows']]
            print(f"Records for review: {', '.join(identifiers)}")
    else:
        print("Both claims: PASS")


if __name__ == "__main__":
    main()
