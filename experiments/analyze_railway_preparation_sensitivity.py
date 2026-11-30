


import argparse
import csv
from decimal import Decimal
from pathlib import Path

from experiments.railway_departure_selector import (
    load_timetable,
    select_next_train,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "railway_preparation_sensitivity.csv"
)


def generate_preparation_times():
    """產生一般區間與切換門檻附近的準備時間。"""

    preparation_times = set()

    # 一般區間：0～20 分鐘，每 1 分鐘
    for minute in range(21):
        preparation_times.add(Decimal(minute))

    # 門檻區間：13～16 分鐘，每 0.1 分鐘
    value = Decimal("13.0")

    while value <= Decimal("16.0"):
        preparation_times.add(value)
        value += Decimal("0.1")

    return sorted(preparation_times)


def run_analysis(
    arrival_time,
    research_date,
    output_path=OUTPUT_PATH,
):
    """執行準備時間敏感度分析並輸出 CSV。"""

    trains = load_timetable()

    preparation_times = generate_preparation_times()

    results = []

    for preparation in preparation_times:

        result = select_next_train(
            trains,
            arrival_time,
            research_date=research_date,
            preparation_minutes=float(preparation),
        )

        if result is None:
            row = {
                "preparation_minutes": str(preparation),
                "passenger_arrival_time": arrival_time,
                "selected_train": "",
                "ready_time": "",
                "departure_time": "",
                "arrival_time": "",
                "waiting_minutes": "",
                "travel_minutes": "",
                "total_journey_minutes": "",
                "date_applicability": "NO_AVAILABLE_TRAIN",
            }

        else:
            row = {
                "preparation_minutes": str(preparation),
                "passenger_arrival_time": result[
                    "passenger_arrival_time"
                ],
                "selected_train": result["train_no"],
                "ready_time": result["ready_time"],
                "departure_time": result["departure"],
                "arrival_time": result["arrival"],
                "waiting_minutes": round(
                    result["waiting_minutes"], 2
                ),
                "travel_minutes": round(
                    result["travel_minutes"], 2
                ),
                "total_journey_minutes": round(
                    result["total_journey_minutes"], 2
                ),
                "date_applicability": result[
                    "date_applicability"
                ],
            }

        results.append(row)

    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fieldnames = [
        "preparation_minutes",
        "passenger_arrival_time",
        "selected_train",
        "ready_time",
        "departure_time",
        "arrival_time",
        "waiting_minutes",
        "travel_minutes",
        "total_journey_minutes",
        "date_applicability",
    ]

    with open(
        output_path,
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n========== PT-06C-2 敏感度分析 ==========")
    print(f"研究日期：{research_date}")
    print(f"旅客抵達時間：{arrival_time}")
    print(f"測試情境數：{len(results)}")
    print(f"輸出檔案：{output_path}")

    train_counts = {}

    for row in results:
        train = row["selected_train"] or "無可用班次"
        train_counts[train] = train_counts.get(train, 0) + 1

    print("\n各班次被選中的情境數：")

    for train, count in sorted(train_counts.items()):
        print(f"車次 {train}：{count} 組")

    print("========================================")

    return results


def main():
    parser = argparse.ArgumentParser(
        description="臺鐵進站準備時間敏感度分析"
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--arrival",
        default="07:30",
        help="單一旅客抵達桃園站時間，預設 07:30",
    )

    group.add_argument(
        "--arrivals",
        nargs="+",
        help="多組旅客抵達時間，例如 07:00 07:15 07:45 08:00",
    )

    parser.add_argument(
        "--date",
        default="2026-09-12",
        help="研究日期，預設 2026-09-12",
    )

    args = parser.parse_args()

    arrival_times = (
        args.arrivals if args.arrivals else [args.arrival]
    )

    for arrival_time in arrival_times:
        if args.arrivals:
            time_label = arrival_time.replace(":", "")
            output_path = OUTPUT_PATH.with_name(
                f"railway_preparation_sensitivity_{time_label}.csv"
            )
        else:
            output_path = OUTPUT_PATH

        run_analysis(
            arrival_time=arrival_time,
            research_date=args.date,
            output_path=output_path,
        )


if __name__ == "__main__":
    main()
