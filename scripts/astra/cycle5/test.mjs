import {simulate} from './job.mjs';
import {engine} from './stream.mjs';
import * as original from '../cycle4/core.mjs';
import assert from 'node:assert/strict';
const m=engine(),seed=97999,s=m.tape(seed),p=m.solve({belief:0});
for(const a of original.arms)assert.deepEqual([...m.networkRun({T:160},s,p,a)],original.networkRun(original.tape(seed),p,a));
const run=(mode,extra={})=>simulate({seed,mode,T:300,...extra}).rows;
for(const r of run('null')){
 assert.equal(r.windows.late.D,0);assert.equal(r.totalCost,0);
 if(['remove','never','retain'].includes(r.name)){
  const frames=[...m.networkRun({T:300},s,p,r.name)];
  const total=original.sum(frames.map(f=>original.mean(f.rows.map(x=>x.w))));
  assert.equal(r.total,total);
 }
}
for(const r of run('decay',{preserve:true}))assert.equal(r.windows.late.D,0);
for(const mode of ['learn','pair','both','decay']){
 const rows=run(mode);
 assert.deepEqual(rows[1].snapshot,rows[4].snapshot);
 for(const r of rows){
  for(const z of r.snapshots){
   assert(z.S.every(x=>x>=0&&x<=1));
   assert(z.D>=0&&z.D<=1.00001);
   if(mode==='pair')assert(z.K.flat().every(x=>x>=0&&x<=1));
  }
  const last=r.snapshots.at(-1);
  if(mode==='learn')assert(Math.abs(original.sum(last.S)/16-r.totalCost)<1e-10);
  if(mode==='pair')assert(Math.abs(original.sum(last.K.flat())/16-r.totalCost)<1e-10);
 }
}
assert.notEqual(run('learn')[0].total,run('learn',{blind:true})[0].total);
console.log('PASS frozen arm parity, null welfare, preservation, stock budgets, choice and network swaps');
