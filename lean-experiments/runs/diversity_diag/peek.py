import csv
def rows(s):return list(csv.DictReader(open(s+'.csv')))
def fmt(x):return round(float(x)*100,2) if x else '-'
def show(r):return " ".join(map(str,[fmt(r[k]) for k in ['delta','lo','hi']]+[round(float(r["p"]),4) if r["p"] else '-',round(float(r["p_holm"]),4) if r.get("p_holm") else '-']))
if __name__=="__main__":
 a=rows('repetition')
 for c in ['2B','3A.restart','3B.restart','3C','4.goedel','4.deepseek','4.concise','4.goedel.retry3','4.portfolio4','4.portfolio6']:
    d={(r['split'],r['metric']):r for r in a if r['corpus']==c}
    print(c,'earlier',[(d['earlier',k]['n'],fmt(d['earlier',k]['mean'])) for k in ['raw','norm','skeleton','open1','open2']], 'permuted', [fmt(d['permuted',k]['mean']) for k in ['raw','norm','skeleton','open1','open2']], 'overall',[(k,*[fmt(d['all',k][t]) for t in ['mean','median','p90']]) for k in ['tfidf','jaccard']])
 for r in rows("core"):
    if r["metric"] in ("tfidf","jaccard","open1","open2") and int(r['n'])>1:
        print(r['corpus'],r['metric'],r['n'],fmt(r['FF']),fmt(r['FP']),show(r))
 print('sig')
 for r in rows('policies'):
    if r["p"] and float(r["p"])<.05 and r["policy"]!='passM' and r['scope']=='all':
        print(r["corpus"],r["B"],r["policy"],show(r))
