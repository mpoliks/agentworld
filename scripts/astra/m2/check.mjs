import assert from 'node:assert/strict';
import fs from 'node:fs';
import {arms,market,reference,collective,parse,requests} from './ballot.mjs';
import {ids} from '../cycle7/model.mjs';
import {compare} from './compare.mjs';
const plans=[...requests()];
assert.equal(new Set(plans.map(x=>x.payload.seed)).size,9216);
assert.equal(new Set(plans.map(x=>x.id)).size,9216);
for(const {payload} of plans){
  assert.equal(payload.messages.length,2);
  assert.doesNotMatch(JSON.stringify(payload),/threshold|optimal|expected gain|20\.43|scripted|11200[1-9]/i);
}
if(process.argv[2]==='--plan'){
  for(const plan of plans)console.log(JSON.stringify(plan));
  process.exit(0);
}
const receipts=[];
const rows=arms.map(([term,p])=>({term,p,funded:0,secureYes:0,secure:0,exposedYes:0,exposed:0}));
for(let seed=112001;seed<=112192;seed++){
  const e=market(seed);
  if(process.argv[2]==='--verify'){
    const path=process.argv[3]+'/'+String(seed-112001).padStart(5,'0')+'.json';
    assert.deepEqual(e,JSON.parse(fs.readFileSync(path)).e);
  }
  for(const [a,r] of rows.entries()){
    const votes=ids.map(i=>{
      const v=reference(e,i,a), group=e.risk[i]?'exposed':'secure';
      if(e.D||e.risk[i]){r[group]++;r[group+'Yes']+=+v;}
      else assert(!v);
      const raw=JSON.stringify({vote:v?'yes':'no'});
      receipts.push({id:[seed,i,r.term,r.p].join('-'),raw});
      return parse(raw);
    });
    r.funded+=+collective(votes);
  }
}
assert.deepEqual(rows.map(x=>x.funded),[23,23,144,144,23,23]);
for(const raw of [null,'','{}','{"vote":"no","vote":"yes"}','{"vote":1}'])assert.equal(parse(raw),null);
for(const [n,answer] of [[3,false],[4,null],[5,true]])
  assert.equal(collective([...ids.slice(0,7).map(i=>i<n),null]),answer);
assert.equal(collective(ids.map(()=>true)),true);
assert.equal(collective(ids.map(()=>false)),false);
const result=compare(receipts);
assert.equal(result.paired.threshold.limits[0].estimate,1);
assert.equal(result.paired.short.limits[1].estimate,0);
assert.equal(result.paired.funding.limits[0].estimate,121/192);
assert.throws(()=>compare([...receipts,receipts[0]]));
assert.throws(()=>compare(receipts.slice(1)));
const missing=compare(receipts.map(({id})=>({id,raw:null})));
assert(missing.metrics.every(m=>m.unknown===192));
console.log(JSON.stringify({evidence:'SCRIPTED SIMULATIONS — NO LLM DECISIONS',networks:192,
  requests:plans.length,subgroups:'Congested economies only',rows,paired:result.paired},null,2));
