// Ex post static ownership sensitivities. The buyer is the eight-firm
// consortium. A receives the sale price once, regardless of the outage.
import {assess,actions,ids,modes} from './static.mjs';
import fs from 'node:fs';
const lines=['mode,n,p,against,sellerMinimum,buyerMaximum,feasible,majorityMaximum,consentingAt8,majorityAt8,secureChoice,welfareChoice,plantChoice'];
for(const mode of modes)for(const n of [3,5,8])for(const p of [.1,.3,.6]){
 const x=Object.fromEntries(actions.map(action=>[action,assess({mode,n,p,action})]));
 const best=k=>actions.filter(a=>Math.abs(x[a][k]-Math.max(...actions.map(j=>x[j][k])))<1e-8).join('|');
 for(const against of ['abandon','protect','function']){
  const ref=x[against],ac=x.acquire;
  const min=ref.A-ac.A+8,max=ac.secure-ref.secure+8;
  const threshold=ids.map(i=>8*(ac.income[i]-ref.income[i]+1)).sort((a,b)=>b-a)[4];
  lines.push([mode,n,p,against,+min.toFixed(5),+max.toFixed(5),+(min<=max+1e-8),
   +threshold.toFixed(5),+(min<=8+1e-8&&max>=8-1e-8),+(threshold>=8-1e-8),best('secure'),best('welfare'),best('A')].join(','));
 }
}
fs.writeFileSync(process.argv[2],lines.join('\n')+'\n');
