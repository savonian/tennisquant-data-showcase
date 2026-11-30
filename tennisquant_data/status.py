from tennisquant_data.models import MatchStatus


def status_from_text(value: object) -> MatchStatus:
    text = str(value or "").strip().lower()
    if text in {"upcoming", "scheduled", "not started"}:
        return MatchStatus.UPCOMING
    if text in {"inplay", "in play", "live"} or text.startswith("set "):
        return MatchStatus.LIVE
    if "walkover" in text or text in {"wo", "w/o"}:
        return MatchStatus.WALKOVER
    if "retir" in text:
        return MatchStatus.RETIREMENT
    if "default" in text or "disqual" in text:
        return MatchStatus.DEFAULT
    if "cancel" in text or "postpon" in text:
        return MatchStatus.CANCELLED
    if "abandon" in text or "interrupt" in text or "suspend" in text:
        return MatchStatus.ABANDONED
    if text in {"ended", "finished", "complete", "completed"}:
        return MatchStatus.COMPLETED
    return MatchStatus.UNKNOWN
