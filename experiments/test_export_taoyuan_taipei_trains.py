

import unittest

from experiments.export_taoyuan_taipei_trains import (
    classify_service,
    calculate_travel_minutes,
)


class TestRailwayServiceClassification(unittest.TestCase):

    def test_daily_train(self):
        train = {
            "Everyday": "Y",
            "Note": "每日行駛。"
        }

        result = classify_service(train)

        self.assertEqual(result[0], "DAILY_MARKED")
        self.assertEqual(
            result[1],
            "DAILY_MARKED_NOT_DATE_VERIFIED"
        )
        self.assertEqual(
            result[2],
            "DAILY_OPERATION_NOTE"
        )
        self.assertEqual(result[3], "DAILY_MARKED")

    def test_weekend_train(self):
        train = {
            "Everyday": "N",
            "Note": "逢週六、日及例假日行駛。"
        }

        result = classify_service(train)

        self.assertEqual(result[0], "NON_DAILY_MARKED")
        self.assertEqual(
            result[1],
            "DATE_RULE_REQUIRES_CONFIRMATION"
        )
        self.assertEqual(
            result[3],
            "SATURDAY_SUNDAY_HOLIDAY"
        )

    def test_sunday_suspended_train(self):
        train = {
            "Everyday": "N",
            "Note": "逢週日停駛。"
        }

        result = classify_service(train)

        self.assertEqual(
            result[3],
            "SUNDAY_SUSPENDED"
        )

    def test_friday_to_sunday_with_carriage_restriction(self):
        note = (
            "逢週五至日行駛。"
            "本班次第12車為親子車廂。"
        )

        train = {
            "Everyday": "N",
            "Note": note
        }

        result = classify_service(train)

        self.assertEqual(
            result[2],
            "PASSENGER_OR_CARRIAGE_RESTRICTION"
        )
        self.assertEqual(
            result[3],
            "FRIDAY_TO_SUNDAY"
        )

        # 確認原始備註不會被分類邏輯修改
        self.assertEqual(train["Note"], note)

    def test_unknown_everyday(self):
        train = {
            "Everyday": "",
            "Note": ""
        }

        result = classify_service(train)

        self.assertEqual(result[0], "UNKNOWN")
        self.assertEqual(
            result[1],
            "INSUFFICIENT_INFORMATION"
        )


class TestRailwayTravelTime(unittest.TestCase):

    def test_normal_travel_time(self):
        result = calculate_travel_minutes(
            "07:30:00",
            "08:12:00"
        )

        self.assertEqual(result, 42.0)

    def test_cross_midnight(self):
        result = calculate_travel_minutes(
            "23:50:00",
            "00:20:00"
        )

        self.assertEqual(result, 30.0)

    def test_invalid_time(self):
        with self.assertRaises(ValueError):
            calculate_travel_minutes(
                "25:70:00",
                "08:20:00"
            )


if __name__ == "__main__":
    unittest.main()

