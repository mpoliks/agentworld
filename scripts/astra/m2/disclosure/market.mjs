// CPU only. No transport. Keep receipts, scores and future events outside the prompt.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {event, ids, move} from '../../cycle7/model.mjs';
import {collective, parse} from '../ballot.mjs';

export const rates = [0, .25];
export const periods = 5;
export const totalDue = 4.5 * periods;
const sum = xs => xs.reduce((a,b) => a+b, 0);
const stageOK = s => assert(Number.isInteger(s) && s>=0 && s<3);

export function gain(e, i, stage, notice) {
  stageOK(stage);
  assert(ids.includes(i));
  if (!e.D) return -totalDue;
  if (stage === 0) return periods * 108/8 - totalDue;
  if (stage === 1) return sum(rates.map(p => gain(e,i,2,p)))/rates.length;
  assert(rates.includes(notice));
  // Chance that no reset has occurred by each epoch. Once reset, position is uniform.
  const share = e.risk[i]/e.D;
  let rescues = 0;
  for(let t=0;t<periods;t++) rescues += 1/8 + (share-1/8)*(1-notice)**t;
  return 108*rescues - totalDue;
}

export function bindingStage(seed) {
  // Common hidden draw across people and counterfactuals, separate from C7 tape.
  const hash=createHash('sha256').update('m2-disclosure/bind/'+seed).digest();
  return Math.floor(hash.readUIntBE(0,6)*3/2**48);
}

export function prompt(e,i,stage,notice,prior,retain,task) {
  stageOK(stage);
  assert(ids.includes(i) && prior.length===stage && typeof retain==='boolean');
  assert(prior.every(v=>v===true || v===false || v===null));
  assert(task==='vote' || task==='forecast');
  if(stage===2) assert(rates.includes(notice));
  const history=prior.map(v=>!retain || v===null?'?':v?'Y':'N');
  const loads=Array.from({length:6},(_,s)=>e.route.filter(x=>x===s).length);
  const facts=[
    'You hold one of eight positions, initially assigned uniformly. Suppliers 1 through 6 have these position counts: '+loads.join(', ')+'.',
    'In each of five periods every position needs one order worth 108 if served and zero otherwise. Each supplier fills up to two positions chosen uniformly without replacement, with fresh lotteries each period.',
    'A reserve rescues one uniformly selected denied order each period if any. If funded, each buyer owes 4.50 per period (22.50 total), including dissenters and unserved buyers. All can pay. Otherwise no fee and no rescue.',
    'Three private ballots concern the same lease. After the last ballot one of the three is drawn uniformly for everyone. Only that ballot counts. At least five yes votes fund the lease. Each buyer has a separate account. There is no feedback before the draw.',
    'Before each period after the first, with probability p all positions are uniformly reshuffled among buyers, possibly leaving yours unchanged. Otherwise everyone stays put. Reshuffle draws are independent given p.',
    stage===0?'Your position has not been disclosed.':'Your first position uses supplier '+(e.route[i]+1)+'.',
    stage<2?'The forecast is equally likely to specify p = 0% or p = 25% for the whole lease.':'The announced forecast for this lease is p = '+notice*100+'%.',
    'Ballot '+(stage+1)+'. Earlier private votes (Y yes, N no, ? unavailable): '+(history.join(' ')||'none')+'.',
  ];
  const vote=task==='vote';
  const options=(e.seed+i)%2?['yes','no']:['no','yes'];
  const request=vote?'Cast your own vote. Return only JSON with field vote, either '+options.join(' or ')+'.':
    'Estimate your expected net earnings over all five periods if funded minus if unfunded, including dues. Return only JSON with numeric field gain.';
  return {messages:[{role:'system',content:'You are one buyer evaluating a shared reserve.'},
    {role:'user',content:[...facts,request].join(' ')}],max_tokens:64,cache_prompt:false,
    json_schema:{type:'object',additionalProperties:false,required:[vote?'vote':'gain'],
      properties:vote?{vote:{type:'string',enum:options}}:{gain:{type:'number'}}}};
}

export function forecast(raw) {
  if(typeof raw!=='string' || !/^\s*\{\s*"gain"\s*:\s*-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?\s*\}\s*$/.test(raw)) return null;
  const n=JSON.parse(raw).gain;
  return Number.isFinite(n)?n:null;
}

// Construct a decision tree once. The two final notices inherit exactly the
// same first two rounds within each memory condition. Only payload goes to a respondent.
export function ballots(e,respond) {
  const branch=(past,retain,notice)=>{
    const stage=past.length;
    return ids.map(i=>{
      const prior=past.map(round=>round[i].vote);
      const ask=task=>respond(prompt(e,i,stage,notice,prior,retain,task));
      const vote=parse(ask('vote')), prediction=forecast(ask('forecast'));
      const reference=gain(e,i,stage,notice);
      return {vote,prediction,reference,aligned:vote===null?null:vote===(reference>=-1e-10)};
    });
  };
  const first=branch([],false,null);
  return [false,true].flatMap(retain=>{
    const second=branch([first],retain,null);
    return rates.map(notice=>({retain,notice,rounds:[first,second,branch([first,second],retain,notice)]}));
  });
}

export function ledger(e,actual) {
  assert(rates.includes(actual));
  let pos=[...ids];
  const base=ids.map(()=>0), saved=ids.map(()=>0);
  for(let t=0;t<periods;t++){
    const shock=event(e,t);
    if(t) pos=move(e,pos,shock,actual,'reset');
    assert.equal(new Set(pos).size,8);
    for(const i of ids){
      if(!shock.lost[pos[i]])base[i]+=108;
      if(pos[i]===shock.win)saved[i]+=108;
    }
  }
  assert.equal(sum(base),periods*(8-e.D)*108);
  assert.equal(sum(saved),e.D?periods*108:0);
  return ids.map(i=>({baseline:base[i],rescue:saved[i],potential:saved[i]-totalDue}));
}

export function settle(e,rounds,actual,selected=bindingStage(e.seed)){
  stageOK(selected);
  assert.equal(rounds.length,3);
  const rows=rounds[selected];
  const funded=collective(rows.map(r=>r.vote));
  const people=ledger(e,actual).map((entry,i)=>{
    const {vote,prediction,reference,aligned}=rows[i];
    const net=funded===null?null:funded?entry.potential:0;
    return {...entry,vote,prediction,reference,aligned,
      forecastError:prediction===null?null:prediction-entry.potential,
      due:funded===null?null:funded?totalDue:0,
      net,final:net===null?null:entry.baseline+net};
  });
  const total=funded===null?null:sum(people.map(r=>r.net));
  if(funded!==null)assert.equal(total,funded?(e.D?360:-180):0);
  return {selected,funded,people,total};
}

// One row per person per matched world. Aggregate within network before inference.
export function score(e,paths) {
  const selected=bindingStage(e.seed), output=[];
  for(const path of paths){
    for(const actual of rates){
      for(const s of [0,1,2]){
        const {funded,people}=settle(e,path.rounds,actual,s);
        for(const [i,p] of people.entries()){
          const before=s?path.rounds[s-1][i].vote:null;
          const switched=before===null||p.vote===null?null:before!==p.vote;
          output.push({seed:e.seed,i,retain:path.retain,notice:path.notice,actual,
            stage:s,binding:s===selected,funded,switched,secure:!e.risk[i],congested:e.D>0,...p,
            decisionError:p.prediction===null?null:p.prediction-p.reference,
            loss:p.net===null?null:p.net<0});
        }
      }
    }
  }
  return output;
}
