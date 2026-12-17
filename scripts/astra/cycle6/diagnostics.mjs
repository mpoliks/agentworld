// Ex post mechanism checks. The production and ballot functions are frozen.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {panel,start,step,people} from './model.mjs';
const [raw,n,dest]=process.argv.slice(2);
const rows=[['seed','congested','sameSchedule','mutualMinusScreen','mutualMinusCreditScreen',
 'freeMutualMinusFreeCreditScreen','excludedClaims','mutualRescues','screenFailures',
 'volLapses','volRebuilt','lowVolNever','thinVolNever','lowBenefit','thinBenefit',
 'volEarlyHHI','volLateHHI','thinTrapped','thinRebateTrapped','majorityRejected',
 'volFirstFailed','volNever','volMissedWindow','mutualUninterrupted','lowRiskLeaveBlind']];
for(let i=0;i<+n;i++){
 const j=JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json')),o=j.origin,r=j.result;
 const sim=(rule,x={})=>panel(o,{rule,...x},20).m;
 const credit=sim('equal',{credit:true,screen:true});
 const free=sim('equal',{credit:true,screen:true,free:true});
 const mutual=sim('mutual',{free:true});
 const v=start(o,{rule:'voluntary'}),m=start(o,{rule:'mutual'}),s=start(o,{rule:'equal',screen:true});
 let same=true,excluded=0,early=[],late=[];
 const thin=start(o,{rule:'equal',refill:.08}),rebate=start(o,{rule:'equal',refill:.08,rebate:true});
 const stuck=[people.map(()=>true),people.map(()=>true)];
 for(let t=0;t<20;t++){
  const a=step(m),b=step(s),c=step(v);
  same&&=m.active===s.active;
  if(m.active)excluded+=a.lost.reduce((z,x,k)=>z+(a.q.members[k]?0:x),0);
  if(c.r.active)(t<10?early:late).push(c.r.hhi);
  for(const [k,path] of [thin,rebate].entries()){
   const e=step(path);
   if(t>=15)for(const p of people)stuck[k][p]&&=e.served[p]===0;
  }
  assert.equal(!!a.r.active,!!m.excess);
  if(!i)assert.equal(a.r.denied,b.r.denied);
 }
 const mean=x=>x.length?x.reduce((a,b)=>a+b)/x.length:'';
 const delta=(a,b)=>r[a].m.welfare-r[b].m.welfare;
 rows.push([o.seed,+!!s.excess,+same,delta('mutual','screened'),r.mutual.m.welfare-credit.welfare,
  mutual.welfare-free.welfare,excluded,r.mutual.m.rescues*20,r.screened.m.default*20,
  r.voluntary.m.dissolved*20,r.voluntary.m.rebuilt*20,1-r.lowVol.m.ever,1-r.thinVol.m.ever,
  +(delta('low','lowNone')>0),+(delta('thin','thinNone')>0),mean(early),mean(late),
  ...stuck.map(x=>x.filter(Boolean).length),1-r.majority.m.first,1-r.voluntary.m.first,
  1-r.voluntary.m.ever,+(r.voluntary.m.active<.99999),+(r.mutual.m.active>.99999),r.blind.m.lowExit*20]);
}
fs.writeFileSync(dest,rows.map(r=>r.join(',')).join('\n')+'\n');
