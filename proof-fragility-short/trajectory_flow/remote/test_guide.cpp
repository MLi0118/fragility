#include "guide.hpp"
int main(){
  if(std::ifstream("values.tsv").good()) return 2; // Run in a clean scratch directory.
  std::ofstream("values.tsv")<<"0 1 1\n";
  Guide g;g.arm=1;g.fold=0;g.histories=1;g.strength=1;
  g.counts[{1,2,3,0}]=1;
  std::vector<float> v(100,-30);v[0]=v[1]=0;
  std::vector<int> path={1,2,3};
  for(int i=0;i<100;i++) if(g.pick(v.data(),100,path)!=1)return 1;
  g.arm=0;int hits=0;
  for(int i=0;i<1000;i++) hits+=g.pick(v.data(),100,path);
  std::cout<<hits<<" / 1000\n";
  return hits<410||hits>590;
}
