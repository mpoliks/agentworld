// Offline tokenizer only. Never invoke a completion engine.
import assert from 'node:assert/strict';
import {execFileSync,spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {market} from '../ballot.mjs';
import {prompt,rates} from './market.mjs';
import {matched,modes} from './matched.mjs';

const model='.agentworld/models/gemma-4-12b-it-Q4_K_M.gguf';
const bin='.agentworld/runtime/llama-b13304/llama-tokenize';
const version=spawnSync(bin,['--version'],{encoding:'utf8'});
assert.equal(version.status,0);
assert.match(version.stdout+version.stderr,/13304.*2dbf557c4/);
const texts=new Map(), groups=[];
function index(payload){
  const t=payload.messages[1].content;
  assert(!t.includes('<bos>'));
  if(!texts.has(t))texts.set(t,texts.size);
  return texts.get(t);
}
for(let seed=150001;seed<=150032;seed++){
  const e=market(seed);
  for(let i=0;i<8;i++)for(const task of ['vote','forecast']){
    let histories=[[]];
    for(let s=0;s<3;s++){
      const before=[],after=[];
      for(const p of s===2?rates:[null]){
        const fresh=new Set(), reminder=new Map();
        for(const h of histories){
          const base=prompt(e,i,s,p,h,false,task);
          for(const retain of [false,true])before.push(index(prompt(e,i,s,p,h,retain,task)));
          for(const mode of modes){
            const payload=matched(e,i,s,p,h,mode,task);
            const text=payload.messages[1].content;
            const decoded=text.match(/N no\): (.*?)\. /)[1];
            const expected=h.map(v=>v===null?'X':mode==='retained'?(v?'Y':'N'):
              mode==='reminder'?'R':'X').join(' ') || 'none';
            assert.equal(decoded,expected);
            if(s===2)assert.equal(Number(text.match(/lease is p = (0\.\d\d)\./)[1]),p);
            const id=index(payload);
            payload.messages[1].content=base.messages[1].content;
            assert.deepEqual(payload,base);
            after.push(id);
            if(mode==='fresh')fresh.add(id);
            if(mode==='reminder'){
              const key=h.map(v=>v===null?'X':'R').join('');
              if(reminder.has(key))assert.equal(reminder.get(key),id);
              reminder.set(key,id);
            }
          }
        }
        assert.equal(fresh.size,1);
      }
      groups.push({s,before,after});
      histories=histories.flatMap(h=>[true,false,null].map(v=>[...h,v]));
    }
  }
}
const input=[...texts.keys()].join('<bos>');
const ids=JSON.parse(execFileSync(bin,['--offline','-ngl','0','-m',model,'--stdin','--ids','--no-bos'],
  {input,encoding:'utf8',maxBuffer:96*1024*1024,stdio:['pipe','pipe','pipe']}));
const lengths=[0];
for(const token of ids)if(token===2)lengths.push(0);else lengths[lengths.length-1]++;
assert.equal(lengths.length,texts.size);
const summary=[0,1,2].map(stage=>{
  const rows=groups.filter(g=>g.s===stage);
  const stats=key=>{
    const counts=rows.map(g=>g[key].map(id=>lengths[id]));
    const gaps=counts.map(c=>Math.max(...c)-Math.min(...c));
    return {unequal:gaps.filter(Boolean).length,maxGap:Math.max(...gaps),
      min:Math.min(...counts.flat()),max:Math.max(...counts.flat())};
  };
  return {stage,groups:rows.length,original:stats('before'),candidate:stats('after')};
});
console.log(JSON.stringify({scope:'Offline user text only. No model decisions.',model,
  build:'b13304',uniqueTexts:texts.size,sha256:createHash('sha256').update(input).digest('hex'),summary},null,2));
assert(summary.some(r=>r.original.unequal));
assert(summary.every(r=>!r.candidate.unequal));
