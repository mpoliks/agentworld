// Ex post storage costs and tariff incidence. No simulated agent sees a new price.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {clear,assess,ballot} from './static.mjs';
const [raw,dest]=process.argv.slice(2);
const states=Array.from({length:192},(_,i)=>JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json')).result);
const lines=['case,reference,carryingCost,addedInventory,welfareChange,winners'];
for(const [a,b] of [['buffer','bare'],['stock','buffer'],['commonStock','splitStock']]){
 for(const cost of [0,.02,.1,.5,1]){
  const delta=states.map(r=>r[a].stock-r[b].stock);
  const x=states.map((r,i)=>r[a].welfare-r[b].welfare-cost*delta[i]);
  const avg=z=>z.reduce((t,y)=>t+y)/z.length;
  lines.push([a,b,cost,avg(delta),avg(x),x.filter(v=>v>1e-8).length].join(','));
 }
}
fs.writeFileSync(dest+'/storage.csv',lines.join('\n')+'\n');
const table=['kit,supplierVotes,customerVotes,unprotectedOutput,protectedOutput,surplusChange'];
for(let k=10;k<=80;k++){
 const c={p:.3,n:5,kit:k/10};
 const a=ballot({...c,mode:'supplier'}),b=ballot({...c,mode:'customer'});
 assert(Math.abs(a.welfare-b.welfare)<1e-8);
 table.push([k/10,a.votes,b.votes,assess(c).output,assess({...c,action:'protect'}).output,a.welfare].join(','));
}
fs.writeFileSync(dest+'/tariffs.csv',table.join('\n')+'\n');
// Restore a single start tool while keeping all secondary lanes operational.
for(const depth of [1,2,4,8]){
 const x=clear({mode:'cascade',n:1,depth},true);
 const y=clear({mode:'cascade',n:1,depth,action:'function'},true);
 assert.equal(y.output-x.output,depth);
 assert.equal(y.trace.filter((r,i)=>r.qty>x.trace[i].qty).length,depth);
}
