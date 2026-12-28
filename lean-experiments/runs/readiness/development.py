"""Only bounded development trials. Full diagnostic calls after the live decision."""
from live import *
import gc
def run(m):
    plan=read(HERE/'dev.json')
    assert len(plan['rows'])==24
    dec=Decoder(m)
    cases=[make_trial(dec.cpu,plan['seed'],m,i,row) for i,row in enumerate(plan['rows'])]
    print('loaded',m,flush=True)
    with Judge(m) as judge:
        for i in range(0,len(cases),SLOTS):
            group=cases[i:i+SLOTS]
            audit(dec,judge,group,True)
            print('live',m,i,[c['route'] for c in group],flush=True)
            save_atomic(HERE/f'{m}-{i}-live.json',dict(cases=group,timings=dec.timings))
            items=[(c,a) for c in group for a in 'BSTE' if a not in c['ends']]
            generate(dec,items,'counterfactual')
            judge_items(judge,items,True)
            save_atomic(HERE/f'{m}-{i}-full.json',dict(cases=group,timings=dec.timings))
            print('full',m,i,flush=True)
    # Repack all required calls across original batches. Include same-seed
    # and changed-seed paths under different neighboring inputs and occupancy.
    results=[]
    for t in ENDS:
        group=[]
        for c in cases:
            for arm in c['route']:
                for z in c['streams'][arm]:
                    if z['start']==t:group.append((c,arm,z))
        group=group[1::2]+group[::2]
        for offset in range(0,len(group),SLOTS-1):
            units=group[offset:offset+SLOTS-1]
            jobs=[(c['prompt']+c['ends'][arm][:t],z['seed']) for c,arm,z in units]
            copies=dec.segment(jobs,t,'replay')
            for (c,arm,z),v in zip(units,copies,strict=True):
                results.append(dict(index=c['index'],role=arm,start=t,n=len(z['tokens']),slot=z['slot'],new_slot=v['slot'],
                 same_input=z['input_hash']==v['input_hash'],same_tokens=z['tokens']==v['tokens'],same_scores=z['trace']==v['trace']))
        print('replay',m,t,len(group),flush=True)
    save_atomic(HERE/f'{m}-replay.json',dict(results=results,timings=dec.timings))
if __name__=='__main__':
    for m in ('deepseek','goedel'):
        run(m)
        gc.collect()
        torch.cuda.empty_cache()
