import {simulate} from '../cycle5/job.mjs';
import {economy,event,run} from './model.mjs';
const {seed,days,capture,small}=JSON.parse(process.argv[2]);
const base=simulate({seed,mode:'pair',forget:true,T:250,arms:['remove']}).rows[0];
const K=base.snapshots.at(-1).K;
const e=economy(seed,base.snapshot.map(([a,b],i)=>K[i][a]>=K[i][b]?b:a));
const n=days/100;
const tape=Array.from({length:n},(_,t)=>event(e,t));
const arms={fixed:{p:0},quarter:{},learn:{learn:true},mixed:{mixed:true},stopLearn:{stop:true,learn:true},stopCorrect:{stop:true},stopFrozen:{stop:true,belief:.25}};
if(!small)Object.assign(arms,{rotate:{kind:'cycle'},iid:{p:1},rare:{p:.01},slow:{p:.1},fast:{p:.5},
 asymmetric:{kind:'swap',p:.8},unaware:{belief:0},imagined:{p:0,belief:.25},
 over:{belief:.6},under:{belief:.1},current:{H:1},ahead:{H:2},three:{H:3},
 discounted:{b:.8},risk:{averse:true},lifetime:{forever:true,b:.95},
 lifetimeLow:{forever:true,b:.8},short:{L:1},two:{L:2},ten:{L:10},
 infrequent:{freq:5},tenSlow:{freq:5,L:10},rareLong:{p:.01,L:20},
 beliefMix:{vary:'belief'},horizonMix:{vary:'horizon'},discountMix:{vary:'discount'},riskMix:{p:.1,vary:'risk'},
 slowRisk:{p:.1,averse:true},fixedMixed:{p:0,mixed:true},stopMixed:{stop:true,mixed:true}});
const result={},records={};
for(const [k,v] of Object.entries(arms)){
 const r=run(e,tape,v,capture&&['mixed','learn','quarter'].includes(k));
 result[k]=r.metrics;if(r.history.length)records[k]=r.history;
}
console.log(JSON.stringify({e,result,records,MiB:process.resourceUsage().maxRSS/1024}));
