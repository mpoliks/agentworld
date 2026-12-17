import assert from 'node:assert/strict';
import {start,step,ballot,panel,rules,people} from './model.mjs';
const a={seed:77,route:[0,0,0,1,1,2,2,3],skill:people.map(()=>.6)};
const b={...a,route:people.map(i=>i%4)};
const sum=x=>x.reduce((a,b)=>a+b,0);
assert.deepEqual(ballot(start(a),true),ballot(start(b),true));
assert.equal(sum(ballot(start(a)).share),3);
assert.equal(sum(ballot(start(b)).share),0);
assert.equal(step(start(b,{rule:'equal',screen:true})).r.active,0);
assert.equal(step(start(a,{rule:'majority'})).r.active,0);
assert.equal(step(start(a,{rule:'majority',blind:true})).r.active,1);
assert.equal(step(start(a,{rule:'equal'})).r.rescues,5);
const dry=start(a,{rule:'equal'});dry.balance[0]=0;
assert.equal(step(dry).r.default,1);
const safe=panel(b,{rule:'none'},20);
assert.deepEqual(safe.outcome,panel(b,{rule:'equal',screen:true,free:true},20).outcome);
for(const rule of rules){
 const s=start(a,{rule,refill:.08}),baseline=start(a,{rule:'none'});
 for(let t=0;t<200;t++){
  const e=step(s);
  assert.deepEqual(e.lost,step(baseline).lost);
  assert.equal(sum(e.q.pay).toFixed(6),e.r.active?'180.000000':'0.000000');
  assert(s.balance.every(x=>x>=-1e-8)&&s.skill.every(x=>x>=0&&x<=1));
  assert(e.r.rescues<=5&&sum(e.served)<=40);
 }
}
console.log('Blind information, budget, solvency, null and indexed allocation checks passed');
