import {simulate} from '../cycle5/job.mjs';
import {panel,rules} from './model.mjs';
const {seed,turns,record,small}=JSON.parse(process.argv[2]);
const base=simulate({seed,mode:'pair',forget:true,T:250,arms:['remove']}).rows[0];
const K=base.snapshots.at(-1).K;
const route=base.snapshot.map(([a,b],i)=>K[i][a]>=K[i][b]?b:a);
const origin={route,skill:route.map((j,i)=>K[i][j]),seed};
const menu=Object.fromEntries(rules.map(rule=>[rule,{rule}]));
Object.assign(menu,{blind:{blind:true},static:{rate:0},free:{rule:'equal',free:true},
 freeNone:{rule:'none',free:true},freeVol:{rule:'voluntary',free:true},
 freeVote:{free:true},credit:{rule:'equal',credit:true},creditNone:{rule:'none',credit:true},
 fixed:{rule:'equal',fixed:true},fixedNone:{rule:'none',fixed:true},
 low:{rule:'equal',refill:.17},lowNone:{rule:'none',refill:.17},
 lowCredit:{rule:'equal',refill:.17,credit:true},lowBenefit:{rule:'benefit',refill:.17},
 lowMutual:{rule:'mutual',refill:.17},lowAdaptive:{rule:'adaptive',refill:.17},
 lowVol:{rule:'voluntary',refill:.17},cheap:{rule:'voluntary',price:90},
 cheapEqual:{rule:'equal',price:90},high:{rule:'equal',price:540},
 highVol:{rule:'voluntary',price:540},cautious:{prior:.25,blind:true}});
const result={};
for(const [key,opt] of Object.entries(menu)){
 if(small&&!['none','majority','voluntary','equal','mutual','private','adaptive'].includes(key))continue;
 const r=panel(origin,opt,turns/500,record&&key==='majority');
 if(!r.records.length)delete r.records;
 result[key]=r;
}
console.log(JSON.stringify({origin,result,MiB:process.resourceUsage().maxRSS/1024}));
