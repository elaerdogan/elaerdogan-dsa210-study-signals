# Inputs and outputs

Dates are local calendar dates in 2026. The tables contain personal activity aggregates. Review them before public sharing.

- `exams.csv` contains the nine dates from the student's recorded schedule. The analysis assumes the schedule is complete for the six courses.
- `course_daily.csv` has 82 dates × 6 courses. The columns message and title count assignments by the two rules. Their sum is message_count. Zero means no observed match.
- `classification.csv` counts the classification outcomes for the same period across all conversations.
- `browser_daily.csv` contains daily SUCourse and Gradescope visit totals by browser. Safari and Chrome summaries were restricted to Oct 2–Nov 30, reindexed to all 60 days with absent dates filled as zero, then joined by date. Counts are visits, including repeated page openings.
- `results/windows.csv` compares 14 and 21 days under both classification rules. The early and late weeks always span the last 14 days. The peak, first day, total and final-three-day fraction refer to the selected lookback. Multiple peaks are separated by slashes. Boundary flags indicate activity on the first available day.
- `results/comparison.csv` joins the primary message analysis with both browsers combined. Missing browser fields indicate no full coverage. The nonoverlap field marks the chronological subset used to assess test feasibility.
- `results/inference.csv` records test feasibility and the median daily change across all nine windows. The minimum possible p-value is a design bound.
- `results/prediction.csv` compares the held-out scores. Browser summaries use the same early and late weeks with separate Safari and combined rows.

## Optional extraction from the original private archive

For private rebuilding only, put the two workplace keyword variants in `private/exclude.txt`, one per line. The original list is withheld for privacy. The script excludes whole threads using case-insensitive whole-word matching. From the project root run

```bash
python src/extract_chatgpt.py --input private/export.zip --output private/fall_counts.csv --audit private/audit.csv
python src/prepare.py private/audit.csv private/rebuilt
```

Compare the two rebuilt tables with the supplied course and classification tables. The audit covers Oct 2–Dec 22. The counts file covers the same fall period. Keep both private. No raw data are needed for the standard analysis.

## Calendar checks

The Fall 2026 dates follow course announcements. MKTG 301 Section C held a quiz on November 9 and its midterm on December 14. Only the midterm enters the analysis. The earlier calendar in historical_exams.csv includes dated announcements and relative dates resolved against their sending week (MATH 101 Midterm 1 and the three MATH 102 exams). It omits exams whose dates could not be established. The historical_counts.csv table leaves weekly counts blank when fewer than 14 dates contain any account activity. To recreate this aggregate from a private export, run `python src/history.py private/export.zip`. Historical classification uses the same matching logic with the earlier course list.
