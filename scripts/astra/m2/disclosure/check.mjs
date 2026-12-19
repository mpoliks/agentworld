import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {economy,ids,values,yes,run,event} from '../../cycle7/model.mjs';
import {market,reference} from '../ballot.mjs';
import {ballots,forecast,score,ledger,prompt,rates,settle,bindingStage} from './market.mjs';

const sum=a=>a.reduce((x,y)=>x+y,0);
const stage=age=>ids.map(()=>({vote:age,prediction:null}));
const base=economy(7,[0,0,0,1,1,2,2,3]), slack=economy(8,[0,0,1,1,2,2,3,3]);
for(const raw of ['{}',null,'{"gain":1,"gain":2}','{"gain":1e309}','{"gain":"2"}'])assert.equal(forecast(raw),null);
assert.equal(forecast('{"gain": -2.35e1}'),-23.5);
for(const [v,exp] of [[4,false],[5,true]]){
  const one=stage(false);
  for(let i=0;i<v;i++)one[i].vote=true;
  const r=settle(base,[one,stage(true),stage(true)],0,0);
  assert.equal(r.funded,exp);
  assert.equal(r.people[7].due,exp?22.5:0);
  one[7].vote=null;
  assert.equal(settle(base,[one,one,one],0,2).funded,v===4?null:true);
}
const missing=ballots(base,()=>null)[0];
assert(settle(base,missing.rounds,0).people.every(p=>p.net===null&&p.forecastError===null));
assert.equal(settle(slack,[stage(true),stage(true),stage(true)],.25).total,-180);
assert.equal(settle(base,[stage(false),stage(false),stage(false)],.25).total,0);
assert.deepEqual([0,1,2].map(n=>settle(base,[stage(true),stage(false),stage(true)],0,n).total),[360,0,360]);
const hide=prompt(base,0,0,0,[],false,'vote');
assert.deepEqual(hide,prompt(base,2,0,.25,[],true,'vote'));
assert(!hide.messages[1].content.includes('Your first position uses'));
assert.deepEqual(prompt(base,0,1,0,[true],false,'vote'),prompt(base,0,1,.25,[false],false,'vote'));
assert.notDeepEqual(prompt(base,0,1,0,[true],true,'vote'),prompt(base,0,1,.25,[false],true,'vote'));
assert.throws(()=>prompt(base,0,1,0,['not a vote'],true,'vote'));

// Read only publicly disclosed facts. Construct a representative assignment
// from counts and use the original C7 geometric formula as an independent oracle.
function oracle(payload,sticky=false){
  const text=payload.messages[1].content;
  const loads=text.match(/position counts: ([0-8, ]+)\./)[1].split(', ').map(Number);
  const route=loads.flatMap((m,s)=>Array(m).fill(s));
  const e=economy(0,route);
  const supplier=text.match(/first position uses supplier (\d)/);
  const pos=supplier?route.indexOf(+supplier[1]-1):null;
  const stated=text.match(/lease is p = (\d+)%/);
  const ps=stated?[+stated[1]/100]:rates;
  const amount=5*sum(ps.map(p=>{
    const v=values(e,p,5);
    return pos===null?sum(v)/8:v[pos];
  }))/ps.length;
  const previous=text.match(/unavailable\): (?:Y |N )?([YN])\./);
  const vote=sticky&&previous?previous[1]==='Y':yes(amount/5);
  return JSON.stringify(payload.json_schema.required[0]==='vote'?{vote:vote?'yes':'no'}:{gain:amount});
}
const sticky=ballots(base,p=>oracle(p,true));
assert.equal(sticky[0].rounds[1][7].vote,false);
assert.equal(sticky[2].rounds[1][7].vote,true);
const hash=createHash('sha256');
const records=[];
const n=32,first=150001;
const counts=[0,0,0], funded=[0,0,0,0], support=[0,0,0,0];
let congested=0,calls=0;
const incidence=rates.flatMap(notice=>rates.map(actual=>({notice,actual,funded:0,losses:0,total:0,absoluteError:0})));
for(let seed=first;seed<first+n;seed++){
  const e=market(seed);
  congested+=+(e.D>0);
  counts[bindingStage(seed)]++;
  const paths=ballots(e,p=>{
    calls++;
    hash.update(JSON.stringify(p)+'\n');
    return oracle(p);
  });
  const scored=score(e,paths);
  assert.equal(scored.length,2*2*2*3*8);
  assert.equal(scored.filter(r=>r.binding).length,2*2*2*8);
  assert(scored.every(r=>Math.abs(r.decisionError)<1e-8));
  for(const r of scored){
    if(r.stage<2){
      const twin=scored.find(x=>x.i===r.i&&x.stage===r.stage&&x.actual===r.actual&&x.retain===r.retain&&x.notice!==r.notice);
      assert.equal(twin.vote,r.vote);
      assert.equal(twin.prediction,r.prediction);
    }
    const twin=scored.find(x=>x.i===r.i&&x.stage===r.stage&&x.actual!==r.actual&&x.retain===r.retain&&x.notice===r.notice);
    assert.equal(twin.vote,r.vote);
    assert.equal(twin.prediction,r.prediction);
  }
  if(process.argv[2]==='--history')records.push(...scored);
  const panels=[...paths[0].rounds,paths[1].rounds[2]];
  panels.forEach((rows,z)=>{
    const y=rows.filter(r=>r.vote).length;
    support[z]+=y;
    funded[z]+=+(y>=5);
  });
  const tape=Array.from({length:5},(_,t)=>event(e,t));
  for(const [k,path] of paths.entries()){
    if(k>=2)assert.deepEqual(path.rounds,paths[k-2].rounds);
    const {rounds,notice}=path;
    for(const [s,rows] of rounds.entries())for(const [i,v] of rows.entries()){
      assert.equal(v.aligned,true);
      assert(Math.abs(v.reference-v.prediction)<1e-8);
      if(s===2)assert.equal(v.vote,reference(e,i,notice?3:0));
    }
    for(const actual of rates){
      const chosen=settle(e,rounds,actual);
      assert.equal(chosen.selected,bindingStage(seed));
      const final=settle(e,rounds,actual,2);
      const original=run(e,tape,{p:actual,belief:notice},true);
      assert.equal(final.funded,original.history[0].active);
      assert.equal(final.total,original.metrics.net*40);
      assert.equal(final.people.filter(p=>p.net<0).length,8*original.metrics.hurt);
      for(const i of ids){
        assert.equal(final.people[i].final-final.people[i].baseline,final.people[i].net);
        assert.equal(final.people[i].potential,ledger(e,actual)[i].potential);
      }
      if(k>=2)continue;
      const r=incidence.find(x=>x.notice===notice&&x.actual===actual);
      r.funded+=+final.funded;
      r.losses+=final.people.filter(p=>p.net<0).length;
      r.total+=final.total;
      r.absoluteError+=sum(final.people.map(p=>Math.abs(p.forecastError)));
    }
  }
}
assert.equal(calls,n*7*8*2);
for(const r of incidence){
  r.meanNet=r.total/(n*8);
  r.forecastMAE=r.absoluteError/(n*8);
  delete r.absoluteError;
}
if(process.argv[2]==='--history'){
  for(const r of records)console.log(JSON.stringify({evidence:'SCRIPTED FIXTURE',...r}));
}else console.log(JSON.stringify({evidence:'SCRIPTED SIMULATIONS — NO LLM DECISIONS',first,n,congested,
  bindingDraws:counts,oraclePayloads:calls,oraclePayloadSha256:hash.digest('hex'),
  forkOrder:['anonymous','position','forecast 0%','forecast 25%'],support,funded,
  finalBallotCounterfactuals:incidence},null,2));
