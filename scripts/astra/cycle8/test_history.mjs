import {simulate,menu} from './history.mjs';
import assert from 'node:assert/strict';
const o={seed:1,n:5,p:1};
for(const d of [1,2,4])for(const buf of [0,2,8]){
 const {metrics:m,trace}=simulate(o,100,{rule:'none',d,buf},true);
 assert.equal(m.units*100,300+5*(d+buf));
 assert.equal(trace.find(r=>r.today<8).t,d+buf);
 assert.equal(m.denied>0,true);
}
for(const v of Object.values(menu)){
 const m=simulate({...o,p:0},100,v).metrics;
 assert.equal(m.units,8);assert.equal(m.stockDelta,0);
}
assert.equal(simulate(o,100).metrics.active,1);
assert.equal(simulate({...o,n:4},100).metrics.active,0);
console.log('lead times, stock depletion, no-failure and pivotal controls passed');
