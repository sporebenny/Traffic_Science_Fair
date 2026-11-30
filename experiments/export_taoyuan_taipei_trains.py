
import json
import csv
from pathlib import Path
from datetime import datetime, date, timedelta
from collections import Counter


# ============================================================
# 1. 資料位置
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

input_path = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "raw"
    / "railway_timetable_raw.json"
)

output_path = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "railway_trains_taoyuan_taipei.csv"
)


# ============================================================
# 2. 研究車站代碼
# ============================================================

TAOYUAN_STATION = "1080"
TAIPEI_STATION = "1000"


# ============================================================
# 3. 原始班次資訊欄位
# ============================================================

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




def calculate_travel_minutes(departure, arrival):
    """
    計算兩站間乘車時間，支援跨午夜。
    時間格式：HH:MM:SS
    """

    departure_time = datetime.strptime(
        departure, "%H:%M:%S"
    )
    arrival_time = datetime.strptime(
        arrival, "%H:%M:%S"
    )

    base_date = date(2000, 1, 1)

    departure_datetime = datetime.combine(
        base_date, departure_time.time()
    )

    arrival_datetime = datetime.combine(
        base_date, arrival_time.time()
    )

    if arrival_datetime < departure_datetime:
        arrival_datetime += timedelta(days=1)

    seconds = (
        arrival_datetime - departure_datetime
    ).total_seconds()

    return seconds / 60







# ============================================================
# 4. 班次適用性初步分類
# ============================================================






def classify_service(train):
    """
    區分班次行駛標記、備註性質及待確認狀態。
    不直接將備註解讀為最終日期適用性。
    """

    everyday = str(train.get("Everyday", "")).strip().upper()
    note = str(train.get("Note", "") or "").strip()

    # 1. 班次行駛標記
    if everyday == "Y":
        category = "DAILY_MARKED"
        status = "DAILY_MARKED_NOT_DATE_VERIFIED"

    elif everyday == "N":
        category = "NON_DAILY_MARKED"
        status = "DATE_RULE_REQUIRES_CONFIRMATION"

    else:
        category = "UNKNOWN"
        status = "INSUFFICIENT_INFORMATION"

    # 2. 備註性質
    if not note:
        note_type = "NO_NOTE"

    elif "跨日" in note:
        note_type = "CROSS_MIDNIGHT"

    elif any(keyword in note for keyword in [
        "不發售無座票",
        "親子車廂",
        "騰雲座艙",
        "自由座車廂",
    ]):
        note_type = "PASSENGER_OR_CARRIAGE_RESTRICTION"

    elif "逢週" in note:
        note_type = "WEEKLY_OPERATION_RULE"

    elif "每日行駛" in note:
        note_type = "DAILY_OPERATION_NOTE"

    else:
        note_type = "OTHER_NOTE_REQUIRES_REVIEW"

    # 3. 特殊班次的文字規則
    if "逢週五至日行駛" in note:
        weekly_rule = "FRIDAY_TO_SUNDAY"

    elif "逢週六、日及例假日行駛" in note:
        weekly_rule = "SATURDAY_SUNDAY_HOLIDAY"

    elif "逢週日停駛" in note:
        weekly_rule = "SUNDAY_SUSPENDED"

    elif everyday == "Y":
        weekly_rule = "DAILY_MARKED"

    else:
        weekly_rule = "UNKNOWN"

    return category, status, note_type, weekly_rule


# ============================================================
# 5. 讀取臺鐵原始時刻表
# ============================================================

print("開始讀取臺鐵原始時刻表...")
print("----------------------------------------")

with open(input_path, "r", encoding="utf-8") as file:
    data = json.load(file)

train_infos = data["TrainInfos"]

print("原始車次數量:", len(train_infos))
print("原始資料更新時間:", data.get("UpdateTime", "未提供"))


# ============================================================
# 6. 篩選桃園 → 臺北班次
# ============================================================

qualified_trains = []

for train in train_infos:

    time_infos = train.get("TimeInfos", [])

    taoyuan_info = None
    taipei_info = None

    for station in time_infos:

        station_code = str(station.get("Station", ""))

        if station_code == TAOYUAN_STATION:
            taoyuan_info = station

        elif station_code == TAIPEI_STATION:
            taipei_info = station

    # 必須兩站都有停靠
    if taoyuan_info is None or taipei_info is None:
        continue

    # 確認桃園在臺北之前
    try:
        taoyuan_order = int(taoyuan_info["Order"])
        taipei_order = int(taipei_info["Order"])
    except (KeyError, TypeError, ValueError):
        continue

    if taoyuan_order >= taipei_order:
        continue

    departure = taoyuan_info.get("DEPTime")
    arrival = taipei_info.get("ARRTime")

    if not departure or not arrival:
        continue

    # --------------------------------------------------------
    # 計算乘車時間，正確處理跨午夜
    # --------------------------------------------------------

    try:
        travel_minutes = calculate_travel_minutes(
            departure,
            arrival
        )
    except ValueError:
        continue

    departure_time = datetime.strptime(
        departure, "%H:%M:%S"
    )

    departure_datetime = datetime.combine(
        date(2000, 1, 1),
        departure_time.time()
    )

    # --------------------------------------------------------
    # 保留原始班次資訊
    # --------------------------------------------------------

    record = {
        "train_no": train.get("Train", ""),
        "departure": departure,
        "arrival": arrival,
        "travel_minutes": f"{travel_minutes:.1f}",
    }

    for field in RAW_FIELDS:
        record[field] = train.get(field, "")

    # --------------------------------------------------------
    # 建立初步班次分類
    # --------------------------------------------------------
    category, status, note_type, weekly_rule = classify_service(train)

    record["service_category"] = category
    record["service_status"] = status
    record["service_note_type"] = note_type
    record["weekly_rule"] = weekly_rule

    # 用時間物件排序，避免文字排序造成跨午夜問題
    record["_sort_time"] = departure_datetime

    qualified_trains.append(record)


# ============================================================
# 7. 按桃園出發時間排序
# ============================================================

qualified_trains.sort(
    key=lambda train: train["_sort_time"]
)


# ============================================================
# 8. 建立輸出資料夾
# ============================================================

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# 9. 輸出 CSV
# ============================================================

fieldnames = [
    "train_no",
    "departure",
    "arrival",
    "travel_minutes",
    *RAW_FIELDS,
    "service_category",
    "service_status",
    "service_note_type",
    "weekly_rule",
]

with open(
    output_path,
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()

    for train in qualified_trains:

        output_record = {
            key: value
            for key, value in train.items()
            if key != "_sort_time"
        }

        writer.writerow(output_record)


# ============================================================
# 10. 統計分類結果
# ============================================================

category_counts = Counter(
    train["service_category"]
    for train in qualified_trains
)

status_counts = Counter(
    train["service_status"]
    for train in qualified_trains
)


# ============================================================
# 11. 顯示結果
# ============================================================

print("----------------------------------------")
print("臺鐵桃園 → 臺北研究班次")
print("----------------------------------------")

print("符合條件的班次數量:", len(qualified_trains))

print("\n班次分類統計：")

for category, count in sorted(category_counts.items()):
    print(f"{category}: {count}")

print("\n適用性確認狀態統計：")

for status, count in sorted(status_counts.items()):
    print(f"{status}: {count}")

print("\nCSV 已建立:", output_path)

print("----------------------------------------")
print("前 5 筆資料")
print("----------------------------------------")

for train in qualified_trains[:5]:

    print(
        train["train_no"],
        train["departure"],
        train["arrival"],
        train["Everyday"],
        train["service_category"],
        train["service_status"],
    )

print("----------------------------------------")
print("PT-06B-1 資料匯出完成")
