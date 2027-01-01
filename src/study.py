"""Rebuild the exam comparisons and a chronological prediction exercise."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from scipy.stats import binomtest
from analyze_browser import main as browser

out = Path('results')
out.mkdir(exist_ok=True)

def compare(panel, exams):
    rows, curves, labels = [], [], []
    for e in exams.itertuples():
        d = panel[panel.course == e.course].set_index('date')
        dates = pd.date_range(end=e.exam_date-pd.Timedelta(days=1),periods=21)
        x = d.loc[dates]
        assert len(x)==21
        for column in ['message_count','message']:
            for window in [14,21]:
                y = x[column].tail(window).to_numpy()
                active = np.flatnonzero(y)
                total = y.sum()
                early,late = y[-14:-7].sum(),y[-7:].sum()
                rows.append(dict(course=e.course,exam_date=e.exam_date,rule=column,window=window,
                    first_days_before=window-active[0] if total else np.nan,
                    boundary=bool(y[0]),active_days=len(active),early=early,late=late,
                    daily_difference=(late-early)/7, total=total,
                    peak_days_before='/'.join(map(str,window-np.flatnonzero(y==y.max()))) if total else '',
                    final_three_share=y[-3:].sum()/total if total else np.nan))
        curves.append(x.message_count.tail(14).to_numpy())
        labels.append(f'{e.course}   {e.exam_date:%d %b}')
    r = pd.DataFrame(rows)
    r.to_csv(out/'windows.csv',index=False,float_format='%.6f')
    primary = r.query('window==14 and rule=="message_count"').copy()
    last = None
    selected = []
    for e in primary.itertuples():
        if last is None or (e.exam_date-last).days>=14:
            selected.append(e.Index)
            last = e.exam_date
    primary['nonoverlap'] = primary.index.isin(selected)
    diffs = primary.loc[selected,'late']-primary.loc[selected,'early']
    n = int((diffs!=0).sum())
    k = int((diffs>0).sum())
    status = 'Skipped per plan' if n<5 else binomtest(k,n,.5,alternative='greater').pvalue
    pd.DataFrame([dict(selected=len(selected),positive=k,nonties=n,sign_test=status,
        min_possible_p=2.**(-n),median_daily_change=primary.daily_difference.median())]).to_csv(out/'inference.csv',index=False)
    b = pd.read_csv(out/'browser_exam_summary.csv',parse_dates=['exam_date'])
    b = b[b.source=='Combined'][['course','exam_date','early_7_visits','late_7_visits']]
    joined = primary.merge(b,how='left',on=['course','exam_date'],validate='1:1')
    joined.to_csv(out/'comparison.csv',index=False,float_format='%.5f')
    fig,ax = plt.subplots(figsize=(10,4.9))
    arr = np.array(curves)
    cmap=LinearSegmentedColormap.from_list('ink',['#f2f5f5','#81c9bd','#165777','#102e45'])
    ax.imshow(np.log1p(arr),aspect='auto',cmap=cmap)
    for (i,j),value in np.ndenumerate(arr):
        if value:
            ax.text(j,i,str(value),ha='center',va='center',color='white' if value>=10 else '#0c3040',fontsize=10)
    ax.set_yticks(range(len(labels)),labels)
    ax.set_xticks(range(14),range(-14,0))
    ax.axvline(6.5,color='#de7950',lw=2)
    ax.set_title('Course messages in the two weeks before each exam',loc='left',pad=14,weight='bold')
    ax.set_xlabel('Days relative to the exam  •  Blank cells show zero matches  •  Shading uses log(1 + count)',labelpad=12)
    for spine in ax.spines.values(): spine.set_visible(False)
    fig.tight_layout()
    fig.savefig(out/'messages.png',dpi=160)
    plt.close(fig)
    print(joined[['course','early','late','nonoverlap']])
    print('Median daily difference',primary.daily_difference.median())

def predict(panel,exams):
    # At the end of day t only counts through t are available.
    records=[]
    for course,d in panel.groupby('course'):
        s=d.set_index('date').message_count.sort_index()
        dates=exams.loc[exams.course==course,'exam_date']
        for day in s.index[6:]:
            if day>pd.Timestamp('2026-12-16'): continue
            hist=s.loc[:day].tail(7)
            ahead=(dates-day).dt.days
            records.append([day,course,int(ahead.between(1,7).any()),np.log1p(hist.iloc[-1]),
                            np.log1p(hist.tail(3).sum()),(hist>0).sum()])
    d=pd.DataFrame(records,columns=['date','course','target','today','recent','active'])
    train=d[d.date<='2026-11-21']
    test=d[d.date>='2026-11-29'].copy()
    assert train.date.max()+pd.Timedelta(days=7)<test.date.min()
    cols=['today','recent','active']
    model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000))
    model.fit(train[cols],train.target)
    test['logistic']=model.predict_proba(test[cols])[:,1]
    test['baseline']=train.target.mean()
    from sklearn.tree import DecisionTreeClassifier
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.metrics import precision_recall_fscore_support
    models = {
        'decision_tree': DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, random_state=42),
        'random_forest': RandomForestClassifier(n_estimators=300, max_depth=3, min_samples_leaf=5, random_state=42),
        'gradient_boosting': GradientBoostingClassifier(n_estimators=50, learning_rate=.05, max_depth=2, min_samples_leaf=5, random_state=42)
    }
    for name, candidate in models.items():
        candidate.fit(train[cols], train.target)
        test[name] = candidate.predict_proba(test[cols])[:,1]
    # All three predictors are zero when the trailing week is silent.
    counts = pd.crosstab(test.target, test.active.gt(0)).reindex(
        index=[1,0], columns=[False,True], fill_value=0)
    counts.columns=['no_matches','any_matches']
    counts.to_csv(out/'activity_gap.csv')
    fig,ax=plt.subplots(figsize=(9,3.1))
    fig.subplots_adjust(left=.23,right=.96,bottom=.23,top=.68)
    fig.text(.04,.83,'How often was the previous week silent?',fontsize=17,weight='bold',color='#102634')
    fig.text(.04,.73,'Course-days in the test period  /  Percentage with zero matched messages in the trailing seven days',fontsize=10)
    for j, (target,row) in enumerate(counts.iterrows()):
        share=100*row.no_matches/row.sum()
        ax.barh(1-j,100,color='#e4efee',height=.6)
        ax.barh(1-j,share,color='#14596a',height=.6)
        ax.text(2,1-j,f'{row.no_matches} of {row.sum()}   ({share:.0f}%)',va='center',color='white',weight='bold')
    ax.set(yticks=[1,0],yticklabels=['Exam within 7 days','No exam within 7 days'],xlim=(0,100))
    ax.set_xticks([0,25,50,75,100],['0%','25%','50%','75%','100%'])
    ax.tick_params(length=0,pad=8)
    for spine in ax.spines.values(): spine.set_visible(False)
    fig.savefig(out/'activity_gap.png',dpi=160)
    plt.close(fig)
    errors=[]
    for course, group in test.groupby('course'):
        errors.append(dict(course=course, observations=len(group), positives=group.target.sum(),
            baseline_brier=brier_score_loss(group.target, group.baseline),
            model_brier=brier_score_loss(group.target, group.logistic)))
    pd.DataFrame(errors).to_csv(out/'course_errors.csv', index=False, float_format='%.6f')
    rows=[]
    for name in ['baseline','logistic',*models]:
        y,p=test.target,test[name]
        precision, recall, f1, _ = precision_recall_fscore_support(
            y, p>=.5, average='binary', zero_division=0)
        rows.append(dict(model=name, alerts=int((p>=.5).sum()), precision=precision,
                    recall=recall, f1=f1, train_n=len(train),train_positive=train.target.sum(),
                    test_n=len(test),test_positive=y.sum(),roc_auc=roc_auc_score(y,p),
                    average_precision=average_precision_score(y,p),brier=brier_score_loss(y,p)))
    scores=pd.DataFrame(rows)
    scores.to_csv(out/'prediction.csv',index=False,float_format='%.6f')
    print(scores.to_string(index=False))

if __name__=='__main__':
    browser()
    panel=pd.read_csv('data/course_daily.csv',parse_dates=['date'])
    exams=pd.read_csv('data/exams.csv',parse_dates=['exam_date']).sort_values('exam_date')
    assert len(panel)==492 and not panel.duplicated(['date','course']).any()
    assert (panel.message+panel.title==panel.message_count).all()
    assert panel.message_count.sum()==pd.read_csv('data/classification.csv').query("method in ['title','message']")['count'].sum()
    compare(panel,exams)
    predict(panel,exams)
