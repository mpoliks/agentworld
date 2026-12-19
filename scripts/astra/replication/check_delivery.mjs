import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {ids,allocate} from '../cycle5c/market.mjs';
import {makeCase,fork,script,arms,settle} from './delivery.mjs';

const buyers=ids(8);
const synthetic=(lists,T=0)=>lists.map((l,i)=>({i,money:5,
  choices:l.map(j=>({j,T,R:1,tech:true,afford:true,principal:false}))}));
const flexible=synthetic([[0,1],[0,1],[0,1],[2],[2],[3],[3],[4]]);
const world=makeCase(flexible,1,0,2,1);
const result=fork(world);
assert.deepEqual(arms.map(a=>result[a].D),[7,7,7,8]);
assert.equal(result.board.cost,8);
// A single existing claim at the fallback leaves only one spare slot.
const herd=fork(makeCase(synthetic([[0,1],[0,1],[0,1],[2],[2],[3],[3],[1]]),1,0,2,1));
assert.deepEqual(arms.map(a=>herd[a].D),[7,6,6,8]);
// Directing the only flexible buyer to stay can leave a captive claimant out.
const trapped=fork(makeCase(synthetic([[0,1],[0],[0],[2],[2],[3],[3],[4]]),1,0,2,1));
assert.deepEqual(arms.map(a=>trapped[a].D),[7,8,8,7]);
const fail=fork(makeCase(flexible,1,0,2,0));
assert.equal(fail.board.R,8);
assert.equal(fail.board.D,0);
assert.equal(fail.board.cost,8);
const forced=synthetic([[0],[0],[0],[2],[2],[3],[3],[4]]);
for(const c of [2,3]){
  const r=fork(makeCase(forced,2,0,c,1));
  for(const a of arms)assert.equal(r[a].D,c===2?7:8);
}
const late=makeCase(synthetic([[0],[0],[],[],[],[],[],[]],12),3,0,2,1);
assert.equal(fork(late).private.people[0].delivery,12);
const seen=[];
const malformed=fork(world,p=>{
  const v=JSON.parse(p);
  seen.push(v);
  for(const key of ['order','calendar','optimal','edges','arm'])assert(!(key in v));
  if(v.phase==='note')return v.id===0?'x'.repeat(49):'claim 5';
  if(v.id===0)return true;
  if(v.id===1)return 'pass';
  if(v.id===2)return 5;
  return script(p);
});
assert.equal(seen.length,72);
assert(seen.slice(0,8).every(v=>v.phase==='first'&&!('counts' in v)));
for(const [k,a] of arms.entries()){
  const r=malformed[a];
  assert.equal(r.invalidNotes,1);
  assert.equal(r.unsupported,7);
  assert.deepEqual(r.people.slice(0,3).map(p=>p.action),['invalid',null,'invalid']);
  const block=seen.slice(8+16*k,24+16*k);
  assert(block.slice(0,8).every(v=>v.phase==='note'&&!('board' in v)));
  for(const v of block.slice(8)){
    assert.equal(v.counts===null,a==='private');
    assert.equal(v.board[1],a==='board'?'claim 5':a==='sham'?'notice':null);
  }
}
const configs=JSON.parse(readFileSync('scripts/astra/cycle5c/bench.json'));
const digest=createHash('sha256'),summary=[];
for(const {seed,menu} of configs){
  const cfg={seed,menu:menu.filter(m=>['fixed','rotate'].includes(m.name))};
  const data=JSON.parse(execFileSync(process.execPath,['scripts/astra/cycle5b/screen/job.mjs',
    JSON.stringify(cfg)],{encoding:'utf8'}));
  for(const {c,probes} of data.result)for(const slots of [2,3])for(const availability of [.65,.1]){
    const row={seed,mode:c.name,slots,availability,flexible:0,congested:0,I:0,M:0,hindsight:0,arms:{}};
    for(let t=0;t<5;t++){
      const rows=probes.slice(t*8,t*8+8);
      const w=makeCase(rows,seed,t,slots,availability);
      const r=fork(w);
      r.arrival=settle(w,r.private.initial,true);
      r.maximum=settle(w,w.optimal);
      assert.equal(r.maximum.R,w.M);
      for(const [a,rule] of [['private','independent'],['arrival','arrival']]){
        const original=allocate(rows,w.edges,w.cap,rule,seed,t);
        assert.deepEqual(original.picks.map(x=>x?.j??null),
          r[a].people.map(p=>p.reserved?p.action:null));
      }
      digest.update(JSON.stringify({w,r}));
      row.flexible+=w.edges.filter(m=>m.length>1).length;
      row.congested+=Number(w.I>w.M);
      row.I+=w.I;row.M+=w.M;row.hindsight+=w.hindsight;
      for(const [a,v] of Object.entries(r)){
        const totals=row.arms[a]??={R:0,D:0,cost:0};
        totals.R+=v.R;totals.D+=v.D;totals.cost+=v.cost;
      }
    }
    for(const v of Object.values(row.arms))v.cost=Number(v.cost.toFixed(6));
    summary.push(row);
  }
}
assert.equal(summary.length,16);
for(let k=0;k<summary.length;k+=2){
  for(const a of Object.keys(summary[k].arms)){
    const base=summary[k].arms[a],stress=summary[k+1].arms[a];
    assert.equal(base.R,stress.R);
    assert.equal(base.cost,stress.cost);
    assert(stress.D<=base.D);
  }
}
console.log(JSON.stringify({status:'Scripted simulations — no LLM decisions',sha256:digest.digest('hex'),
  syntheticDelivery:Object.fromEntries(arms.map(a=>[a,result[a].D])),summary},null,2));
