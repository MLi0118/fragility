"""Profile extrapolation based on required calls, never reusing diagnostic work."""
from report import *
def main():
    costs=[]
    for m in ('goedel','deepseek'):
        blocks=[read(HERE/f'{m}-{i}-live.json') for i in (0,12)]
        cases=sum([x['cases'] for x in blocks],[])
        q=[v for c in cases for v in c['outcomes'].values() if not v.get('absorbed')]
        times=[b for b in blocks[-1]['timings'] if b['label'].startswith('audit')]
        prefill=sum(b['prefill_seconds'] for b in times)
        decode=sum(b['decode_seconds'] for b in times)
        verify=sum(v['first']['seconds'] for v in q)
        repeat=sum(v['second']['seconds'] for v in q if v['status']=='solved')
        # Includes initial worker warm-ups. Excludes model load and counterfactual work.
        total=prefill+decode+verify+repeat
        stats=dict(model=m,n=len(cases),prefill_s=prefill,decode_s=decode,verify_s=verify,
               success_recheck_s=repeat,extrapolate_hours_805=total/24*805/3600,
               live_checks=len(q),rechecks=sum(v['status']=='solved' for v in q),
               batches=len(times),positions_sent=sum(b['steps']*12 for b in times),
               allocated_half_units=sum(c['cost'] for c in cases),generated=sum(b['generated'] for b in times))
        assert stats['generated']==sum(len(t['tokens']) for c in cases for segments in c['streams'].values() for t in segments)
        costs.append(stats)
        print(stats)
    save('costs.csv',costs)
if __name__=='__main__':main()
