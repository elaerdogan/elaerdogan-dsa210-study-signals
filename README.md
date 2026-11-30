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
