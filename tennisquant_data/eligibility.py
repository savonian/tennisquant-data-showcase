import re

from tennisquant_data.models import MatchStatus, SourceObservation


def played_state_update_eligible(observation: SourceObservation) -> bool:
    """Fail closed: only an explicit, scored, won, normally completed match updates state."""
    score = (observation.scoreline or "").strip().lower()
    non_played_markers = ("w/o", "walkover", "default", "ret.", "retired")
    looks_played = bool(re.search(r"\b\d+\s*-\s*\d+\b", score)) and score != "0-0"
    return (
        observation.status is MatchStatus.COMPLETED
        and observation.raw_status == "completed"
        and looks_played
        and not any(marker in score for marker in non_played_markers)
        and observation.winner_side in (1, 2)
    )
