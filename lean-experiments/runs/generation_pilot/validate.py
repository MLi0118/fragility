from score import *
from search import groups
from replicate import collect_arm,drop
def run():
    checked=0
    for stage in ['phase3c','phase4']:
        base=R/stage
        manifest=read(base/'artifacts.json')
        for k,v in manifest.get('hashes',manifest).items():
            file=ROOT/k
            if file.suffix!='.json' or not file.is_relative_to(base):continue
            assert hashlib.sha256(file.read_bytes()).hexdigest()==v,file
            checked+=1
    print('Matched archive digests',checked)
    assert (hashlib.file_digest((ROOT/'runtime/goedel-q8.gguf').open('rb'),'sha256').hexdigest()==read(R/'phase4/goedel/initial.json')['sha'])
    print('Matched generation weights')
    info=load(['reclaim','replica'],lambda x:x.get('t'))
    for i in [0,1]:
        for m,t,r in collect_arm(i):
            assert sha(r['statement']+'\n'+drop(r))==info[m,r['pid'],i]['drop_key']
    print('Validated identical drop-last generator on A and B')
    paths=sorted((D/'search').glob('*.json'))
    expected=set(x['key'] for name in ['search','exit','reclaim','claims','replica','concise'] for x in read(D/(name+'_plan.json')))
    assert expected==set(p.stem for p in paths)
    for f in paths:
        x=read(f);assert sha(x['statement']+'\n'+x['body'])==f.stem
    for folder in ['search','fresh']:
        if folder=='fresh':paths=sorted((D/'fresh').glob('*.json'));assert len(paths)==40
        ok=0
        for f in paths:
            x=read(f)
            if not x['ok']:continue
            other=read(D/'audited'/(folder+'_'+f.name))
            assert other['ok'] and other['audit']==x['audit']
            ok+=1
        print(folder,len(paths),'unique checks,',ok,'passing and separately audited')
    assert len(read(D/'plan.json'))==40
    for j in read(D/'plan.json'):
        assert j['arm'] in ['restart','repair','change','lemma']
    print('All checks passed')
if __name__=='__main__':run()
