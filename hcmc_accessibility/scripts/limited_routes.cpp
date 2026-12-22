// Exact truncated shortest-path coverage from candidate graph nodes.
// Binary arrays written by build_candidate_matrix.py. No external libraries.
#include <vector>
#include <queue>
#include <fstream>
#include <iostream>
#include <limits>
#include <cstdint>
#include <cmath>
#include <functional>
#include <string>
#include <chrono>
template<class T> std::vector<T> load(const std::string& path) {
 std::ifstream f(path,std::ios::binary|std::ios::ate);
 if(!f) throw std::runtime_error(path);
 size_t n=f.tellg()/sizeof(T); f.seekg(0);
 std::vector<T> a(n); f.read(reinterpret_cast<char*>(a.data()),n*sizeof(T));
 if(!f) throw std::runtime_error("read error "+path); return a;
}
struct Record {int32_t candidate, demand; float dist;};
static_assert(sizeof(Record)==12);
int main(int argc,char**argv){
 if(argc!=3) return 2;
 std::string dir=argv[1];double cutoff=std::stod(argv[2]);
 auto ip=load<int32_t>(dir+"/indptr.bin"), idx=load<int32_t>(dir+"/indices.bin");
 auto w=load<double>(dir+"/weights.bin");
 auto dp=load<int32_t>(dir+"/demand_ptr.bin"),di=load<int32_t>(dir+"/demand_id.bin");
 auto dc=load<double>(dir+"/demand_cost.bin");
 auto ca=load<int32_t>(dir+"/candidates.bin");
 auto pop=load<double>(dir+"/population.bin");
 size_t n=ip.size()-1; std::vector<double> dist(n),best(pop.size());
 std::vector<int32_t> seen(n,-1),ds(pop.size(),-1),touched;
 std::ofstream out(dir+"/coverage.bin",std::ios::binary);
 if(!out) throw std::runtime_error("output");
 using Item=std::pair<double,int32_t>;
 size_t count=0;
 for(int32_t c=0;c<(int32_t)ca.size();c++){
  std::priority_queue<Item,std::vector<Item>,std::greater<Item>> q;
  int32_t start=ca[c];seen[start]=c;dist[start]=0;q.push({0,start});touched.clear();
  while(!q.empty()){
   auto [d,u]=q.top();q.pop();if(d>dist[u])continue;
   for(int32_t j=dp[u];j<dp[u+1];j++){
    double dd=d+dc[j];int32_t i=di[j];if(dd>cutoff)continue;
    if(ds[i]!=c){ds[i]=c;best[i]=dd;touched.push_back(i);}
    else if(dd<best[i])best[i]=dd;
   }
   for(int32_t j=ip[u];j<ip[u+1];j++){
    int32_t v=idx[j];double nd=d+w[j];
    if(nd<=cutoff&&(seen[v]!=c||nd<dist[v])){seen[v]=c;dist[v]=nd;q.push({nd,v});}
   }
  }
  for(int32_t i:touched){Record rec{c,i,(float)best[i]};out.write(reinterpret_cast<char*>(&rec),sizeof(rec));}
  count+=touched.size();
  if((c+1)%2000==0)std::cerr<<c+1<<"/"<<ca.size()<<" candidates; records "<<count<<"\n";
 }
 if(!out)throw std::runtime_error("write error");
 std::cerr<<"complete "<<ca.size()<<" candidates "<<count<<" records\n";
}
