import fs from 'node:fs';
import {modes,actions,ballot,assess} from './static.mjs';
const lines=['mode,dependent,p,kit,elastic,depth,action,votesProtect,secure,A,B,backup,output,welfare,real,nominal,inventory,transfer'];
for(const mode of modes)for(const n of [3,5,8])for(const p of [.1,.3,.6]){
 for(const kit of mode==='supplier'||mode==='customer'?[2,3,5]:[3])
 for(const elastic of mode==='competitor'?[0,.5,1]:[1])
 for(const depth of ['chain','cascade'].includes(mode)?[1,2,4]:[3]){
  const c={mode,n,p,kit,elastic,depth};
  const v=ballot(c);
  for(const action of actions){
   const r=assess({...c,action});
   lines.push([mode,n,p,kit,elastic,depth,action,v.votes,...['secure','A','B','backup','output','welfare','real','nominal','inventory','transfer'].map(k=>+r[k].toFixed(6))].join(','));
  }
 }
}
fs.writeFileSync(process.argv[2],lines.join('\n')+'\n');
