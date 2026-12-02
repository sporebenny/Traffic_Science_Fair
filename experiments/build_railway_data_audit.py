import argparse
import csv
import json
from datetime import date, datetime, timedelta
from pathlib import Path

from experiments.railway_date_applicability import (
    evaluate_date_applicability,
)

RAW_PATH = Path("data/transit/raw/railway_timetable_raw.json")
CSV_PATH = Path("data/transit/railway_trains_taoyuan_taipei.csv")
OUTPUT_PATH = Path("data/transit/railway_data_audit.csv")

DEPARTURE_STATION = "1080"
ARRIVAL_STATION = "1000"

RAW_FIELDS = [
    "Type",
    "BreastFeed",
    "Route",
    "Package",
    "OverNightStn",
    "LineDir",
    "Line",
    "Dinning",
    "FoodSrv",
    "Cripple",
    "CarClass",
    "Bike",
    "ExtraTrain",
    "Everyday",
    "Note",
    "NoteEng",
]


def calculate_minutes(departure, arrival):
    departure_time = datetime.strptime(
        departure, "%H:%M:%S"
    )
    arrival_time = datetime.strptime(
        arrival, "%H:%M:%S"
    )

    if arrival_time < departure_time:
        arrival_time += timedelta(days=1)

    return (
        arrival_time - departure_time
    ).total_seconds() / 60


def load_raw_data():
    with RAW_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def load_exported_data():
    with CSV_PATH.open(
        encoding="utf-8-sig",
        newline="",
    ) as f:
        return list(csv.DictReader(f))


def find_station_stop(train, station_code):
    stops = [
        stop
        for stop in train.get("TimeInfos", [])
        if stop.get("Station") == station_code
    ]

    if len(stops) != 1:
        return None

    return stops[0]


def audit_train(row, raw_trains, research_date, source_update_time):
    train_no = row["train_no"]

    matches = [
        train
        for train in raw_trains
        if str(train.get("Train", "")) == train_no
    ]

    result = {
        "audit_id": f"{research_date:%Y%m%d}-{train_no}",
        "source_file": str(RAW_PATH),
        "timetable_valid_date": research_date.isoformat(),
        "source_update_time": source_update_time,
        "train_no": train_no,
        "departure_station_code": DEPARTURE_STATION,
        "arrival_station_code": ARRIVAL_STATION,
        "departure": row["departure"],
        "arrival": row["arrival"],
        "travel_minutes": row["travel_minutes"],
        "Everyday": row.get("Everyday", ""),
        "Note": row.get("Note", ""),
        "NoteEng": row.get("NoteEng", ""),
        "weekly_rule": row.get("weekly_rule", ""),
        "date_applicability": "",
        "applicability_reason": "",
        "raw_train_match_count": len(matches),
        "source_match_status": "",
        "source_field_mismatches": "",
        "verification_status": "",
        "limitation": (
            "來源資料一致性及程式規則判斷，"
            "不代表官方已確認當日實際行駛。"
        ),
    }

    applicability, reason = evaluate_date_applicability(
        row, research_date
    )

    result["date_applicability"] = applicability
    result["applicability_reason"] = reason

    if len(matches) == 0:
        result["source_match_status"] = "NOT_FOUND"

    elif len(matches) > 1:
        result["source_match_status"] = "AMBIGUOUS"

    else:
        raw_train = matches[0]
        mismatches = []

        # 核對原始車次欄位
        for field in RAW_FIELDS:
            if str(row.get(field, "")) != str(
                raw_train.get(field, "")
            ):
                mismatches.append(field)

        # 核對桃園、臺北停靠資料
        departure_stop = find_station_stop(
            raw_train, DEPARTURE_STATION
        )
        arrival_stop = find_station_stop(
            raw_train, ARRIVAL_STATION
        )

        if departure_stop is None:
            mismatches.append("DEPARTURE_STATION_STOP")

        if arrival_stop is None:
            mismatches.append("ARRIVAL_STATION_STOP")

        if (
            departure_stop is not None
            and arrival_stop is not None
        ):
            try:
                departure_order = int(
                    departure_stop["Order"]
                )
                arrival_order = int(
                    arrival_stop["Order"]
                )

                if departure_order >= arrival_order:
                    mismatches.append("STATION_ORDER")

            except (KeyError, TypeError, ValueError):
                mismatches.append("STATION_ORDER_INVALID")

        if (
            departure_stop is not None
            and arrival_stop is not None
        ):
            raw_departure = departure_stop.get("DEPTime", "")
            raw_arrival = arrival_stop.get("ARRTime", "")

            if raw_departure != row["departure"]:
                mismatches.append("departure")

            if raw_arrival != row["arrival"]:
                mismatches.append("arrival")

            try:
                raw_minutes = calculate_minutes(
                    raw_departure, raw_arrival
                )
                exported_minutes = float(
                    row["travel_minutes"]
                )

                if abs(raw_minutes - exported_minutes) > 0.01:
                    mismatches.append("travel_minutes")

            except (ValueError, TypeError):
                mismatches.append("travel_minutes_invalid")

        result["source_field_mismatches"] = ";".join(
            mismatches
        )

        result["source_match_status"] = (
            "MATCHED" if not mismatches else "MISMATCH"
        )

    # 分開呈現來源核對與日期規則判斷
    if result["source_match_status"] != "MATCHED":
        result["verification_status"] = (
            "SOURCE_REQUIRES_REVIEW"
        )
    elif applicability == "ELIGIBLE_BY_RULE":
        result["verification_status"] = (
            "SOURCE_MATCHED_RULE_ONLY"
        )
    elif applicability == "NOT_ELIGIBLE_BY_RULE":
        result["verification_status"] = (
            "NOT_ELIGIBLE_BY_RULE"
        )
    else:
        result["verification_status"] = (
            "RULE_REQUIRES_REVIEW"
        )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="建立臺鐵桃園至臺北班次資料稽核紀錄"
    )

    parser.add_argument(
        "--date",
        default="2026-09-12",
        help="時刻表研究日期，格式 YYYY-MM-DD",
    )

    args = parser.parse_args()
    research_date = date.fromisoformat(args.date)

    raw_data = load_raw_data()
    exported_rows = load_exported_data()

    raw_trains = raw_data.get("TrainInfos", [])
    source_update_time = raw_data.get("UpdateTime", "")

    if not exported_rows:
        raise ValueError("匯出 CSV 沒有班次資料。")

    results = [
        audit_train(
            row,
            raw_trains,
            research_date,
            source_update_time,
        )
        for row in exported_rows
    ]

    fieldnames = list(results[0].keys())

    with OUTPUT_PATH.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
        )
        writer.writeheader()
        writer.writerows(results)

    matched = sum(
        r["source_match_status"] == "MATCHED"
        for r in results
    )

    mismatched = sum(
        r["source_match_status"] == "MISMATCH"
        for r in results
    )

    not_found = sum(
        r["source_match_status"] == "NOT_FOUND"
        for r in results
    )

    ambiguous = sum(
        r["source_match_status"] == "AMBIGUOUS"
        for r in results
    )

    print("=" * 50)
    print("臺鐵資料稽核完成")
    print("=" * 50)
    print("研究日期：", research_date)
    print("原始 JSON UpdateTime：", source_update_time)
    print("原始車次總數：", len(raw_trains))
    print("匯出班次總數：", len(exported_rows))
    print("來源一致：", matched)
    print("來源不一致：", mismatched)
    print("原始車次不存在：", not_found)
    print("原始車次重複：", ambiguous)
    print("輸出檔案：", OUTPUT_PATH)


if __name__ == "__main__":
    main()
