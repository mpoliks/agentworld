import assert from 'node:assert/strict';
import {episode} from './recovery.mjs';
import {ids,draw,allocate,bound,rules} from './market.mjs';
const edge=j=>({j,T:0,R:0,tech:true,access:true,afford:true});
const rows=ids(8).map(i=>({i,money:12,choices:[edge(0)]}));
const run=o=>episode(rows,{seed:12,...o}).metrics;
assert.equal(run({c:2}).M,.25);
assert.equal(run({c:2,extra:2}).reserved,.5);
assert.equal(run({}).output,1);
assert.equal(run({resource:'inputs'}).output,.5);
assert.equal(run({shock:'supplier'}).I,0);
for(const r of rows)r.choices=[{...edge(0),T:2,access:false,R:5.25}];
assert.equal(run({resource:'lanes'}).ready,.75);
assert.equal(run({resource:'registry'}).ready,1);
assert.equal(run({}).rebuilding,5.25);
for(const r of rows)r.choices=[{...edge(0),T:12,R:3}];
assert.equal(run({resource:'training'}).ready,1/8);
assert.equal(run({resource:'compute'}).ready,0);
for(const t of ids(500)){
 const graph=rows.map((_,i)=>ids(6).filter(j=>draw(382,t,6*i+j)<.4).map(edge));
 const caps=ids(6).map(j=>Math.floor(4*draw(91,t,j)));
 for(const rule of rules){
  const o=allocate(rows,graph,caps,rule,234,t);
  const b=bound(graph,o.cap);
  assert(o.count<=b.maximum);
  if(['optimal','minimum','invest'].includes(rule))assert.equal(o.count,b.maximum);
  o.picks.forEach((v,i)=>assert(!v||graph[i].includes(v)));
  o.cap.forEach((c,j)=>assert(o.picks.filter(e=>e?.j===j).length<=c));
 }
}
console.log('Queue controls and 3500 allocation checks passed');
