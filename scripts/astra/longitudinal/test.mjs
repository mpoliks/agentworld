import {engine,address} from './stream.mjs';
import * as base from '../cycle4/core.mjs';
import assert from 'node:assert/strict';
const m=engine(), s=m.tape(93999), p=m.solve({belief:0}), b=base.tape(93999);
for(const [t,f] of b.entries())assert.deepEqual(s(t),f);
for(const a of base.arms)assert.deepEqual([...m.networkRun({T:160},s,p,a)],base.networkRun(b,p,a));
for(const h of [.05,.2])assert.deepEqual([...m.riskRun({T:120,terminal:true},s,m.solve({belief:h}),h)],base.riskRun(b,base.solve({belief:h}),h));
const keys=new Set();
for(const t of [0,1,99999,100000])for(const event of [2,3,10])
 for(let i=0;i<512;i++)for(let j=0;j<6;j++){
 const k=address(t,event,i,j);
 assert(k>=0&&k<2**32&&!keys.has(k)); keys.add(k);
}
console.log('PASS indexed shocks, all N4 arms, risk paths, wide addresses');
