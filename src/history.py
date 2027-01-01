"""Optional private extraction for earlier semesters. Export only exam-level counts."""
from pathlib import Path
from collections import Counter
import sys
import pandas as pd
import extract_chatgpt as chat

def build(path):
    exams=pd.read_csv('data/historical_exams.csv',parse_dates=['exam_date'])
    chat.PATTERNS={c:chat.re.compile(r'(?<![A-Z0-9])'+c[:-3]+r'[\s_-]*'+c[-3:]+r'(?![A-Z0-9])',chat.re.I) for c in exams.course.unique()}
    counts,_,dates=chat.extract([Path(path)])
    observed=set(dates)
    rows=[]
    for e in exams.itertuples():
        days=pd.date_range(end=e.exam_date-pd.Timedelta(days=1),periods=14).strftime('%Y-%m-%d')
        coverage=sum(day in observed for day in days)
        hits=[counts[day,e.course] for day in days]
        rows.append([coverage,sum(hits[:7]) if coverage==14 else None,sum(hits[7:]) if coverage==14 else None])
    exams[['observed_days','early','late']]=rows
    exams.to_csv('data/historical_counts.csv',index=False,float_format='%.0f')

if __name__=='__main__':
    build(sys.argv[1])
