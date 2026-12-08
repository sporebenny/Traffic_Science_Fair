


import unittest
from datetime import date

from experiments.railway_date_applicability import (
    evaluate_date_applicability,
)


class TestRailwayDateApplicability(unittest.TestCase):

    def test_daily_train(self):
        train = {
            "weekly_rule": "DAILY_MARKED"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 12)
        )

        self.assertEqual(
            result[0], "ELIGIBLE_BY_RULE"
        )

    def test_friday_to_sunday_match(self):
        train = {
            "weekly_rule": "FRIDAY_TO_SUNDAY"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 12)
        )

        self.assertEqual(
            result[0], "ELIGIBLE_BY_RULE"
        )

    def test_friday_to_sunday_no_match(self):
        train = {
            "weekly_rule": "FRIDAY_TO_SUNDAY"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 14)
        )

        self.assertEqual(
            result[0], "NOT_ELIGIBLE_BY_RULE"
        )

    def test_saturday_sunday_holiday_weekend(self):
        train = {
            "weekly_rule": "SATURDAY_SUNDAY_HOLIDAY"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 12)
        )

        self.assertEqual(
            result[0], "ELIGIBLE_BY_RULE"
        )

    def test_saturday_sunday_holiday_weekday(self):
        train = {
            "weekly_rule": "SATURDAY_SUNDAY_HOLIDAY"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 14)
        )

        self.assertEqual(
            result[0], "REQUIRES_REVIEW"
        )

    def test_sunday_suspended_on_saturday(self):
        train = {
            "weekly_rule": "SUNDAY_SUSPENDED"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 12)
        )

        self.assertEqual(
            result[0], "ELIGIBLE_BY_RULE"
        )

    def test_sunday_suspended_on_sunday(self):
        train = {
            "weekly_rule": "SUNDAY_SUSPENDED"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 13)
        )

        self.assertEqual(
            result[0], "NOT_ELIGIBLE_BY_RULE"
        )



    def test_friday_to_sunday_on_friday(self):
        train = {"weekly_rule": "FRIDAY_TO_SUNDAY"}
        result = evaluate_date_applicability(
            train, date(2026, 9, 11)
        )
        self.assertEqual(result[0], "ELIGIBLE_BY_RULE")

    def test_friday_to_sunday_on_sunday(self):
        train = {"weekly_rule": "FRIDAY_TO_SUNDAY"}
        result = evaluate_date_applicability(
            train, date(2026, 9, 13)
        )
        self.assertEqual(result[0], "ELIGIBLE_BY_RULE")

    def test_saturday_sunday_holiday_on_sunday(self):
        train = {"weekly_rule": "SATURDAY_SUNDAY_HOLIDAY"}
        result = evaluate_date_applicability(
            train, date(2026, 9, 13)
        )
        self.assertEqual(result[0], "ELIGIBLE_BY_RULE")

    def test_sunday_suspended_on_monday(self):
        train = {"weekly_rule": "SUNDAY_SUSPENDED"}
        result = evaluate_date_applicability(
            train, date(2026, 9, 14)
        )
        self.assertEqual(result[0], "ELIGIBLE_BY_RULE")

    def test_daily_train_on_monday(self):
        train = {"weekly_rule": "DAILY_MARKED"}
        result = evaluate_date_applicability(
            train, date(2026, 9, 14)
        )
        self.assertEqual(result[0], "ELIGIBLE_BY_RULE")
        
    def test_unknown_rule(self):
        train = {
            "weekly_rule": "UNKNOWN"
        }

        result = evaluate_date_applicability(
            train, date(2026, 9, 12)
        )

        self.assertEqual(
            result[0], "REQUIRES_REVIEW"
        )


if __name__ == "__main__":
    unittest.main()
