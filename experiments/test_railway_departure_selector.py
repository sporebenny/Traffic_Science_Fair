
import unittest
from datetime import date

from experiments.railway_departure_selector import (
    parse_time,
    select_next_train,
)


class TestRailwayDepartureSelector(unittest.TestCase):

    def setUp(self):
        self.trains = [
            {
                "train_no": "4154",
                "departure": "07:30:00",
                "arrival": "08:12:00",
                "travel_minutes": "42",
                "weekly_rule": "DAILY_MARKED",
            },
            {
                "train_no": "1136",
                "departure": "08:16:00",
                "arrival": "08:57:00",
                "travel_minutes": "41",
                "weekly_rule": "DAILY_MARKED",
            },
            {
                "train_no": "1140",
                "departure": "09:00:00",
                "arrival": "09:42:00",
                "travel_minutes": "42",
                "weekly_rule": "DAILY_MARKED",
            },
        ]

    def test_parse_time_with_seconds(self):
        result = parse_time("07:30:00")
        self.assertEqual(result.strftime("%H:%M"), "07:30")

    def test_parse_time_without_seconds(self):
        result = parse_time("07:30")
        self.assertEqual(result.strftime("%H:%M"), "07:30")

    def test_train_departing_at_exact_ready_time_is_not_selectable(self):

        result = select_next_train(
            self.trains,
            "07:30"
        )

        self.assertEqual(result["train_no"], "1136")

    def test_select_next_train(self):
        result = select_next_train(
            self.trains,
            "08:15"
        )

        self.assertEqual(result["train_no"], "1136")
        self.assertEqual(result["waiting_minutes"], 1)

    def test_no_available_train(self):
        result = select_next_train(
            self.trains,
            "23:00"
        )

        self.assertIsNone(result)

    def test_preparation_time(self):
        result = select_next_train(
            self.trains,
            "07:30",
            preparation_minutes=5
        )

        self.assertEqual(result["train_no"], "1136")
        self.assertEqual(result["ready_time"], "07:35:00")
        self.assertEqual(result["waiting_minutes"], 41)

    def test_total_journey_time(self):
        result = select_next_train(
            self.trains,
            "07:30",
            preparation_minutes=5
        )

        self.assertEqual(
            result["total_journey_minutes"],
            87
        )

    def test_date_applicability_filter(self):
        trains = [
            {
                "train_no": "130",
                "departure": "07:40",
                "arrival": "08:20",
                "travel_minutes": "40",
                "weekly_rule": "SUNDAY_SUSPENDED",
            },
            {
                "train_no": "1136",
                "departure": "08:16",
                "arrival": "08:57",
                "travel_minutes": "41",
                "weekly_rule": "DAILY_MARKED",
            },
        ]

        result = select_next_train(
            trains,
            "07:30",
            research_date=date(2026, 9, 13),
            preparation_minutes=0
        )

        self.assertEqual(result["train_no"], "1136")

    def test_invalid_preparation_time(self):
        with self.assertRaises(ValueError):
            select_next_train(
                self.trains,
                "07:30",
                preparation_minutes=-1
            )


if __name__ == "__main__":
    unittest.main()
