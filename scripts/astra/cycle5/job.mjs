import fs from 'node:fs';
import assert from 'node:assert/strict';
import {engine} from './stream.mjs';
import {pathToFileURL} from 'node:url';
const ids=n=>Array.from({length:n},(_,i)=>i);
const sum=x=>x.reduce((a,b)=>a+b,0),mean=x=>sum(x)/x.length;
const sd=x=>Math.sqrt(mean(x.map(v=>(v-mean(x))**2)));
const six=ids(6),blank=()=>six.map(()=>0);
const ranks=a=>a.map(v=>sum(a.map(w=>+(w<v)+.5*+(v===w))));
const concentration=a=>sum(a.map(v=>(v/sum(a))**2));
const times=new Set([1,20,80,100,101,120,160,250,500,1000,2000,5000,10000,50000,100000]);
export function simulate(cfg){
 const {seed,T,n=8,mode,arms=['never','remove','retain','random','rewire'],record}=cfg;
 assert(T>=250&&T<=100000&&n<=512);
 const m=engine(n),p=m.solve({belief:0}),draw=m.tape(seed),alternate=m.tape(seed+300000);
 const learn=['learn','both'].includes(mode),decay=['decay','both'].includes(mode),pair=mode==='pair';
 assert(learn||decay||pair||mode==='null');
 let t0=-1,f;
 const tape=t=>{if(t!==t0){f=draw(t);t0=t}return f};
 function path(name,target){
  const S=blank().map(()=>+(mode==='decay')),K=ids(n).map(blank),cash=blank();
  let installation=0,baseRanks,snapshot,initial;
  const settings={T,rank(i,a){
   if(!cfg.blind&&mode!=='null')a.sort((x,y)=>(S[y]+K[i][y])-(S[x]+K[i][x]));
  },reset(t,links){
   installation=0;
   if((t===101&&['random','rewire'].includes(name))||
       (name==='rotate'&&t>=201&&(t-201)%100===0)){
    const next=name==='rewire'?target:alternate(t).order.map(o=>o.slice(0,2));
    links.forEach((old,i)=>{
     installation+=5*next[i].filter(j=>!old.includes(j)).length;
     links[i]=[...next[i]];
    });
   }
  }};
  const generator=m.networkRun(settings,tape,p,['random','rewire'].includes(name)?'never':
   name==='rotate'?'remove':name);
  const windows={early:{},late:{}},snapshots=[];
  let total=0,totalCost=0,totalSetup=0;
  function step(t,trace){
   const frame=generator.next().value;
   const uses=blank(),costs=blank();
   let savings=0,w=0,nominal=0,ready=0,links=0,units=0,setup=installation;
   for(const [i,r] of frame.rows.entries()){
    w+=r.w;nominal+=r.paid;ready+=r.ready;links+=r.end.length;setup+=r.setup;
    const j=r.seller;
    if(j!==null){
     units++;uses[j]++;savings+=S[j]+K[i][j];
     if(pair){
      const inc=cfg.linear?Math.min(.04,1-K[i][j]):.04*(1-K[i][j]);
      K[i][j]+=inc;costs[j]+=.5*inc;
     }
    }
    if(pair&&cfg.forget)for(const h of six)if(h!==j)K[i][h]*=.995;
   }
   for(const j of six){
    if(learn&&uses[j]){
     const inc=cfg.linear?Math.min(1-S[j],.02*uses[j]):(1-S[j])*(1-.98**uses[j]);
     S[j]+=inc;costs[j]+=.5*inc;
    }
    if(decay&&!uses[j]){
     if(cfg.preserve)costs[j]+=.005*S[j];
     else S[j]=cfg.linear?Math.max(0,S[j]-.005):.995*S[j];
    }
    cash[j]+=2*uses[j]-costs[j];
   }
   const cost=sum(costs);
   w=(w+savings-cost-installation)/n;
   total+=w;totalCost+=cost/n;totalSetup+=setup/n;
   if(t===100)baseRanks=ranks(cash);
   if(t===160)snapshot=frame.rows.map(r=>r.end);
   if(t===101)initial=frame.rows.map(r=>r.start);
   if(trace)trace[name]={frame,S:[...S],K,cash,costs,installation,savings,w};
   if(!(t>=101&&t<=120||t>T-100||times.has(t)||t===T))return;
   let D=0,bestGap=0,knowledge=0;
   const capacity=blank();
   for(const row of K){
    let best=-1,second=-1;
    for(const j of six){
     const score=S[j]+row[j];
     knowledge+=row[j];capacity[j]+=1/(4-score);
     if(score>best){second=best;best=score}else second=Math.max(second,score);
     for(let k=0;k<j;k++)D+=Math.abs(score-S[k]-row[k]);
    }
    bestGap+=best-second;
   }
   const metrics={D:D/(15*n),bestGap:bestGap/n,skill:mean(S),skillSD:sd(S),
    knowledge:knowledge/(6*n),efficiencyHHI:concentration(capacity),
    receiptSD:sd(cash.map(v=>v/t)),mobility:baseRanks?mean(ranks(cash).map((v,j)=>Math.abs(v-baseRanks[j]))):0,
    w,units:units/n,nominal:nominal/n,ready:ready/n,links:links/n,cost:cost/n,setup:setup/n};
   if(times.has(t)||t===T)snapshots.push({t,...metrics,S:[...S],cash:[...cash],K:pair?K.map(row=>[...row]):undefined});
   for(const [key,yes,len] of [['early',t>=101&&t<=120,20],['late',t>T-100,100]])
    if(yes)for(const [k,v] of Object.entries(metrics))windows[key][k]=(windows[key][k]||0)+v/len;
  }
  return {name,step,get snapshot(){return snapshot},result:()=>({name,windows,snapshots,total,totalCost,totalSetup,initial,snapshot})};
 }
 let target;
 if(arms.includes('rewire')){
  const pilot=path('remove');
  for(let t=1;t<=160;t++)pilot.step(t);
  target=pilot.snapshot;assert(target.every(x=>x.length===2));
 }
 t0=-1;
 const states=arms.map(a=>path(a,target));
 for(let t=1;t<=T;t++){
  const trace=record?{}:null;
  for(const a of states)a.step(t,trace);
  if(record)fs.appendFileSync(record,JSON.stringify(trace)+'\n');
  if(t%5000===0)console.error('turn',t);
 }
 const rows=states.map(a=>a.result());
 if(target){
  assert.deepEqual(rows.find(r=>r.name==='remove').snapshot,target);
  assert.deepEqual(rows.find(r=>r.name==='rewire').snapshot,target);
 }
 return {rows,record,MiB:process.resourceUsage().maxRSS/1024};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url)
 console.log(JSON.stringify(simulate(JSON.parse(process.argv[2]))));
