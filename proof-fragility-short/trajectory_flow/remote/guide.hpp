// Pseudocode for one token:
// 1. Retain the same nucleus of likely tokens for every intervention.
// 2. Count failed completions that continued this context with each token.
// 3. Tilt the probabilities or keep the least repeated choices.
// 4. Draw once with the trial seed. A zero score leaves the base unchanged.
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <map>
#include <set>
#include <random>
#include <vector>
#include <fstream>
struct Guide {
    int arm,fold,fence;
    double strength;
    std::mt19937 rng;
    std::map<std::array<int,4>,int> counts;
    int histories;
    void read(unsigned seed){
        rng.seed(seed);
        std::cin>>arm>>fold>>fence>>strength>>histories;
        for(int i=0;i<histories;i++){
            int n; std::cin>>n; std::vector<int> x(n);
            for(auto &t:x) std::cin>>t;
            std::set<std::array<int,4>> unique;
            for(int j=3;j<n;j++) unique.insert({x[j-3],x[j-2],x[j-1],x[j]});
            for(auto &gram:unique) ++counts[gram];
        }
        if(!std::cin) throw std::runtime_error("invalid history");
    }
    int pick(const float *logits,int n,const std::vector<int>& out){
        static const auto values=[](){
            std::map<std::pair<int,int>,double> v;
            std::ifstream in("values.tsv");
            int k,t; double s;
            while(in>>k>>t>>s) v[{k,t}]=s;
            if(v.empty()) throw std::runtime_error("missing token values");
            return v;
        }();
        std::vector<int> ids;
        float low=-INFINITY;
        auto worse=[&](int a,int b){return logits[a]>logits[b];};
        for(int i=0;i<n;i++) if(logits[i]>low){
            if(ids.size()==64){std::pop_heap(ids.begin(),ids.end(),worse);ids.pop_back();}
            ids.push_back(i); std::push_heap(ids.begin(),ids.end(),worse);
            if(ids.size()==64) low=logits[ids.front()];
        }
        std::sort(ids.begin(),ids.end(),worse);
        double sum=0,cur=0;
        for(int t:ids)sum+=exp(logits[t]-logits[ids.front()]);
        int m=0;
        for(int t:ids){++m;cur+=exp(logits[t]-logits[ids.front()]);if(cur>=.95*sum)break;}
        int z=out.size(),mn=histories;
        std::vector<int> repeated(m);
        std::vector<double> weights(m);
        for(int i=0;i<m;i++){
            if(z>=3){
                auto p=counts.find({out[z-3],out[z-2],out[z-1],ids[i]});
                if(p!=counts.end()) repeated[i]=p->second;
            }
            mn=std::min(mn,repeated[i]);
        }
        for(int i=0;i<m;i++){
            auto v=values.find({fold,ids[i]});
            double value=v==values.end()?0:v->second;
            double repel=-double(repeated[i])/histories;
            double s=arm==2?repel:arm==3?value:arm==4?(value+repel)/2:0;
            double logp=(logits[ids[i]]-logits[ids.front()])/(arm==5?1.4:1.);
            weights[i]=(arm==1&&repeated[i]>mn)?0:exp(logp+strength*s);
        }
        return ids[std::discrete_distribution<int>(weights.begin(),weights.end())(rng)];
    }
};
