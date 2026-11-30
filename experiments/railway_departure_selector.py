
import argparse
import csv
from pathlib import Path
from datetime import date, datetime, timedelta

from experiments.railway_date_applicability import (
    evaluate_date_applicability,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TIMETABLE_PATH = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "railway_trains_taoyuan_taipei.csv"
)


def parse_time(value):
    """將多種時間格式轉換成 time。"""

    value = str(value).strip()

    formats = (
        "%H:%M:%S",
        "%H:%M",
        "%H%M",
    )

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).time()
        except ValueError:
            continue

    raise ValueError(f"無法辨識時間格式：{value}")


def load_timetable(file_path=TIMETABLE_PATH):
    """讀取桃園至臺北的臺鐵時刻表 CSV。"""

    trains = []

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "train_no",
            "departure",
            "arrival",
            "travel_minutes",
        }

        if not required_columns.issubset(
            reader.fieldnames or []
        ):
            raise ValueError(
                "CSV 欄位不完整，必要欄位為："
                "train_no、departure、arrival、travel_minutes"
            )

        for row in reader:
            trains.append(row)

    return trains


def select_next_train(
    trains,
    passenger_arrival_time,
    research_date=None,
    preparation_minutes=0,
):
    """
    根據旅客抵達時間、研究日期及準備時間，
    找出下一班符合日期規則的列車。

    preparation_minutes:
        旅客進站及前往月台的準備時間。
        預設 0 是為了保留舊測試的相容性。
    """

    if preparation_minutes < 0:
        raise ValueError("準備時間不可小於 0")

    passenger_time = parse_time(
        passenger_arrival_time
    )

    if research_date is not None:
        if isinstance(research_date, str):
            research_date = date.fromisoformat(
                research_date
            )

        if not isinstance(research_date, date):
            raise ValueError("研究日期格式錯誤")

        base_date = research_date
    else:
        base_date = date.today()

    passenger_datetime = datetime.combine(
        base_date,
        passenger_time
    )

    ready_datetime = (
        passenger_datetime
        + timedelta(minutes=preparation_minutes)
    )

    candidates = []

    for train in trains:

        # 有指定研究日期時，先判斷班次適用性
        if research_date is not None:

            status, reason = evaluate_date_applicability(
                train,
                research_date
            )

            # 只選擇符合目前行駛規則的班次
            if status != "ELIGIBLE_BY_RULE":
                continue

        else:
            status = "NOT_DATE_CHECKED"
            reason = "未指定研究日期，未進行日期適用性判斷"

        departure_time = parse_time(
            train["departure"]
        )

        departure_datetime = datetime.combine(
            base_date,
            departure_time
        )

        # 必須在旅客完成準備後才發車
        if departure_datetime <= ready_datetime:
            continue

        waiting_minutes = (
            departure_datetime - ready_datetime
        ).total_seconds() / 60

        travel_minutes = float(
            train["travel_minutes"]
        )

        total_journey_minutes = (
            preparation_minutes
            + waiting_minutes
            + travel_minutes
        )

        candidates.append({
            "train_no": train["train_no"],
            "passenger_arrival_time": passenger_time.strftime(
                "%H:%M"
            ),
            "ready_time": ready_datetime.strftime("%H:%M:%S"),
            "departure": departure_time.strftime("%H:%M:%S"),
            "arrival": parse_time(train["arrival"]).strftime("%H:%M:%S"),
            "preparation_minutes": preparation_minutes,
            "waiting_minutes": waiting_minutes,
            "travel_minutes": travel_minutes,
            "total_journey_minutes": total_journey_minutes,
            "date_applicability": status,
            "applicability_reason": reason,
        })

    if not candidates:
        return None

    candidates.sort(
        key=lambda item: item["total_journey_minutes"]
    )

    return candidates[0]


def display_result(result, research_date):

    print("\n========== PT-06C 臺鐵下一班列車選擇器 ==========")
    print(f"研究日期：{research_date}")

    if result is None:
        print("找不到符合日期規則及準備時間的列車。")
        print("請確認研究日期、抵達時間及時刻表資料。")
        print("================================================")
        return

    print(f"旅客抵達桃園站：{result['passenger_arrival_time']}")
    print(
        f"進站準備時間："
        f"{result['preparation_minutes']:g} 分鐘"
    )
    print(f"可開始候車時間：{result['ready_time']}")

    print(f"\n選擇車次：{result['train_no']}")
    print(f"桃園站發車時間：{result['departure']}")
    print(f"臺北站抵達時間：{result['arrival']}")

    print(
        f"候車時間：{result['waiting_minutes']:.1f} 分鐘"
    )

    print(
        f"臺鐵乘車時間：{result['travel_minutes']:.1f} 分鐘"
    )

    print(
        f"從抵達車站至臺北總時間："
        f"{result['total_journey_minutes']:.1f} 分鐘"
    )

    print("\n日期適用性：")
    print(result["date_applicability"])
    print(result["applicability_reason"])

    print("\n研究限制：")
    print("日期適用性依據目前取得的班次規則判斷，")
    print("尚未代表官方已確認當日實際行駛。")
    print("進站準備時間目前為研究情境假設，尚待實證。")

    print("================================================")


def main():

    parser = argparse.ArgumentParser(
        description="PT-06C 臺鐵日期與時間整合選班器"
    )

    parser.add_argument(
        "--arrival",
        required=True,
        help="旅客抵達桃園車站時間，例如 07:30"
    )

    parser.add_argument(
        "--date",
        default="2026-09-12",
        help="研究日期，預設為 2026-09-12"
    )

    parser.add_argument(
        "--prep",
        type=float,
        default=5,
        help="進站準備時間（分鐘），可使用小數，預設 5"
    )
    
    args = parser.parse_args()

    research_date = date.fromisoformat(args.date)

    trains = load_timetable()

    result = select_next_train(
        trains,
        args.arrival,
        research_date=research_date,
        preparation_minutes=args.prep,
    )

    display_result(
        result,
        research_date
    )


if __name__ == "__main__":
    main()
