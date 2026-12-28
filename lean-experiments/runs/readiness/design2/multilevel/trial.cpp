// Fixed N gates, then coarse survivors. Each column replays a random fraction
// of the survivors, with a shared potential tape across prefixes of the list.
#include <vector>
#include <algorithm>
#include <random>
#include <cstdint>
using namespace std;
struct Job {double x,q; int lead=1; bool bad=false; int age=0;};
struct Random {
    mt19937_64 g; double error;
    int price;
    double u(){return (g()>>11)*0x1.0p-53;}
    bool call(double fail,int half=1){
        price+=half;
        if(error && u()<error)throw 1;
        return u()<fail;
    }
    bool gate(double x,double q){
        bool a=call(x,2),b=call(x);
        bool accept;
        if(a!=b)accept=(u()<.5 || call(x) || call(x));
        else if(a)accept=(!call(x) || !call(x));
        else accept=call(x);
        return accept && call(q,2);
    }
    void step(Job &j){
        int f=call(j.q,2);
        int s=call(j.x)&&call(j.x);
        j.lead+=f-s;
    }
};
extern "C" void simulate(uint64_t seed,int reps,int W,double *w,double *x,double *q,
    int N,int B,int K,int L,int levels,int *cuts,int maxdepth,double error,int *out){
    Random r{mt19937_64(seed),error,0};
    vector<double> cdf(W);
    double acc=0;
    for(int i=0;i<W;i++)cdf[i]=(acc+=w[i]);
    cdf.back()=1;
    vector<Job> jobs;
    vector<int> cash(levels),released(levels);
    for(int rep=0;rep<reps;rep++){
        r.price=0;jobs.clear();
        int unknown=0;
        for(int i=0;i<N && r.price<=2*B;i++){
            int idx=lower_bound(cdf.begin(),cdf.end(),r.u())-cdf.begin();
            Job a{x[idx],q[idx]};
            try{
                if(!r.gate(a.x,a.q))continue;
                for(int h=0;h<L && a.lead && a.lead<K && r.price<=2*B;h++)r.step(a);
            }catch(int){a.bad=true;unknown++;}
            if(a.lead)jobs.push_back(a);
        }
        int size=jobs.size();
        *out++=size;*out++=unknown;*out++=r.price;
        fill(cash.begin(),cash.end(),r.price);fill(released.begin(),released.end(),0);
        // Each budget sees the same ordering as scanning the jobs repeatedly
        // in order, incrementing the allowed high-water mark at each scan.
        bool remain=true;
        for(int h=1;remain;h++){
            remain=false;
            for(int i=0;i<size;i++){
                Job &a=jobs[i];
                if(!a.lead || a.bad)continue;
                int start=lower_bound(cuts,cuts+levels,1000*(i+1)/size + (1000*(i+1)%size!=0))-cuts;
                int avail=0;
                for(int k=start;k<levels;k++)avail=max(avail,2*B-cash[k]+1);
                if(!avail)continue;
                remain=true;
                if(a.lead>h)continue;
                int &age=a.age;
                r.price=0;
                try{
                    while(a.lead>0 && a.lead<=h && r.price<avail && age<maxdepth){
                        r.step(a);age++;
                    }
                }catch(int){a.bad=true;}
                if(age>=maxdepth && a.lead)a.bad=true;
                for(int k=start;k<levels;k++){
                    cash[k]+=r.price;
                    if(cash[k]<=2*B && a.lead==0)released[k]++;
                }
            }
        }
        for(int k=0;k<levels;k++)*out++=released[k];
    }
}
// Independent multilevel cohorts: binary base, then nonnegative credits.
// For antithetic, divide two equal halves and randomize the positive-part base.
extern "C" void cohort(uint64_t seed,int reps,int W,double *w,double *x,double *q,
    int kind,int baseK,int L,int fineK,int T,int *cost,double *obs){
    Random r{mt19937_64(seed),0.,0};
    vector<double> cdf(W);
    double acc=0;
    for(int i=0;i<W;i++)cdf[i]=(acc+=w[i]);
    cdf.back()=1;
    for(int i=0;i<reps;i++){
        int id=lower_bound(cdf.begin(),cdf.end(),r.u())-cdf.begin();
        Job a{x[id],q[id]};
        r.price=0;
        obs[i]=0;
        if(kind==0){
            if(r.gate(a.x,a.q)){
                int z=0;
                while(z<L && a.lead && a.lead<baseK){r.step(a);++z;}
                if(!fineK) obs[i]=a.lead>0;
                else if(a.lead){
                    while(z<T && a.lead && a.lead<fineK){r.step(a);++z;}
                    obs[i]=(a.lead==0);
                }
            }
        }else if(r.call(a.x,2)){
            a.lead=0;
            for(int j=0;j<baseK;j++)r.step(a);
            int first=a.lead;
            if(!fineK)obs[i]=(r.u()*baseK<first);
            else {
                for(int j=0;j<baseK;j++)r.step(a);
                obs[i]=double(max(0,first)+max(0,a.lead-first)-max(0,a.lead))/(2*baseK);
            }
        }
        cost[i]=r.price;
    }
}
