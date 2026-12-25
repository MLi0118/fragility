from search import *
def checkfresh():
    jobs=read(D/'plan.json')
    first={r['pid']:r for r in pilot()}
    assert len(first)==10 and len(jobs)==40
    tok=Tokenizer.from_file(str(Path(read(R/'cpu/manifest.json')['model'])/'tokenizer.json'))
    f=D/'fresh';f.mkdir(exist_ok=True)
    with Pool() as pool:
        for i,j in enumerate(jobs):
            path=D/'raw'/f'{i}.json'
            if not path.exists():continue
            if (f/path.name).exists():continue
            d=read(path);r=first[j['pid']]
            assert j['prompt']==dict(prompts(r))[j['arm']]
            assert d['raw']==tok.decode(d['tokens'],skip_special_tokens=False)
            parsed=parse(d,'  ')
            if parsed['status']=='parsed':
                v=verify(pool,r['statement'],parsed['body'])
            else:v=dict(ok=False,seconds=0)
            write(f/path.name,dict(statement=r['statement'],body=parsed.get('body'),parsed=parsed['status'],**v))
            print(i,j['arm'],v['ok'],parsed['status'],flush=True)
if __name__=='__main__':checkfresh()
