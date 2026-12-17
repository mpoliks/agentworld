// Service pooling sensitivity. Enumerate all priority offsets for indivisible
// orders. Divisible computation uses equal pro-rata shares instead.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {ids,sum} from './static.mjs';
const rows=['service,failedSlots,backup,p,deliveredIfDown,netPerBuyer,yesVotes,deltaWelfare'];
for(const service of ['compute','power'])for(const n of [1,3,5,8])for(const spare of [0,2,8])for(const p of [.1,.3,.6]){
 const available=Math.min(8,8-n+spare);
 const before=ids.map(()=>0);
 for(const offset of ids){
  const output=ids.map(i=>service==='compute'?available/8:+((i+offset)%8<available));
  assert.equal(sum(output),available);
  output.forEach((v,i)=>before[i]+=v/8);
 }
 const gain=before.map(v=>5*p*(1-v)-1);
 const delta=7*p*(8-available)-8;
 assert(Math.abs(sum(gain)+2*p*(8-available)-delta)<1e-8);
 assert(before.every(v=>v===available/8));
 rows.push([service,n,spare,p,available,gain[0],gain.filter(v=>v>=-1e-10).length,delta].join(','));
}
fs.writeFileSync(process.argv[2],rows.join('\n')+'\n');
