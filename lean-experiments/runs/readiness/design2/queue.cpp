// Sample direct binary calls. Compare a usable scheduling policy and an
// unimplementable lower bound on its required charge. Units are half-draws.
#include <vector>
#include <algorithm>
#include <cstdint>
#include <random>
#include <cmath>
using namespace std;
struct Job { double x,q; int lead; int age=0; };
struct Sim {
    mt19937_64 gen;
    double err;
    int c;
    double uniform(){return (gen()>>11)*0x1.0p-53;}
    bool draw(double x,int price=1){
        c+=price;
        if(err && uniform()<err) throw 1;
        return uniform()<x;
    }
    bool gate(double x,double q,int m){
        int f=draw(x,2); f+=draw(x);
        if(f==0)return m==4 && draw(x) && draw(q,2);
        if(f==2){
            if(m==2)return false;
            if(draw(x) && (m==3 || draw(x)))return false;
            return draw(q,2);
        }
        if(m==4) return (uniform()<.5 || draw(x) || draw(x)) && draw(q,2);
        return draw(q,2) && (uniform()<(m==2?.5:.75) || draw(x));
    }
    void step(Job &a){
        bool f=draw(a.q,2);
        bool s=draw(a.x)&&draw(a.x);
        a.lead+=int(f)-int(s);
    }
};
// output dimensions [replicate,plan,3] = queue, offline necessary charge,
// and serial with fixed K and L. Unresolved flags are permanent.
extern "C" void test(uint64_t seed,int reps,int M,const double* weights,const double* xs,const double* qs,
        int m,int count,const int* ns,const int* ks,int K,int L,int budget,int depth,double error,int* out) {
    Sim sim{mt19937_64(seed),error,0};
    const int fail=2*budget+100;
    vector<double> cdf;
    double t=0;
    for(int i=0;i<M;i++)cdf.push_back(t+=weights[i]);
    cdf.back()=1.;
    vector<Job> flags,jobs;
    vector<int> gatecost,which,times;
    int N=ns[count-1];
    for(int rep=0;rep<reps;rep++){
        flags.clear();gatecost.clear();which.clear();
        int total=0;
        for(int i=0;i<N;i++){
            int j=lower_bound(cdf.begin(),cdf.end(),sim.uniform())-cdf.begin();
            double x=xs[j],q=qs[j];
            sim.c=0;
            try { if(sim.gate(x,q,m))flags.push_back({x,q,1}); }
            catch(int){flags.push_back({x,q,-1});}
            total+=sim.c;gatecost.push_back(total);which.push_back(flags.size());
        }
        times.clear();
        for(auto a:flags){
            // Conditional on a future return swap + and - probabilities if
            // up-drift. Instead sample only steps from paths that will return.
            if(a.lead<0){times.push_back(fail);continue;}
            double p=a.q*(1-a.x*a.x),d=(1-a.q)*a.x*a.x;
            if(p>d && sim.uniform()*p>=d){times.push_back(fail);continue;}
            sim.c=0;
            try{
                while(a.lead && sim.c<=2*budget){
                    if(p<=d)sim.step(a);
                    else {
                        // The Doob transform swaps the failure probabilities
                        // of independent fresh and paired endings. Restore
                        // the cost law given their combined ending verdict.
                        bool f=sim.draw(a.x*a.x,2);
                        bool s=sim.draw(a.q);
                        if(s || sim.uniform()<a.x/(1+a.x))sim.draw(0);
                        a.lead+=int(f)-int(s);
                    }
                }
                times.push_back(a.lead?fail:sim.c);
            }catch(int){times.push_back(fail);}
        }
        for(int j=0;j<count;j++){
            int n=ns[j],k=ks[j],F=which[n-1],need=F-k,C=gatecost[n-1];
            // Lower bound on every successful schedule with this gate order
            // and a fixed n-k target. Even a clairvoyant needs this much.
            vector<int> v(times.begin(),times.begin()+F);
            sort(v.begin(),v.end());
            int lower=gatecost[n-k-1];
            for(int i=0;i<need;i++)lower+=v[i];
            jobs.assign(flags.begin(),flags.begin()+F);
            sim.c=C;
            int todo=need;
            while(todo>0 && sim.c<=2*budget){
                int best=-1;
                for(int i=0;i<F;i++)if(jobs[i].lead>0 && (best<0 || jobs[i].lead<jobs[best].lead)){
                    best=i;if(jobs[i].lead==1)break;
                }
                if(best<0)break;
                try{
                    sim.step(jobs[best]);
                    if(!jobs[best].lead)todo--; else if(++jobs[best].age>=depth)jobs[best].lead=-1;
                }catch(int){jobs[best].lead=-1;}
            }
            *out++=todo>0 || sim.c>2*budget?fail:sim.c;
            *out++=lower;
            int serial=fail;
            if(K){
                int clean=0,bad=0;
                sim.c=0;
                for(int i=0;i<n;i++){
                    sim.c+=gatecost[i]-(i?gatecost[i-1]:0);
                    if(sim.c>2*budget)break;
                    if(which[i]>(i?which[i-1]:0)){
                        Job a=flags[which[i]-1];
                        try{
                            for(int s=0;s<L && a.lead>0 && a.lead<K && sim.c<=2*budget;s++)sim.step(a);
                        }catch(int){a.lead=-1;}
                        if(sim.c>2*budget)break;
                        if(a.lead){if(++bad>k)break;continue;}
                    }
                    if(++clean>=n-k){serial=sim.c;break;}
                }
            }
            *out++=serial;
        }
    }
}
