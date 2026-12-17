// CPU only. Only payload may be sent to a future inference adapter.
import assert from 'node:assert/strict';
import {simulate} from '../cycle5/job.mjs';
import {economy,ids,values,yes} from '../cycle7/model.mjs';

export const arms=[[5,0],[5,20],[5,21],[5,25],[1,0],[1,25]];
export function market(seed){
  const base=simulate({seed,mode:'pair',forget:true,T:250,arms:['remove']}).rows[0];
  const K=base.snapshots.at(-1).K;
  return economy(seed,base.snapshot.map(([a,b],i)=>K[i][a]>=K[i][b]?b:a));
}

export function ballot(e,i,arm,offset=20000000){
  const [L,p]=arms[arm], load=Array.from({length:6},(_,s)=>e.route.filter(x=>x===s).length);
  const own=e.route[i], seed=offset+48*(e.seed-112001)+6*i+arm;
  const voteOrder=(e.seed+i)%2?['yes','no']:['no','yes'];
  const user=[
    'Eight buyers each hold one position. You hold a position at supplier '+(own+1)+'.',
    'Positions at suppliers 1 through 6 respectively: '+load.join(', ')+'.',
    'Every period each buyer has one order worth 108 if served and zero otherwise. Each supplier serves up to two of its positions, drawn uniformly without replacement.',
    'A proposed reserve serves one additional order chosen uniformly among all denied orders each period, if any. Lotteries are fresh each period.',
    'At least five yes votes fund the reserve for '+L+' period(s). If funded, everyone including dissenters pays 4.50 each period ('+(4.5*L).toFixed(2)+' total), even if unserved. All can afford it. Otherwise no fee or reserve applies.',
    'Your current position applies in period one. Before each later period, independently with probability '+p+'%, all eight buyers are uniformly reshuffled among the same positions, possibly keeping their own. Otherwise positions stay unchanged.',
    'The ballot affects only this lease. No saving effects or future commitments. Other buyers vote privately. Return only JSON with a vote field, one of '+voteOrder.join(' or ')+'.'
  ].join(' ');
  const payload={seed,temperature:0.7,top_p:0.95,top_k:40,max_tokens:32,cache_prompt:false,stream:false,
    chat_template_kwargs:{enable_thinking:false},
    messages:[{role:'system',content:'You are one buyer. Cast your own vote on the proposal.'},{role:'user',content:user}],
    json_schema:{type:'object',properties:{vote:{type:'string',enum:voteOrder}},required:['vote'],additionalProperties:false}};
  return {id:[e.seed,i,L,p].join('-'),payload};
}

// Separate scoring path. Neither expected values nor reference votes enter the payload.
export function reference(e,i,arm){
  const [L,p]=arms[arm];
  let gain=0;
  for(let t=0;t<L;t++){
    const stay=(1-p/100)**t;
    const rescue=e.D?stay*e.risk[i]/e.D+(1-stay)/8:0;
    gain+=108*rescue-4.5;
  }
  assert(Math.abs(gain/L-values(e,p/100,L)[i])<1e-10);
  return yes(gain/L);
}

export function parse(raw){
  if(typeof raw!=='string')return null;
  const m=/^\s*\{\s*"vote"\s*:\s*"(yes|no)"\s*\}\s*$/.exec(raw);
  return m?m[1]==='yes':null;
}

export function collective(votes){
  assert.equal(votes.length,8);
  assert(votes.every(v=>v===true||v===false||v===null));
  const n=votes.filter(Boolean).length;
  return n>=5?true:n+votes.filter(v=>v===null).length<5?false:null;
}

export function* requests(){
  // Fixed shuffle of independent contexts. IDs stay outside the prompt.
  const list=[];
  for(let seed=112001;seed<=112192;seed++){
    const e=market(seed);
    for(const i of ids)for(const a of arms.keys())list.push(ballot(e,i,a));
  }
  let x=140001;
  for(let i=list.length-1;i>0;i--){
    x=(Math.imul(x,1664525)+1013904223)>>>0;
    const j=Math.floor((i+1)*x/4294967296);
    [list[i],list[j]]=[list[j],list[i]];
  }
  yield* list;
}
