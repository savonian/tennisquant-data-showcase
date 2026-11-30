from copy import deepcopy
from dataclasses import replace
from datetime import datetime
import json
from unittest import TestCase

from tennisquant_data.__main__ import EXAMPLE, read_observation
from tennisquant_data.eligibility import played_state_update_eligible
from tennisquant_data.models import MatchStatus
from tennisquant_data.result_integrity import ResultIdentityReview, require_unique_ordinary_results
from tennisquant_data.status import status_from_text


class ObservationTests(TestCase):
    def setUp(self):
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.observations = [
            read_observation({**data["shared_observation_fields"], **row})
            for row in data["observations"]
        ]

    def test_only_ordinary_completed_observation_is_eligible(self):
        self.assertEqual(
            [row.status for row in self.observations],
            [MatchStatus.COMPLETED, MatchStatus.RETIREMENT, MatchStatus.WALKOVER, MatchStatus.UNKNOWN],
        )
        self.assertEqual([played_state_update_eligible(row) for row in self.observations],
                         [True, False, False, False])
        unknown = self.observations[-1]
        self.assertIsNotNone(unknown.scoreline)
        self.assertIsNone(unknown.winner_side)

    def test_status_alias_alone_cannot_authorize_a_state_update(self):
        self.assertEqual(status_from_text("Finished"), MatchStatus.COMPLETED)
        row = replace(self.observations[0], raw_status="Finished")
        self.assertFalse(played_state_update_eligible(row))

    def test_ordinary_status_requires_a_winner_and_played_score(self):
        completed = self.observations[0]
        for score, winner in ((None, 1), ("0-0", 1), ("6-4 ret.", 1), ("6-4 6-3", None)):
            with self.subTest(score=score, winner=winner):
                row = replace(completed, scoreline=score, winner_side=winner)
                self.assertFalse(played_state_update_eligible(row))
        self.assertIn("winner_side", replace(completed, winner_side=None).missing_required_fields())

    def test_walkover_rejects_played_scoreline(self):
        with self.assertRaisesRegex(ValueError, "walkovers"):
            replace(self.observations[2], scoreline="6-0")

    def test_timestamps_validate_timezone_and_serialize_as_utc(self):
        completed = self.observations[0]
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            replace(completed, scheduled_at=datetime(2025, 4, 12, 14, 0))
        local_time = datetime.fromisoformat("2025-04-12T17:00:00+03:00")
        self.assertEqual(replace(completed, scheduled_at=local_time).to_json_dict()["scheduled_at"],
                         "2025-04-12T14:00:00+00:00")


class IntegrityTests(TestCase):
    def setUp(self):
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.first, self.second = data["canonical_result_claims"]

    def test_single_ordinary_result_passes(self):
        report = require_unique_ordinary_results([self.first])
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["ordinary_rows"], 1)

    def test_reversed_players_and_equivalent_utc_report_conflicting_winners(self):
        rows = [self.first, self.second]
        before = deepcopy(rows)
        with self.assertRaises(ResultIdentityReview) as caught:
            require_unique_ordinary_results(rows)
        report = caught.exception.report
        self.assertEqual(report["status"], "REVIEW_REQUIRED")
        self.assertEqual(report["duplicate_context_groups"], 1)
        self.assertEqual(report["conflicting_winner_groups"], 1)
        self.assertEqual(report["samples"][0]["context"]["effective_at_utc"], "2025-04-12T14:00:00+00:00")
        self.assertEqual(rows, before)

    def test_same_winner_still_requires_duplicate_review(self):
        same_winner = {**self.second, "canonical_winner_id": self.first["canonical_winner_id"]}
        with self.assertRaises(ResultIdentityReview) as caught:
            require_unique_ordinary_results([self.first, same_winner])
        self.assertEqual(caught.exception.report["samples"][0]["reason"], "duplicate_ordinary_context")
        self.assertEqual(caught.exception.report["conflicting_winner_groups"], 0)

    def test_invalid_winner_and_timestamp_require_review(self):
        for field, value in (("canonical_winner_id", "example-outsider"), ("effective_at", "2025-04-12")):
            with self.subTest(field=field), self.assertRaises(ResultIdentityReview) as caught:
                require_unique_ordinary_results([{**self.first, field: value}])
            self.assertEqual(caught.exception.report["invalid_context_rows"], 1)

    def test_distinct_instants_stay_separate(self):
        later = {**self.second, "effective_at": "2025-04-12T17:00:01+03:00"}
        self.assertEqual(require_unique_ordinary_results([self.first, later])["status"], "PASS")
