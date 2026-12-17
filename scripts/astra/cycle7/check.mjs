import assert from 'node:assert/strict';
import {economy,event,values,move,ids,run,yes} from './model.mjs';
const e=economy(12,[0,0,0,1,1,2,2,3]);
assert.equal(e.D,1);
assert(yes(values(e,2/3,2)[7])&&!yes(values(e,.666,2)[7]));
assert(yes(values(e,.25,5)[7])&&!yes(values(e,.25,5,.8)[7]));
assert(!yes(values(e,.25,1)[7]));
assert(yes(values(e,.25,Infinity,.95)[7]));
const tape=Array.from({length:100},(_,t)=>event(e,t));
for(const a of tape){
 assert.equal(a.lost.filter(Boolean).length,e.D);
 assert(a.lost[a.win]);
 for(const k of ['reset','swap','cycle'])assert.deepEqual([...move(e,ids,a,1,k)].sort(),ids);
}
for(const p of [0,.01,.1,.25,.5,1]){
 const r=run(e,tape,{p}).metrics;
 assert.equal(r.falls+r.returns,0);
 assert.equal(r.active,+(p>=.25));
 const v=values(e,p,5,.8);
 for(const i of ids){
  const one=e.flows[0],mean=one.reduce((a,b)=>a+b)/8;
  let x=one[i],z=0,w=0;
  for(let t=0;t<5;t++){z+=.8**t*x;w+=.8**t;x=x*(1-p)+mean*p}
  assert(Math.abs(z/w-v[i])<1e-10);
 }
}
assert.equal(run(e,tape,{p:0,belief:.25}).metrics.active,1);
assert.equal(run(e,tape,{belief:0}).metrics.active,0);
const nullE=economy(55,[0,0,1,1,2,2,3,3]);
assert.equal(run(nullE,tape.map((_,t)=>event(nullE,t))).metrics.active,0);
console.log('Threshold, permutation, eligibility, timing and accounting checks passed');
