


import argparse
import csv
from datetime import date
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "railway_trains_taoyuan_taipei.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "railway_date_applicability.csv"
)


def evaluate_date_applicability(train, research_date):
    """
    根據班次行駛規則，判斷指定日期是否符合納入條件。

    注意：符合規則不代表已取得官方實際行駛證明。
    """

    weekly_rule = str(
        train.get("weekly_rule", "")
    ).strip()

    weekday = research_date.weekday()
    # Monday = 0, Sunday = 6

    if weekly_rule == "DAILY_MARKED":
        return (
            "ELIGIBLE_BY_RULE",
            "原始資料標記為每日行駛，尚未核對當日實際行駛紀錄"
        )

    if weekly_rule == "FRIDAY_TO_SUNDAY":
        if weekday in (4, 5, 6):
            return (
                "ELIGIBLE_BY_RULE",
                "研究日期為星期五至星期日"
            )

        return (
            "NOT_ELIGIBLE_BY_RULE",
            "研究日期不在星期五至星期日範圍"
        )

    if weekly_rule == "SATURDAY_SUNDAY_HOLIDAY":
        if weekday in (5, 6):
            return (
                "ELIGIBLE_BY_RULE",
                "研究日期為星期六或星期日"
            )

        return (
            "REQUIRES_REVIEW",
            "非週末日期，仍需確認是否為官方公告例假日"
        )

    if weekly_rule == "SUNDAY_SUSPENDED":
        if weekday == 6:
            return (
                "NOT_ELIGIBLE_BY_RULE",
                "研究日期為星期日，該班次停駛"
            )

        return (
            "ELIGIBLE_BY_RULE",
            "研究日期不是星期日"
        )

    return (
        "REQUIRES_REVIEW",
        "缺少可辨識的行駛日期規則"
    )


def evaluate_timetable(research_date):
    results = []

    with open(
        INPUT_PATH,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for train in reader:
            status, reason = evaluate_date_applicability(
                train,
                research_date
            )

            results.append({
                "train_no": train.get("train_no", ""),
                "departure": train.get("departure", ""),
                "arrival": train.get("arrival", ""),
                "research_date": research_date.isoformat(),
                "weekly_rule": train.get("weekly_rule", ""),
                "date_applicability": status,
                "applicability_reason": reason,
                "Everyday": train.get("Everyday", ""),
                "Note": train.get("Note", ""),
            })

    return results


def export_results(results):
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not results:
        raise ValueError("沒有可輸出的班次資料")

    fieldnames = list(results[0].keys())

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)


def main():
    parser = argparse.ArgumentParser(
        description="PT-06B-2 指定日期班次適用性判斷"
    )

    parser.add_argument(
        "--date",
        default="2026-09-12",
        help="研究日期，格式 YYYY-MM-DD"
    )

    args = parser.parse_args()

    research_date = date.fromisoformat(args.date)

    results = evaluate_timetable(research_date)

    export_results(results)

    counts = {}

    for result in results:
        status = result["date_applicability"]
        counts[status] = counts.get(status, 0) + 1

    print("=" * 55)
    print("PT-06B-2 指定日期班次適用性判斷")
    print("=" * 55)

    print("研究日期：", research_date)
    print("星期：", research_date.strftime("%A"))
    print("班次總數：", len(results))

    print("\n適用性分類：")

    for status, count in sorted(counts.items()):
        print(f"{status}: {count}")

    print("\n輸出檔案：", OUTPUT_PATH)
    print("=" * 55)


if __name__ == "__main__":
    main()

