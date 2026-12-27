"""Summarize pre-exam activity using complete, verified observation windows."""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import binomtest

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("activity", "exams", "coverage-start", "coverage-end", "out"):
        p.add_argument("--" + name, required=True)
    a = p.parse_args()
    start, end = pd.Timestamp(a.coverage_start), pd.Timestamp(a.coverage_end)
    if end < start: raise ValueError("Invalid coverage range")
    activity = pd.read_csv(a.activity, parse_dates=["date"])
    exams = pd.read_csv(a.exams, parse_dates=["exam_date"])
    if activity.message_count.isna().any() or (activity.message_count < 0).any():
        raise ValueError("Invalid message counts")
    if exams.duplicated(["course", "exam_date"]).any():
        raise ValueError("Duplicate exams")
    rows, curves = [], []
    for e in exams.sort_values("exam_date").itertuples():
        day = e.exam_date
        by_day = activity.loc[activity.course.eq(e.course)].groupby("date").message_count.sum()
        for window in (14, 21):
            first = day - pd.Timedelta(days=window)
            last = day - pd.Timedelta(days=1)
            if first < start or last > end:
                continue
            index = pd.date_range(first, last)
            series = by_day.reindex(index, fill_value=0)
            active = series[series > 0]
            peak = series[series.eq(series.max())] if len(active) else series.iloc[:0]
            total = int(series.sum())
            rows.append({
                "course": e.course, "exam_date": day.date(), "window": window,
                "first_observed_days_before": (day-active.index[0]).days if len(active) else None,
                "at_window_boundary": bool(len(active) and active.index[0] == first),
                "peak_days_before": ";".join(str((day-d).days) for d in peak.index),
                "total_messages": total,
                "final_3_day_share": series.tail(3).sum()/total if total else None,
                "early_7_mean": series.iloc[-14:-7].mean(),
                "late_7_mean": series.tail(7).mean(),
                "difference": series.tail(7).mean()-series.iloc[-14:-7].mean(),
            })
            if window == 14:
                curves.append((e.course, str(day.date()), series))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if not rows:
        print("No fully covered windows; check your verified coverage and calendar.")
        return
    result = pd.DataFrame(rows)
    result.to_csv(out/"exam_summary.csv", index=False)
    primary = result[result.window.eq(14)].copy()
    # Exclude globally overlapping intervals for exploratory sign test.
    eligible = []
    last_end = None
    for x in primary.sort_values("exam_date").itertuples():
        date = pd.Timestamp(x.exam_date)
        if last_end is None or date-pd.Timedelta(days=14) > last_end:
            eligible.append(x.difference)
            last_end = date-pd.Timedelta(days=1)
    nonzero = [d for d in eligible if d != 0]
    print("Complete 14-day exam windows:", len(primary))
    if len(nonzero) >= 5:
        positives = sum(d > 0 for d in nonzero)
        print("Exploratory one-sided sign test:", binomtest(positives,len(nonzero),0.5,alternative="greater").pvalue)
    else:
        print("Insufficient non-overlapping, non-tied windows for useful confirmatory testing; report descriptive results.")
    if curves:
        fig, ax = plt.subplots(figsize=(10,5))
        for course, date, s in curves:
            ax.plot(range(-14,0), s.values, marker="o", label=f"{course} {date}")
        ax.set(xlabel="Days relative to exam", ylabel="Course-related user messages", title="Observed study activity before exams")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out/"exam_activity.png", dpi=180)
        plt.close(fig)

if __name__ == "__main__":
    main()
