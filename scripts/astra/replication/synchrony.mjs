// Exact expectations on the existing C5C screen. No sampled switch decisions.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {join} from 'node:path';
import {ids,sum} from '../cycle5c/market.mjs';
import {fork,makeCase,settle} from './delivery.mjs';

const buyers=ids(8), probabilities=[0,.25,.5,.75,1];
const fields=['R','D','cost','full',...buyers.map(i=>'d'+i)];
function vector(r){
  return [r.R/8,r.D/8,r.cost/8,Number(r.D===8),...r.people.map(x=>Number(x.delivery!==null))];
}
function mix(outcomes,weights){
  assert.equal(sum(weights),1);
  return fields.map((_,j)=>sum(outcomes.map((v,k)=>v[j]*weights[k])));
}
// Independent verification via the distribution of higher-priority claims.
// For each supplier, keep probabilities only below its capacity.
function priorityCheck(w,a,b,p){
  const load=w.cap.map(c=>ids(c).map(i=>Number(i===0)));
  const delivery=buyers.map(()=>0);
  let reservations=0;
  for(const i of w.order){
    for(const j of new Set([a[i],b[i]])){
      if(j===null)continue;
      const prob=(a[i]===j?1-p:0)+(b[i]===j?p:0);
      const accepted=prob*sum(load[j]);
      reservations+=accepted;
      const {T}=w.edges[i].find(e=>e.j===j);
      if(w.calendar[j].slice(T).some(Boolean))delivery[i]+=accepted;
      load[j]=load[j].map((v,k)=>(1-prob)*v+prob*(load[j][k-1]??0));
    }
  }
  return [reservations/8,sum(delivery)/8,...delivery];
}
function compare(w){
  const paths=fork(w);
  const a=paths.private.initial,b=paths.disclosure.people.map(x=>x.action);
  const movers=buyers.filter(i=>a[i]!==b[i]);
  const m=movers.length;
  const subsets=ids(1<<m);
  const sizes=subsets.map(k=>movers.filter((_,h)=>k>>h&1).length);
  const outcomes=subsets.map(k=>{
    const actions=[...a];
    movers.forEach((i,h)=>{if(k>>h&1)actions[i]=b[i]});
    return vector(settle(w,actions));
  });
  const never=outcomes[0],always=outcomes.at(-1),board=vector(paths.board);
  assert.deepEqual(never,vector(paths.private));
  assert.deepEqual(always,vector(paths.disclosure));
  return probabilities.map(p=>{
    const weights=sizes.map(s=>p**s*(1-p)**(m-s));
    movers.forEach((_,h)=>assert.equal(sum(weights.filter((v,k)=>k>>h&1)),p));
    const shared=mix([never,always],[1-p,p]),independent=mix(outcomes,weights);
    assert.deepEqual(priorityCheck(w,a,b,p),[...independent.slice(0,2),...independent.slice(4)]);
    assert(shared[0]<=independent[0]);
    if(m<2||p===0||p===1)assert.deepEqual(shared,independent);
    const delta=shared.map((v,j)=>v-independent[j]);
    assert.equal(sum(delta.slice(4))/8,delta[1]);
    return {p,m,shared,independent,delta,never,always,board};
  });
}

// Two mobile buyers leave A for empty B. At A only the third claimant
// misses the service window. The fourth enters only if both movers leave.
const rows=[[0,1],[0,1],[0],[0],[2],[3],[4],[5]].map((list,i)=>({i,money:1,
  choices:list.map(j=>({j,T:i===2?12:0,R:0,tech:true,afford:true,principal:false}))}));
const example=makeCase(rows,1,0,2,1);
const reversal=compare({...example,order:buyers,calendar:ids(6).map(()=>ids(13).map(t=>t===0))});
assert.deepEqual(reversal[2].delta.slice(0,2),[0,1/32]);
assert.equal(compare(example)[2].delta[1],0);
const fan=rows.map((r,i)=>i===2?{...r,choices:rows[0].choices}:r);
assert(compare(makeCase(fan,1,0,2,1))[2].delta[0]<0);
if(process.argv[2]==='--test'){
  console.log('Exact switch, no-effect and delivery reversal checks passed');
  process.exit(0);
}
const configs=JSON.parse(readFileSync('scripts/astra/cycle5c/fresh.json'));
assert.equal(configs.length,320);
for(const [k,cfg] of configs.entries()){
  const {seed}=cfg;
  assert.equal(seed,101001+k);
  const archive=process.argv[2];
  const job=archive?JSON.parse(readFileSync(join(archive,String(k).padStart(5,'0')+'.json'))):
    JSON.parse(execFileSync(process.execPath,['scripts/astra/cycle5b/screen/job.mjs',
      JSON.stringify({...cfg,menu:cfg.menu.slice(0,2)})],{encoding:'utf8'}));
  if(archive)assert.equal(job.config.seed,seed);
  for(const mode of ['fixed','rotate']){
    const {probes}=job.result.find(x=>x.c.name===mode);
    assert.equal(probes.length,40);
    for(const c of [2,3])for(const q of [.65,.1]){
      const group=ids(5).map(t=>compare(makeCase(probes.slice(t*8,t*8+8),seed,t,c,q)));
      for(const h of [1,2,3]){
        const cases=group.map(g=>g[h]);
        const row={seed,mode,c,q,p:cases[0].p,multi:cases.filter(x=>x.m>=2).length};
        for(const arm of ['shared','independent','never','always','board','delta']){
          const n=arm==='delta'?fields.length:4;
          for(const j of ids(n))row[arm+fields[j]]=sum(cases.map(x=>x[arm][j]))/5;
        }
        console.log(JSON.stringify(row));
      }
    }
  }
}
