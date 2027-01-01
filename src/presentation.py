"""Build the anonymous reveal chart and a self-contained comparison page."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

daily=pd.read_csv('data/course_daily.csv',parse_dates=['date'])
exams=pd.read_csv('data/exams.csv',parse_dates=['exam_date'])
items=[]
for e in exams.itertuples():
    days=pd.date_range(end=e.exam_date-pd.Timedelta(days=1), periods=14)
    x=daily[daily.course==e.course].set_index('date').loc[days]
    items.append(dict(label=e.course[:-3]+' '+e.course[-3:]+' · '+e.exam_date.strftime('%b %d'),
                      all=x.message_count.tolist(),direct=x.message.tolist()))
chosen=[4,3,2]
assert [items[i]['label'].split(' ·')[0] for i in chosen]==['MATH 306','DSA 210','IE 303']
fig,ax=plt.subplots(figsize=(11,4.7))
fig.subplots_adjust(left=.11,right=.97,bottom=.15,top=.76)
bg='#102634'
fig.patch.set_facecolor(bg)
ax.set_facecolor(bg)
fig.text(.04,.86,'Which row is DSA 210?',fontsize=24,weight='bold',color='white')
fig.text(.04,.79,'Each bar counts the messages I sent that day. All three rows use the same scale.',color='#bee0e4',fontsize=12)
ax.axvspan(-7.5,-.5,color='#1c3948')
for j,i in enumerate(chosen):
    y=2-j
    ax.text(-15.2,y+.27,'ABC'[j],fontsize=18,color='white',weight='bold',va='center')
    ax.hlines(y,-14.5,-.5,color='#597583',lw=1)
    for d,v in zip(range(-14,0),items[i]['all']):
        if v:
            ax.bar(d,v/80,bottom=y,width=.66,color='#ffae77' if d>=-3 else '#60d7c6')
            ax.text(d,y+v/80+.04,str(v),color='white',ha='center',fontsize=10)
ax.set(xlim=(-14.5,-.5),ylim=(-.04,2.97),yticks=[],xticks=range(-14,0))
ax.tick_params(colors='#cfe4ea',length=0,pad=8,labelsize=11)
ax.set_xlabel('Days before the exam',color='white',labelpad=8,fontsize=11)
for s in ax.spines.values():s.set_visible(False)
fig.savefig('results/guess.png',dpi=155)
plt.close(fig)
template=Path('src/explorer.html').read_text()
Path('index.html').write_text(template.replace('DATA_HERE',json.dumps(items)))
