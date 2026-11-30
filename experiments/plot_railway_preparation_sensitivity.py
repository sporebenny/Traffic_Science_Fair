
import csv
from pathlib import Path

import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "transit"
    / "railway_preparation_sensitivity.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "transit"

RESEARCH_DATE = "2026-09-12"
PASSENGER_ARRIVAL_TIME = "07:30"

# 本次實驗觀察到的班次切換門檻
SWITCH_THRESHOLD = 14.5


def load_data():
    with open(INPUT_PATH, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def add_research_info():
    plt.figtext(
        0.5,
        0.015,
        (
            f"Research date: {RESEARCH_DATE} | "
            f"Passenger arrival: {PASSENGER_ARRIVAL_TIME}"
        ),
        ha="center",
        fontsize=9,
    )


def plot_total_time(rows):
    preparation = [
        float(row["preparation_minutes"])
        for row in rows
    ]

    total_time = [
        float(row["total_journey_minutes"])
        for row in rows
    ]

    trains = [
        row["selected_train"]
        for row in rows
    ]

    fig, ax = plt.subplots(figsize=(11, 6.5))

    ax.plot(
        preparation,
        total_time,
        marker="o",
        markersize=3,
        linewidth=1.5,
        label="Total journey time",
    )

    # 班次切換門檻
    ax.axvline(
        SWITCH_THRESHOLD,
        linestyle="--",
        linewidth=1.5,
        label="Train switching threshold (14.5 min)",
    )

    # 標示門檻前後的班次
    ax.annotate(
        "Train 102",
        xy=(14.2, 46),
        xytext=(11.5, 49),
        arrowprops={"arrowstyle": "->"},
    )

    ax.annotate(
        "Train 1134",
        xy=(14.7, 64),
        xytext=(16, 67),
        arrowprops={"arrowstyle": "->"},
    )

    ax.set_xlabel("Preparation Time (minutes)")
    ax.set_ylabel("Total Journey Time (minutes)")

    ax.set_title(
        "Effect of Preparation Time on Total Journey Time",
        fontsize=13,
    )

    ax.grid(True, alpha=0.3)
    ax.legend()

    add_research_info()

    fig.tight_layout(rect=[0, 0.05, 1, 1])

    output = OUTPUT_DIR / "railway_preparation_total_time.png"

    fig.savefig(output, dpi=300)
    plt.close(fig)

    print("已輸出：", output)


def plot_waiting_time(rows):
    preparation = [
        float(row["preparation_minutes"])
        for row in rows
    ]

    waiting = [
        float(row["waiting_minutes"])
        for row in rows
    ]

    fig, ax = plt.subplots(figsize=(11, 6.5))

    ax.plot(
        preparation,
        waiting,
        marker="o",
        markersize=3,
        linewidth=1.5,
        label="Waiting time",
    )

    ax.axvline(
        SWITCH_THRESHOLD,
        linestyle="--",
        linewidth=1.5,
        label="Train switching threshold (14.5 min)",
    )

    ax.annotate(
        "Train 102",
        xy=(14.2, 0.3),
        xytext=(10.5, 3),
        arrowprops={"arrowstyle": "->"},
    )

    ax.annotate(
        "Train 1134",
        xy=(14.7, 7.3),
        xytext=(16, 10),
        arrowprops={"arrowstyle": "->"},
    )

    ax.set_xlabel("Preparation Time (minutes)")
    ax.set_ylabel("Waiting Time (minutes)")

    ax.set_title(
        "Effect of Preparation Time on Waiting Time",
        fontsize=13,
    )

    ax.grid(True, alpha=0.3)
    ax.legend()

    add_research_info()

    fig.tight_layout(rect=[0, 0.05, 1, 1])

    output = OUTPUT_DIR / "railway_preparation_waiting_time.png"

    fig.savefig(output, dpi=300)
    plt.close(fig)

    print("已輸出：", output)




def main():
    parser = argparse.ArgumentParser(
        description="臺鐵進站準備時間敏感度分析"
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--arrival",
        default="07:30",
        help="單一旅客抵達時間，預設 07:30",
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
