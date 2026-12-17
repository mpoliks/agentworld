// Execute only the unchanged C8 market. No model content enters this process.
import {assess} from '../cycle8/static.mjs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
const path=new URL('../cycle8/static.mjs',import.meta.url);
const sha256=createHash('sha256').update(readFileSync(path)).digest('hex');
assert.equal(sha256,'c7a45927f9e96fbae1c9fd97cdbf7da826f80bea31492c91312c96fdab27931e');
const cases={},flows={};
for(const kit of [2,3,5]){
 const buyer={}, seller={};
 for(const action of ['abandon','protect','function','acquire']){
  const r=assess({mode:'supplier',n:5,p:.30,price:8,kit,action});
  const physical=['normal','failure'].map(state=>{
   const {output,intermediate,trace,stock,shared,throughput,real,welfare,transfer}=r[state];
   assert.equal(output,state==='failure'&&action==='abandon'?3:8);
   assert.equal(transfer,action==='acquire'?8:0);
   return {output,intermediate,trace,stock,shared,throughput,real,welfare,transfer};
  });
  if(kit===2)flows[action]=physical;
  else assert.deepEqual(physical,flows[action]);
  buyer[action]=Math.round(2*r.secure)/2;
  assert(Math.abs(buyer[action]-r.secure)<1e-10);
  if(action==='abandon')seller.reject=r.A;
  if(action==='acquire')seller.accept=r.A;
 }
 cases[kit]={buyer,seller};
}
console.log(JSON.stringify({sha256,cases,flows}));
