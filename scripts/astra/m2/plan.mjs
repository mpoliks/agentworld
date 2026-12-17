import assert from 'node:assert/strict';
import {arms,market,ballot,requests} from './ballot.mjs';
import {compare} from './compare.mjs';
import fs from 'node:fs';
const mode=process.argv[2];
if(mode==='compare'){
  console.log(JSON.stringify(compare(JSON.parse(fs.readFileSync(0,'utf8')))));
}else if(mode==='study'||mode==='audit'){
  const seen=new Set(),messages=new Map(),groups=new Set();
  for(const item of requests()){
    const [seed,i,L,p]=item.id.split('-');
    const {payload:x}=item;
    assert(!seen.has(x.seed));seen.add(x.seed);
    assert.deepEqual(x.messages[0],{role:'system',content:'You are one buyer. Cast your own vote on the proposal.'});
    assert.equal(x.messages.length,2);
    const text=x.messages[1].content;
    assert(text.includes('probability '+p+'%'));
    assert.doesNotMatch(text,/optimal|threshold|expected gain|20\.43|benchmark|scripted|112\d{3}|solidarity/i);
    const k=[seed,i,L].join('-'), normalized=text.replace('probability '+p+'%','probability P');
    if(messages.has(k))assert.equal(messages.get(k),normalized);
    messages.set(k,normalized);groups.add(text);
    if(mode==='study')console.log(JSON.stringify(item));
  }
  assert.equal(seen.size,9216);
  if(mode==='audit')console.log(JSON.stringify({requests:seen.size,matched:messages.size,uniqueUserTexts:groups.size}));
}else{
  assert(['smoke','pilot'].includes(mode));
  const smoke=mode==='smoke';
  for(let n=0;n<(smoke?1:8);n++){
    const e=market((smoke?140100:140101)+n);
    for(let i=0;i<8;i++)for(const a of smoke?[3]:arms.keys()){
      const b=ballot(e,i,a);
      b.payload.seed=21000000+(smoke?0:1000)+48*n+6*i+a;
      const variants=smoke?['base']:['base','order','wording','repeat'];
      for(const [j,label] of variants.entries()){
        const v=structuredClone(b);
        v.id+='-'+label;v.payload.seed+=j*10000;
        const u=v.payload.messages[1];
        if(j===1){
          const order=v.payload.json_schema.properties.vote.enum.reverse();
          u.content=u.content.replace(/one of .+?\.$/,'one of '+order.join(' or ')+'.');
        }
        if(j===2)u.content=u.content.replace('A proposed reserve','A proposed extra slot').replaceAll('reserve','extra slot');
        console.log(JSON.stringify(v));
      }
    }
  }
}
