import fs from 'node:fs';
import assert from 'node:assert/strict';
import {event,ids} from '../cycle7/model.mjs';
const [raw,dest]=process.argv.slice(2);
const lines=['seed,initialYes,active,meanNet,realHurt,imaginedHurt'];
let real=0,fixed=0;
for(let i=0;i<192;i++){
 const {e,result}=JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json'));
 assert.equal(e.seed,112001+i);
 const excess=8-[...new Set(e.route)].reduce((a,j)=>a+Math.min(2,e.route.filter(x=>x===j).length),0);
 if(!excess)continue;
 const counts=[];
 for(const name of ['quarter','imagined']){
  const r=result[name];
  assert.equal(r.initialYes,1);assert.equal(r.active,1);
  let holders=[...ids];
  const gains=ids.map(()=>-450);
  for(let t=0;t<100;t++){
   const shock=event(e,t);
   if(name==='quarter'&&t&&shock.notice<.25)holders=ids.map(j=>holders[shock.permutation.indexOf(j)]);
   gains[holders[shock.win]]+=108;
  }
  assert.equal(gains.reduce((a,b)=>a+b)/800,r.net);
  assert.equal(r.net,9);
  counts.push(gains.filter(x=>x<0).length);
  assert.equal(counts.at(-1),r.hurt*8);
 }
 real+=counts[0];fixed+=counts[1];
 lines.push([e.seed,1,1,9,...counts].join(','));
}
console.log(lines.length-1,real,fixed,real/1152,fixed/1152);
fs.writeFileSync(dest,lines.join('\n')+'\n');
