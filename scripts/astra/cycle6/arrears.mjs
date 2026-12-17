// Exploratory supplier credit. Cover a missed premium, suspend new leases
// until repayment. Debt service is a transfer. Installation was billed once.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {people,start,step} from './model.mjs';
const [raw,n,dest]=process.argv.slice(2);
const lines=['seed,refill,windowsActive,missedPayments,suspended,restarted,endDebt,netVsPrepay'];
const sum=x=>x.reduce((a,b)=>a+b,0);
for(let i=0;i<+n;i++){
 const j=JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json'));
 for(const [arm,refill] of [['equal',.55],['low',.17],['thin',.08]]){
  if(!j.result[arm])continue;
  const s=start(j.origin,{rule:'equal',refill});
  const debt=people.map(()=>0);
  let failed=0,suspended=0,restarts=0,active=0,borrowed=0,repaid=0;
  for(let h=0;h<20;h++){
   const pastDue=sum(debt)>1e-8;
   if(pastDue)for(const k of people){
    const x=Math.min(s.balance[k],debt[k]);
    s.balance[k]-=x;debt[k]-=x;repaid+=x;
   }
   if(sum(debt)>1e-8){
    s.cfg.rule='none';suspended++;
    // Same recurring collection overhead even during suspension.
    for(const k of people){s.balance[k]-=.2;s.welfare[k]-=.2}
   }else{
    s.cfg.rule='equal';active++;if(pastDue)restarts++;
    for(const k of people){
     const x=Math.max(0,22.7-s.balance[k]);
     s.balance[k]+=x;debt[k]+=x;borrowed+=x;
    }
    if(sum(debt)>1e-8)failed++;
   }
   const e=step(s);
   assert.equal(e.r.active,+(s.cfg.rule==='equal'));
   assert(Math.abs(sum(debt)-borrowed+repaid)<1e-6);
  }
  const net=sum(s.welfare)/160-j.result[arm].m.welfare;
  lines.push([j.origin.seed,refill,active,failed,suspended,restarts,sum(debt),net].join(','));
 }
}
fs.writeFileSync(dest,lines.join('\n')+'\n');
