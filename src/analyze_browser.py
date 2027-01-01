"""Analyze aggregate SUCourse/Gradescope visits during covered exam windows."""
from pathlib import Path
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

COLS = ["safari_sucourse", "safari_gradescope", "chrome_sucourse", "chrome_gradescope"]

def load_data(path):
    daily = pd.read_csv(path, parse_dates=["date"]).sort_values("date").set_index("date")
    if daily.index.has_duplicates or daily.empty:
        raise ValueError("The input must contain one row for each calendar day.")
    if not daily.index.equals(pd.date_range(daily.index.min(), daily.index.max(), name="date")):
        raise ValueError("Missing dates: determine coverage before treating gaps as zero.")
    if daily[COLS].isna().any().any() or (daily[COLS] < 0).any().any():
        raise ValueError("Visit counts must be nonnegative and complete.")
    return daily

def summarize(daily, exams, window=14):
    safari = daily[COLS[:2]].sum(axis=1)
    combined = daily[COLS].sum(axis=1)
    rows = []
    for e in exams.sort_values("exam_date").itertuples():
        start = e.exam_date - pd.Timedelta(days=window)
        end = e.exam_date - pd.Timedelta(days=1)
        if start < daily.index.min() or end > daily.index.max():
            continue
        for name, series in [("Safari", safari), ("Combined", combined)]:
            s = series.loc[start:end]
            early, late = int(s.iloc[-14:-7].sum()), int(s.iloc[-7:].sum())
            active = s[s > 0]
            total = int(s.sum())
            rows.append({
                "course": e.course, "exam_date": e.exam_date.date().isoformat(),
                "source": name, "window": window,
                "first_observed_days_before": int((e.exam_date - active.index[0]).days) if len(active) else None,
                "at_window_boundary": bool(len(active) and active.index[0] == start),
                "early_7_visits": early, "late_7_visits": late,
                "late_minus_early_daily_mean": (late-early)/7,
                "percent_change": ((late-early)/early*100) if early else None,
                "final_3_day_share": s.tail(3).sum()/total if total else None,
                "total_visits": total
            })
    return pd.DataFrame(rows)

def plots(daily, exams, results, out):
    selected = results[results["source"].eq("Combined")]
    dates = pd.to_datetime(selected["exam_date"])
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(11, 4.3))
    ax.plot(daily.index, daily[COLS].sum(axis=1), color="#25597a", lw=1.6, label="Both browsers")
    ax.plot(daily.index, daily[COLS[:2]].sum(axis=1), color="#c48143", lw=1.2, alpha=.9, label="Safari only")
    for i, (date, course) in enumerate(zip(dates,selected.course)):
        ax.axvline(date, color="#7a7a7a", lw=.9, alpha=.55, ls="--")
        ax.text(date, .96-.10*(i%3), course, transform=ax.get_xaxis_transform(),
                rotation=90, ha="right", va="top", fontsize=8, color="#444")
    ax.set(title="Academic website visits across the common browser period",
           xlabel="Date", ylabel="Daily visits")
    ax.legend(loc="upper left", frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out/"browser_timeline.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1,2,figsize=(11,4.6),sharey=True,sharex=True)
    for ax, name in zip(axes,["Safari","Combined"]):
        d=results[results.source.eq(name)].reset_index(drop=True)
        pos=range(len(d))
        ax.barh([i-.18 for i in pos],d.early_7_visits,height=.34,label="Days 14–8",color="#9ab9c8")
        ax.barh([i+.18 for i in pos],d.late_7_visits,height=.34,label="Days 7–1",color="#235d80")
        ax.set_yticks(list(pos),[f"{c} · {dt[5:]}" for c,dt in zip(d.course,d.exam_date)])
        ax.set_title(name)
        ax.set_xlabel("Visits")
        ax.invert_yaxis() if ax is axes[0] else None
    axes[1].legend(frameon=False,loc="lower right")
    fig.suptitle("Early vs. late pre-exam academic website activity")
    fig.tight_layout()
    fig.savefig(out/"browser_exam_windows.png",dpi=180)
    plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--activity", default="data/browser_daily.csv")
    p.add_argument("--exams", default="data/exams.csv")
    p.add_argument("--out", default="results")
    a=p.parse_args()
    daily=load_data(a.activity)
    exams=pd.read_csv(a.exams,parse_dates=["exam_date"])
    if exams.duplicated(["course","exam_date"]).any():
        raise ValueError("Duplicate exams.")
    out=Path(a.out)
    out.mkdir(parents=True,exist_ok=True)
    result=summarize(daily,exams)
    if result.empty:
        raise ValueError("No complete 14-day windows.")
    result.to_csv(out/"browser_exam_summary.csv",index=False,float_format="%.5f")
    result21=summarize(daily,exams,21)
    result21.to_csv(out/"browser_exam_sensitivity_21d.csv",index=False,float_format="%.5f")
    plots(daily,exams,result,out)
    print(result.to_string(index=False))

if __name__ == "__main__":
    main()
