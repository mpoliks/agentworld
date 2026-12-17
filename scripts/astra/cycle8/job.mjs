import {origin,simulate,menu} from './history.mjs';
import assert from 'node:assert/strict';
const {seed,T,small,capture}=JSON.parse(process.argv[2]);
const o=origin(seed),result={};
let sample;
for(const [k,v] of Object.entries(menu)){
 if(small&&!['bare','none','deep','buffer','splitStock','private','combined','combinedNone'].includes(k))continue;
 const r=simulate(o,T,v,capture&&k==='buffer');
 result[k]=r.metrics;
 if(r.trace.length)sample=r.trace;
}
if(!small){
 assert.equal(result.rewire.active,result.bare.active);
 assert.equal(result.rewire.units,result.bare.units);
 assert.equal(result.substitute.active,0);assert.equal(result.substitute.units,8);
 assert.equal(result.always.units,8);assert.equal(result.dear.units,result.bare.units);
}
console.log(JSON.stringify({o,result,sample,MiB:process.resourceUsage().maxRSS/1024}));
