from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any


class MatchStatus(StrEnum):
    UPCOMING = "upcoming"
    LIVE = "live"
    COMPLETED = "completed"
    RETIREMENT = "retirement"
    WALKOVER = "walkover"
    DEFAULT = "default"
    CANCELLED = "cancelled"
    ABANDONED = "abandoned"
    UNKNOWN = "unknown"


TERMINAL_STATUSES = {
    MatchStatus.COMPLETED,
    MatchStatus.RETIREMENT,
    MatchStatus.WALKOVER,
    MatchStatus.DEFAULT,
    MatchStatus.CANCELLED,
    MatchStatus.ABANDONED,
}


@dataclass(frozen=True, slots=True)
class SourceObservation:
    source: str
    source_match_id: str
    observed_at: datetime
    tour: str | None
    scheduled_at: datetime | None
    player1_source_id: str | None
    player1_name: str | None
    player2_source_id: str | None
    player2_name: str | None
    tournament_source_id: str | None
    tournament_name: str | None
    surface: str | None
    round_name: str | None
    status: MatchStatus
    winner_side: int | None
    scoreline: str | None
    raw_status: str | None

    def __post_init__(self) -> None:
        if self.observed_at.tzinfo is None:
            raise ValueError("observed_at must be timezone-aware")
        if self.scheduled_at is not None and self.scheduled_at.tzinfo is None:
            raise ValueError("scheduled_at must be timezone-aware")
        if self.winner_side not in (None, 1, 2):
            raise ValueError("winner_side must be 1, 2, or None")
        if self.status is MatchStatus.WALKOVER and self.scoreline:
            raise ValueError("walkovers must not carry a played scoreline")

    def missing_required_fields(self) -> list[str]:
        required = {
            "source_match_id": self.source_match_id,
            "tour": self.tour,
            "scheduled_at": self.scheduled_at,
            "player1_source_id": self.player1_source_id,
            "player1_name": self.player1_name,
            "player2_source_id": self.player2_source_id,
            "player2_name": self.player2_name,
            "tournament_source_id": self.tournament_source_id,
            "tournament_name": self.tournament_name,
            "surface": self.surface,
            "round_name": self.round_name,
        }
        missing = [name for name, value in required.items() if value in (None, "")]
        if self.status in {MatchStatus.COMPLETED, MatchStatus.RETIREMENT, MatchStatus.DEFAULT}:
            if not self.scoreline:
                missing.append("scoreline")
            if self.winner_side is None:
                missing.append("winner_side")
        return missing

    def to_json_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["observed_at"] = self.observed_at.astimezone(timezone.utc).isoformat()
        if self.scheduled_at:
            value["scheduled_at"] = self.scheduled_at.astimezone(timezone.utc).isoformat()
        value["status"] = self.status.value
        return value
