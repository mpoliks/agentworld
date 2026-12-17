import {simulate} from '../../cycle5/job.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const dir=process.argv[2];
const data=JSON.parse(fs.readFileSync(dir+'/00000.json'));
const rows=Object.fromEntries(data.result.map(r=>[r.c.name,r]));
const r=simulate({seed:data.config.seed,T:1250,mode:'pair',forget:true,arms:['remove','never']});
for(const original of r.rows){
 const screen=rows[original.name==='remove'?'unlimitedFixed':'never'].metrics;
 for(const [a,b] of [['bestGap','G'],['D','D'],['knowledge','K'],['w','W']])
  assert(Math.abs(original.windows.late[a]-screen[b])<1e-8);
}
const lines=fs.readFileSync(dir+'/0.jsonl','utf8').trim().split('\n');
assert.equal(lines.length,1000);
for(const line of lines){
 const {trace}=JSON.parse(line);
 assert.deepEqual(trace.practice.map(x=>x.seller),trace.unlimitedFixed.map(x=>x.seller));
 for(const path of Object.values(trace))for(const b of path){
  assert(Math.abs(b.w+b.work+b.setup+b.bill+b.upkeep-(b.seller===null?0:18))<1e-9);
  assert(b.k.every(x=>x>=0&&x<=1));
 }
}
for(const key of ['portable','portableFixed'])assert.equal(rows[key].metrics.G,0);
for(const r of data.result)for(const probe of r.probes){
 assert.equal(probe.choices.filter(x=>x.principal).length,1);
 for(const x of probe.choices){
  assert(x.viable===(x.timely&&x.afford));
  if(x.T===0)assert(x.access&&x.K>=.6-1e-12&&x.R===0);
 }
}
console.log('PASS direct baseline, unchanged incumbents, budgets, stock bounds, transfer, recovery constraints');
