import {ids,modes,actions,clear,ballot,assess} from './static.mjs';
import assert from 'node:assert/strict';
const close=(a,b)=>assert(Math.abs(a-b)<1e-8,a+' vs '+b);
let checks=0;
for(const mode of modes)for(const n of [0,1,2,3,5,8])for(const p of [0,.1,.4,1]){
 const c={mode,n,p,price:8,depth:3};
 for(const action of actions)for(const shock of [true,false]){
  const r=clear({...c,action},shock);
  if(!shock)close(r.output,8);
  assert(r.output<=8&&r.real>=0);
  checks++;
 }
 const b=ballot(c);
 for(const i of ids){
  const exposed=mode==='cascade'?3*Math.floor(i/3)<n:mode==='rewire'?i>=8-n:i<n;
  const margin=['inventory','substitute','reserve','recipe','redundant','disconnected'].includes(mode)?0:
   mode==='customer'?2:mode==='competitor'?-5:5;
  close(b.net[i],(exposed?margin*p:0)-1);
 }
}
// Exact tiny economies: a failed essential component halts two stages.
// Independent direct and reserve availability, all four states.
for(const n of [1,2,3])for(const survival of [0,.5,1]){
 let expected=0;
 for(const shock of [true,false])for(const spare of [true,false]){
  const r=clear({mode:spare?'substitute':'supplier',n},shock);
  expected+=r.output*(shock?.25:.75)*(spare?survival:1-survival);
 }
 close(expected,8-.25*n*(1-survival));
}
close(assess({mode:'competitor',elastic:0,p:1,n:5}).output,3);
console.log(checks,'static accounts plus analytical and tiny-world checks passed');
for(const k of ids){
 const r=clear({mode:'inventory',n:8,spareSlots:k},true);
 close(r.stock.opening-r.stock.closing,k);close(r.output,k);
 close(clear({mode:'reserve',n:8,spareSlots:k},true).output,k);
}
