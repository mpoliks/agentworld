// Ex post minimum over five dates and a causal, funded guarantee at each date.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {allocate,menus,bound,ids,sum} from './market.mjs';
const [root,n,dest]=process.argv.slice(2);
const lines=['seed,arm,eligible,ceiling,ordinary,priority,slotsPerDate,billPerBuyer,protectedLoss,ordinaryLoss'];
for(let h=0;h<Number(n);h++){
 const job=JSON.parse(fs.readFileSync(root+'/'+String(h).padStart(5,'0')+'.json'));
 const {seed}=job.config;
 for(const arm of job.result.filter(a=>['fixed','rotate'].includes(a.c.name))){
  const cap=Array(6).fill(2),plain=ids(8).fill(0),priority=ids(8).fill(0),options=ids(8).map(()=>[]);
  let total=0,bill=0,loss=0,baseline=0;
  for(const t of ids(5)){
   const r=arm.probes.slice(8*t,8*t+8),g=menus(r);
   const a=allocate(r,g,cap,'optimal',seed,t);
   const b=allocate(r,g,cap,'minimum',seed,t,priority);
   const expanded=cap.slice();
   let extraOps=0;
   g.forEach((m,i)=>{
    options[i].push(...m.map(e=>6*t+e.j));
    plain[i]+=+!!a.picks[i];priority[i]+=+!!b.picks[i];
    if(!a.picks[i]&&m.length){expanded[m[0].j]++;extraOps++}
   });
   const funded=allocate(r,g,expanded,'optimal',seed,t);
   const delta=sum(expanded)-12;
   assert.equal(funded.count,g.filter(m=>m.length).length);
   assert.equal(delta,funded.count-bound(g,cap).maximum);
   total+=delta;
   const cost=funded.cost+a.cost+24*delta+.002*extraOps;
   bill+=cost;
   const missing=o=>sum(o.picks.map(e=>e?e.R+10*Math.max(0,e.T-1):120));
   loss+=cost+missing(funded);baseline+=a.cost+missing(a);
  }
  // Exact buyer-subset Hall bound for at least one reservation per history.
  let ceiling=8;
  for(let mask=1;mask<256;mask++){
   const group=ids(8).filter(i=>mask>>i&1);
   ceiling=Math.min(ceiling,8-group.length+2*new Set(group.flatMap(i=>options[i])).size);
  }
  const count=x=>x.filter(Boolean).length;
  assert(count(priority)<=ceiling&&count(plain)<=ceiling);
  lines.push([seed,arm.c.name,options.filter(m=>m.length).length,ceiling,count(plain),count(priority),total/5,bill/40,loss/40,baseline/40].join(','));
 }
}
fs.writeFileSync(dest,lines.join('\n')+'\n');
