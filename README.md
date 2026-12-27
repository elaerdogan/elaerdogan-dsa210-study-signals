# Study Signals

**DSA 210 Course Project · Ela Erdoğan**

How many days before an exam does my study activity first appear in my digital records, and when does it intensify?

## Data

This project uses my own ChatGPT history, course website visits, and exam calendar.

| Source | Current status |
| --- | --- |
| Safari | 3,977 SUCourse and Gradescope visits across 172 days |
| Chrome | 884 SUCourse and Gradescope visits across 44 days |
| Exam calendar | Fall 2026 dates available |
| ChatGPT | Export and processing pending |

## Method

- **First observed study activity.** Find the earliest course-related ChatGPT exchange within 14 days before each exam. Check whether a 21-day window changes the result.
- **Study intensity.** Plot daily course-related message counts and report the peak day and the share of activity in the final three days.
- **Browser activity.** Compare Safari alone with Safari and Chrome combined on overlapping dates. Use SUCourse and Gradescope visits as an indicator of general academic activity.
- **Optional prediction experiment.** If enough distinct exam periods are available, test whether daily activity helps identify days with an exam in the next seven days.

## Preliminary browser results

| Exam | Visits 14–8 days before | Visits 7–1 days before |
| --- | ---: | ---: |
| MATH 204 · 7 November 2026 | 207 | 224 |
| MATH 306 · 28 November 2026 | 99 | 189 |

These counts combine Safari and Chrome and cover all courses. The first observed activity may occur after studying has already begun offline or elsewhere.

## Data sharing

The repository will contain code, charts, and daily aggregate counts. Raw browsing records and chat transcripts are kept private.


## Research questions and hypotheses

- **Study onset:** Measure the earliest observed course-related user message within the 14-day window; repeat using 21 days.
- **Study intensity:** Compare average daily course-related message counts on days 7–1 and 14–8 before each exam. H0: the median paired difference is zero. H1: the median paired difference is positive. Report effect size and an exploratory one-sided exact sign test only if sufficient non-overlapping, fully observed windows exist.
- **Cross-source comparison:** Examine whether course-related messages and general academic website activity display similar pre-exam patterns, accounting for browser coverage.

## Preprocessing and analysis plan

Convert ChatGPT timestamps to Europe/Istanbul dates, retain user messages on the current conversation branch, deduplicate message IDs, and classify course codes using explicit message matches or an unambiguous conversation title. Aggregate by date and course without storing conversation text. Unmatched and ambiguous messages are excluded from course-level counts. Validate classification quality and observation coverage before interpreting results.

Complete the exam calendar, exclude exam day, and compare fully observed windows. Report first observed activity, peak day, final-three-day activity share, and early/late window differences. Use chronological validation and a simple baseline for any prediction experiment; skip machine learning if independent exam periods are insufficient.

## Reproducibility

Install the dependencies and run locally with Python 3.10+:

```bash
pip install -r requirements.txt
python src/extract_chatgpt.py --input private/conversations.json --output private/daily_chatgpt.csv
python src/analyze_exams.py --activity private/daily_chatgpt.csv --exams data/exams_template.csv --coverage-start YYYY-MM-DD --coverage-end YYYY-MM-DD --out private/results
```

Replace the date placeholders with verified coverage bounds, and complete the starter calendar before analysis. Private raw and intermediate files are excluded by `.gitignore`.

## Limitations

Digital activity is not a measurement of total study duration or learning outcomes. Keyword classification may miss messages or assign them incorrectly, and exam windows can overlap. General website visits do not identify which course was studied. Findings from one student cannot be generalized to other students.

## Current status

The ChatGPT export is pending. AI assistance was used to draft the analysis scaffold; it has been smoke-tested with synthetic inputs, not validated on the real export. No synthetic observations or unverified analysis results are included in this repository.
