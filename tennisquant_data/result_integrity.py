"""Review ordinary-result identity collisions without selecting or repairing a row."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import re
from typing import Any, Iterable
import unicodedata

RESULT_CONTEXT_VERSION = "tennisquant-data-ordinary-result-context/1"
MAX_SAMPLES = 20


class ResultIdentityReview(ValueError):
    def __init__(self, report: dict[str, Any]) -> None:
        self.report = report
        super().__init__(
            "ordinary result identity REVIEW_REQUIRED: "
            f"duplicate contexts={report['duplicate_context_groups']}, "
            f"conflicting winners={report['conflicting_winner_groups']}, "
            f"invalid contexts={report['invalid_context_rows']}; no automatic alias repair"
        )


def _identity(value: Any) -> str:
    if (not isinstance(value, str) or not 0 < len(value) <= 512
            or value != value.strip() or value.casefold() in {"unknown", "none", "null", "nan"}):
        raise ValueError("missing_or_invalid_identity")
    return value


def _context(row: dict[str, Any]) -> tuple[tuple[Any, ...], str]:
    if row.get("status") != "completed" or row.get("tour") not in {"ATP", "WTA"}:
        raise ValueError("not_an_ordinary_tour_result")
    _identity(row.get("canonical_match_id"))
    _identity(row.get("source_match_id"))
    tournament = _identity(row.get("canonical_tournament_id"))
    p1, p2, winner = (_identity(row.get(key)) for key in (
        "canonical_player1_id", "canonical_player2_id", "canonical_winner_id"))
    if p1 == p2 or winner not in {p1, p2}:
        raise ValueError("invalid_player_pair_or_winner")
    raw_round = row.get("round")
    if not isinstance(raw_round, str) or not 0 < len(raw_round) <= 128:
        raise ValueError("missing_or_invalid_round")
    # Match the consumer's exact comparison form; no round aliases or fuzzy names.
    value = unicodedata.normalize("NFKD", raw_round)
    value = "".join(char for char in value if not unicodedata.combining(char)).casefold()
    round_name = re.sub(r"[^a-z0-9]+", " ", value).strip()
    if not round_name or round_name in {"unknown", "none", "null", "nan", "n a", "na", "tbd", "unspecified"}:
        raise ValueError("missing_or_invalid_round")
    try:
        stamp = datetime.fromisoformat(row["effective_at"])
        if stamp.utcoffset() is None:
            raise ValueError
        instant = stamp.astimezone(timezone.utc).isoformat()
    except (KeyError, TypeError, ValueError, OverflowError):
        raise ValueError("missing_or_invalid_effective_time") from None
    return (row["tour"], tournament, tuple(sorted((p1, p2))), round_name, instant), winner


def require_unique_ordinary_results(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[tuple[Any, ...], list[tuple[dict[str, Any], str]]] = defaultdict(list)
    invalid = []
    count = 0
    for index, row in enumerate(rows):
        count += 1
        reference = {"row_index": index, **{
            key: row.get(key) if isinstance(row.get(key), str) and len(row[key]) <= 512 else None
            for key in ("canonical_match_id", "source_match_id")}}
        try:
            key, winner = _context(row)
            groups[key].append((reference, winner))
        except ValueError as error:
            invalid.append({"reason": str(error), "rows": [reference]})
    duplicates = [(key, members) for key, members in groups.items() if len(members) > 1]
    conflicts = sum(len({winner for _, winner in members}) > 1 for _, members in duplicates)
    samples = invalid[:MAX_SAMPLES]
    for key, members in duplicates:
        if len(samples) >= MAX_SAMPLES:
            break
        samples.append({
            "reason": "conflicting_winners" if len({winner for _, winner in members}) > 1
                      else "duplicate_ordinary_context",
            "context": {"tour": key[0], "tournament_id": key[1], "player_ids": list(key[2]),
                        "round": key[3], "effective_at_utc": key[4]},
            "row_count": len(members), "rows": [row for row, _ in members[:MAX_SAMPLES]],
        })
    report = {
        "schema_version": RESULT_CONTEXT_VERSION,
        "status": "REVIEW_REQUIRED" if duplicates or invalid else "PASS",
        "ordinary_rows": count, "duplicate_context_groups": len(duplicates),
        "excess_context_rows": sum(len(members)-1 for _, members in duplicates),
        "conflicting_winner_groups": conflicts, "invalid_context_rows": len(invalid),
        "samples": samples, "sample_limit": MAX_SAMPLES,
        "samples_truncated": len(invalid)+len(duplicates) > len(samples)
                             or any(len(members) > MAX_SAMPLES for _, members in duplicates),
        "action": "AUTHORITATIVE_REVIEW_REQUIRED_NO_AUTOMATIC_REPAIR" if duplicates or invalid else "NONE",
    }
    if report["status"] != "PASS":
        raise ResultIdentityReview(report)
    return report
