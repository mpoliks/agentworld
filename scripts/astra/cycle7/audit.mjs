import fs from 'node:fs';
import assert from 'node:assert/strict';
import {start,ballot} from '../cycle6/model.mjs';
const [raw,dest]=process.argv.slice(2);
const counts=Array(9).fill(0);
let yes=0,no=0;
for(let i=0;i<192;i++){
 const j=JSON.parse(fs.readFileSync(raw+'/'+String(i).padStart(5,'0')+'.json'));
 const o=j.origin;
 assert.equal(o.seed,107001+i);
 const predicted=o.route.map(x=>o.route.filter(y=>x===y).length>2);
 const actual=j.result.majority.peopleData.map(p=>!!p.B);
 assert.deepEqual(actual,predicted);
 assert.deepEqual(actual,ballot(start(o)).votes);
 counts[actual.filter(Boolean).length]++;
 for(const v of actual)if(v)yes++;else no++;
 for(const prior of [1/3-1e-8,1/3,1/3+1e-8]){
  const b=ballot(start(o,{prior}),true);
  if(prior===1/3){assert(Math.abs(b.value[0]-22.5)<1e-12);if(!i)console.log(b.value[0],b.share[0],b.votes[0])}
  else assert(b.share.every(x=>x===(prior>1/3)));
 }
}
console.log({counts,yes,no,share:yes/(yes+no),threshold:180/(5*(120-12))});
fs.writeFileSync(dest,'votes,histories\n'+counts.map((v,i)=>[i,v].join(',')).join('\n')+'\n');
