import unittest

from datetime import date

from experiments.build_railway_data_audit import audit_train


class TestRailwayDataAudit(unittest.TestCase):

    def setUp(self):
        self.research_date = date(2026, 9, 12)
        self.raw_train = {
            "Train": "4138",
            "Type": "1",
            "BreastFeed": "N",
            "Route": "",
            "Package": "N",
            "OverNightStn": "",
            "LineDir": "1",
            "Line": "0",
            "Dinning": "N",
            "FoodSrv": "N",
            "Cripple": "N",
            "CarClass": "1131",
            "Bike": "Y",
            "ExtraTrain": "N",
            "Everyday": "Y",
            "Note": "每日行駛。",
            "NoteEng": "",
            "TimeInfos": [
                {
                    "Station": "1080",
                    "Order": 3,
                    "DEPTime": "05:28:00",
                },
                {
                    "Station": "1000",
                    "Order": 12,
                    "ARRTime": "06:08:00",
                },
            ],
        }

        self.row = {
            "train_no": "4138",
            "departure": "05:28:00",
            "arrival": "06:08:00",
            "travel_minutes": "40.0",
            "Type": "1",
            "BreastFeed": "N",
            "Route": "",
            "Package": "N",
            "OverNightStn": "",
            "LineDir": "1",
            "Line": "0",
            "Dinning": "N",
            "FoodSrv": "N",
            "Cripple": "N",
            "CarClass": "1131",
            "Bike": "Y",
            "ExtraTrain": "N",
            "Everyday": "Y",
            "Note": "每日行駛。",
            "NoteEng": "",
            "weekly_rule": "DAILY_MARKED",
        }

        self.update_time = "2026-09-04 17:38:26"

    def audit(self, raw_trains=None, row=None):
        return audit_train(
            row or self.row,
            raw_trains if raw_trains is not None else [self.raw_train],
            self.research_date,
            self.update_time,
        )

    def test_matching_source(self):
        result = self.audit()

        self.assertEqual(
            result["source_match_status"], "MATCHED"
        )
        self.assertEqual(
            result["verification_status"],
            "SOURCE_MATCHED_RULE_ONLY",
        )

    def test_missing_train(self):
        result = self.audit(raw_trains=[])

        self.assertEqual(
            result["source_match_status"], "NOT_FOUND"
        )
        self.assertEqual(
            result["verification_status"],
            "SOURCE_REQUIRES_REVIEW",
        )

    def test_duplicate_train(self):
        result = self.audit(
            raw_trains=[self.raw_train, self.raw_train]
        )

        self.assertEqual(
            result["source_match_status"], "AMBIGUOUS"
        )

    def test_departure_time_mismatch(self):
        changed = dict(self.raw_train)
        changed["TimeInfos"] = [
            dict(stop) for stop in self.raw_train["TimeInfos"]
        ]
        changed["TimeInfos"][0]["DEPTime"] = "05:29:00"

        result = self.audit(raw_trains=[changed])

        self.assertEqual(
            result["source_match_status"], "MISMATCH"
        )
        self.assertIn(
            "departure",
            result["source_field_mismatches"],
        )

    def test_travel_minutes_mismatch(self):
        changed_row = dict(self.row)
        changed_row["travel_minutes"] = "41.0"

        result = self.audit(row=changed_row)

        self.assertEqual(
            result["source_match_status"], "MISMATCH"
        )
        self.assertIn(
            "travel_minutes",
            result["source_field_mismatches"],
        )

    def test_unverified_actual_operation(self):
        result = self.audit()

        self.assertIn(
            "不代表官方已確認當日實際行駛",
            result["limitation"],
        )


    def test_arrival_time_mismatch(self):
        changed = dict(self.raw_train)
        changed["TimeInfos"] = [
            dict(stop) for stop in self.raw_train["TimeInfos"]
        ]
        changed["TimeInfos"][1]["ARRTime"] = "06:09:00"

        result = self.audit(raw_trains=[changed])

        self.assertEqual(
            result["source_match_status"], "MISMATCH"
        )
        self.assertIn(
            "arrival",
            result["source_field_mismatches"],
        )

    def test_date_rule_requires_review(self):
        changed_row = dict(self.row)
        changed_row["weekly_rule"] = "SATURDAY_SUNDAY_HOLIDAY"

        result = audit_train(
            changed_row,
            [self.raw_train],
            date(2026, 9, 11),
            self.update_time,
        )

        self.assertEqual(
            result["source_match_status"], "MATCHED"
        )
        self.assertEqual(
            result["date_applicability"], "REQUIRES_REVIEW"
        )
        self.assertEqual(
            result["verification_status"], "RULE_REQUIRES_REVIEW"
        )


    def test_wrong_station_order(self):
        changed = dict(self.raw_train)

        changed["TimeInfos"] = [
            dict(stop) for stop in self.raw_train["TimeInfos"]
        ]

        changed["TimeInfos"][0]["Order"] = 12
        changed["TimeInfos"][1]["Order"] = 3

        result = self.audit(raw_trains=[changed])

        self.assertEqual(
            result["source_match_status"], "MISMATCH"
        )

        self.assertIn(
            "STATION_ORDER",
            result["source_field_mismatches"],
        )


if __name__ == "__main__":
    unittest.main()
