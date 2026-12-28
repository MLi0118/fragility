from protocol import *
import csv,numpy as np
from collections import defaultdict
from scipy.stats import combine_pvalues
def summary():
    agg=Counter()
    for tag in [*SET,'sd']:
        stage=read(D/(tag+'-accounting.json'))
        vals=Counter()
        for s in stage['stages'].values():vals.update(s)
        agg.update(vals)
        print(tag,stage['permutable'],round(stage['uniform_ks_p'],4),round(stage['elapsed']/3600,2),round(vals['gpu_s']/3600,2),round(vals['judge_s']/3600,2),*[vals[k] for k in ['allowance','tokens','prefill','slots','segments','endpoints','absorbed','pairs','unknown_pairs','unknown','repeat','disagree','conflict','prior_conflict']])
        if tag=='sd':continue
        r=read(D/(tag+'-controls.json'));print(r['flags'])
        for k in ['wide','closed','wide_charge_all','mid','adaptive','depth0','depth2','depth4']:
            y=r['scores'][k]
            print(k,*[round(y[a],4) for a in ['cost','proxy_pp','points','ticket_pass']],y['individual_pp'])
        print('paired',*[str(tuple(round(v,3) for v in r['policies'][k]['range_pp'])) for k in ['original','restart','mid_gain','early_gain','ridge_gain']])
        print('ridge counts',r['policies']['ridge_choices_on_known_failures'])
        print('delta',[round(t,4) for t in r['contrasts']['wide minus closed']['boot95']])
    print('all',agg)
    for tags in [list(SET),[*SET,'sd']]:
        ps=defaultdict(list)
        for tag in tags:
            for y in csv.DictReader((D/(tag+'-diagnostics.csv')).open()):
                ps[y['test']].append(float(y['p']))
        print('p values',min(map(min,ps.values())),sum(p<.05 for z in ps.values() for p in z))
        for name,y in ps.items():print(name,y,round(combine_pvalues(y).pvalue,4))
def consistency():
    lab={};tags=['dm','sd','gw','dw','gm'];hist=Counter();unk=Counter()
    for tag in tags:
        root=D/tag
        for f in sorted(root.glob('raw-*.json')):
            raw=read(f);y=read(f.with_name(f.name.replace('raw','lean')))
            for c,row in zip(raw['cases'],y['labels'],strict=True):
                for a,v in row.items():
                    if v.get('absorbed'):continue
                    if v['status']=='unknown':
                        unk[tag,c['row']['problem_id']]+=1;continue
                    tok=c['fourth']['ends']['S'] if a=='U' else c['ends'][a]
                    ident=hashlib.sha256(json.dumps([tag[0] if tag!='sd' else 'd',c['row']['statement'],tok]).encode()).hexdigest()
                    prior,code=lab.setdefault(ident,(tag,v['status']))
                    if code!=v['status']:print('conflict',ident,prior,tag,code,v['status'])
                    assert code==v['status']
                    if prior!=tag:hist[prior,tag]+=1
    print('cross-ledger repeats',hist,'unique resolved',len(lab),'unresolved',unk)
if __name__=='__main__':
    consistency();summary()
