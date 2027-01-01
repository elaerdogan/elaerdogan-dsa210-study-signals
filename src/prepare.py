"""Convert a private audit into an 82-day panel of course counts."""
import pandas as pd
from pathlib import Path
import sys

def prepare(audit, destination):
    a = pd.read_csv(audit, parse_dates=['date'])
    dates = pd.date_range('2026-10-02', '2026-12-22')
    if not dates.isin(a.date).all():
        raise ValueError('Check export coverage. At least one day has no observed user messages.')
    courses = sorted(pd.read_csv('data/exams.csv').course.unique())
    index = pd.MultiIndex.from_product([dates, courses], names=['date', 'course'])
    data = a[a.course.isin(courses)].pivot_table(index=['date','course'], columns='method',
        values='count', aggfunc='sum', fill_value=0).reindex(index=index, columns=['message','title'], fill_value=0)
    data['message_count'] = data.message + data.title
    out = Path(destination)
    out.mkdir(exist_ok=True, parents=True)
    data.to_csv(out/'course_daily.csv')
    a.groupby('method')['count'].sum().to_csv(out/'classification.csv')

if __name__ == '__main__':
    prepare(sys.argv[1], sys.argv[2])
