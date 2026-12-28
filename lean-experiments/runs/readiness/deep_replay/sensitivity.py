from bracket import *
def planning(m):
    x=read(D/f'{m}-summary.json')
    n=x['n']
    fr=list(csv.DictReader(open(D/f'{m}-flags.csv')))
    assert all(int(row['unknowns'])==0 for row in fr)
    sv=np.array([float(row['survival16']) for row in fr])
    prob=np.ones(1)
    for a in sv:prob=np.convolve(prob,[a,1-a])
    N,j=(544,14) if m=='goedel' else (663,18)
    retained=x['retained']
    hcrit=brentq(lambda h:binom.cdf(j,N,h)-.8,0,1)
    result=dict(model=m,n=n,N=N,j=j,hcrit=hcrit,
        observed_cleared=17-retained,expected_cleared=float(sum(1-sv)),
        perm_tail=float(prob[17-retained:].sum()),nominal_required=1-hcrit/(2*17/(1.5*n)),
        nominal_required_resolved=1-hcrit/(2*len(fr)/(1.5*n)))
    for k,v in dict(raw=x['proxy'],smooth=x['smoothed'],ignore_old_unknown=(sum(sv)/(1.5*n))).items():
        result['reference_'+k]=float(binom.cdf(j,N,2*v))
    # Illustrative upper endpoint obtained by inverting the product diagnostic at fixed relative tilt.
    refs=np.r_[sv,np.ones(17-len(fr))]
    def upper(g):
        p=1.5*g
        other=(1-p/2)/(1-p)
        return (n-17)*np.log(other)+np.log(other*(1-refs)+.5*refs).sum()-np.log(20)
    result['exploratory_upper']=brentq(upper,0,.5)
    print(result)
    return result
if __name__=='__main__':
    rows=[planning(m) for m in sys.argv[1:]]
    save(D/'sensitivity.csv',rows)
    for g in [.005,.01,.0125,.015,.0175,.019,.02]:
        print(g,*[binom.cdf(r['j'],r['N'],2*g) for r in rows])
