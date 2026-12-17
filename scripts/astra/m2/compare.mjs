// CPU comparator. Accept an explicit record for every request, including missing votes.
import assert from 'node:assert/strict';
import {arms,market,reference,collective,parse,ballot} from './ballot.mjs';
import {ids} from '../cycle7/model.mjs';

export function compare(records){
  const responses=new Map();
  for(const {id,raw} of records){
    assert(!responses.has(id),'Duplicate receipt');
    responses.set(id,parse(raw));
  }
  assert.equal(responses.size,9216);
  const metrics=arms.map(()=>({funded:0,unknown:0,valid:0,agree:0,secureYes:0,secureValid:0}));
  const contrast={funding:[],threshold:[],short:[]};
  const bounds=x=>x===null?[0,1]:[+x,+x];
  const difference=([a,b],[c,d])=>[a-d,b-c];
  const mean=x=>x.reduce((a,b)=>a+b,0)/x.length;
  for(let seed=112001;seed<=112192;seed++){
    const e=market(seed);
    const outcomes=arms.map((_,a)=>{
      const m=metrics[a],secure=[];
      const votes=ids.map(i=>{
        const {id}=ballot(e,i,a);
        assert(responses.has(id),'Missing receipt');
        const v=responses.get(id);
        if(v!==null){m.valid++;m.agree+=+(v===reference(e,i,a));}
        if(e.D&&!e.risk[i]){
          secure.push(bounds(v));
          if(v!==null){m.secureValid++;m.secureYes+=+v;}
        }
        return v;
      });
      const f=collective(votes);
      m.funded+=+(f===true);m.unknown+=+(f===null);
      return {fund:bounds(f),safe:secure.length?[0,1].map(k=>mean(secure.map(s=>s[k]))):null};
    });
    contrast.funding.push(difference(outcomes[3].fund,outcomes[0].fund));
    if(outcomes[0].safe){
      contrast.threshold.push(difference(outcomes[2].safe,outcomes[1].safe));
      contrast.short.push(difference(outcomes[5].safe,outcomes[4].safe));
    }
  }
  const paired={};
  for(const [key,pairs] of Object.entries(contrast)){
    const n=pairs.length;
    const limits=[0,1].map(k=>{
      const x=pairs.map(p=>p[k]),estimate=mean(x);
      const se=Math.sqrt(mean(x.map(v=>(v-estimate)**2))/(n-1));
      return {estimate,se,limit:estimate+(k?1:-1)*2.43*se};
    });
    paired[key]={n,limits};
  }
  return {arms,metrics,paired};
}
