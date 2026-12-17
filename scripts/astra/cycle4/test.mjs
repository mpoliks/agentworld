import assert from 'node:assert/strict';
import {solve,expected,riskRun,tape,networkRun,arms,architectures,mean} from './core.mjs';
const seed=80999,s=tape(seed), p=solve();
assert.deepEqual(s,tape(seed));
assert.notDeepEqual(s,tape(seed+1));
for(const h of [0,.05,.2,.6]){
 const free=solve({belief:h}), optimal=expected(free,h).objective;
 for(const rule of ['reserve','abandon']){
  const pol=solve({belief:h,rule});
  assert.ok(optimal>=expected(pol,h).objective-1e-8);
  const a=riskRun(s,pol,h);
  for(const f of a)for(const r of f.rows){
   assert.ok(r.effort<=10 && r.w===r.cash+r.paid);
   if(!f.e&&rule==='reserve')assert.ok(r.end.length>=1);
   if(f.e)assert.notEqual(r.route,'broker');
  }
 }
}
assert.ok(Math.abs(expected(solve({belief:0}),0).units-120*(1-.35**6))<1e-8);
const a=riskRun(s,p,.2), b=riskRun(s,solve({belief:.75}),.2);
assert.deepEqual(a.map(f=>f.e),b.map(f=>f.e));
assert.ok(a.some(f=>f.e===1)&&a.some(f=>f.e===2));
const ref=networkRun(s,p,'retain');
assert.ok(ref.some(f=>f.records.A?.join()!==f.records.B?.join()));
for(const arch of architectures)for(const arm of arms){
 const x=networkRun(s,p,arm,arch);
 assert.deepEqual(x.slice(0,arm==='never'?20:100),ref.slice(0,arm==='never'?20:100));
 if(arm==='clone')assert.deepEqual(x.map(f=>f.rows.map(r=>r.w)),ref.map(f=>f.rows.map(r=>r.w)));
 if(arm==='publish')assert.deepEqual(x[100].rows.map(r=>r.start),ref[99].rows.map(r=>r.end));
 for(const f of x){
  assert.ok(f.overhead>=0);
  assert.ok(Math.abs(mean(f.rows.map(r=>r.w))-mean(f.rows.map(r=>18*(r.seller!==null)-r.effort))+f.overhead/8)<1e-7);
  for(const r of f.rows){
   if(r.route==='direct')assert.ok(r.start.includes(r.seller));
   if(r.route==='search')assert.ok(f.file.includes(r.seller));
   if(['A','B','C','open'].includes(r.route))assert.ok(f.records[r.route].includes(r.seller));
  }
 }
}
console.log('PASS: optimality bounds, analytic null, state invariants, indexed shocks, matched forks, fees, routes and publication');
