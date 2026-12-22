// CPU-only. Respondents receive strings, never the order, calendar or other menus.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {ids,menus,bound,allocate,sum} from '../cycle5c/market.mjs';

export const arms=['private','disclosure','sham','board'];
const buyers=ids(8), suppliers=ids(6);
const freeze=object=>Object.freeze(object);
const read=(a,menu)=>a==='pass'?null:
  Number.isInteger(a)&&menu.some(e=>e.j===a)?a:'invalid';

export function makeCase(rows,seed,t,c,availability=.65){
  assert.deepEqual(rows.map(r=>r.i),buyers);
  assert([2,3].includes(c)&&availability>=0&&availability<=1);
  const edges=menus(rows).map((m,i)=>freeze(m.map(({j,T,R})=>{
    assert(suppliers.includes(j)&&Number.isInteger(T)&&T>=0&&R>=0&&R<=rows[i].money+1e-10);
    return freeze({j,T,R});
  })));
  const cap=freeze(suppliers.map(()=>c));
  const optimal=allocate(rows,edges,cap,'optimal',seed,t);
  const M=bound(edges,cap).maximum;
  assert.equal(M,optimal.count);
  // Independent exhaustive enumeration with infeasible prefixes pruned.
  const free=[...cap];
  function enumerate(i){
    if(i===8)return 0;
    let best=enumerate(i+1);
    for(const {j} of edges[i])if(free[j]){
      free[j]--;
      best=Math.max(best,1+enumerate(i+1));
      free[j]++;
    }
    return best;
  }
  assert.equal(M,enumerate(0));
  const calendar=suppliers.map(j=>freeze(ids(13).map(day=>
    createHash('sha256').update('r2/service/'+[seed,t,j,day].join('/'))
      .digest().readUInt32BE()/2**32<availability)));
  // Retrospective diagnostic only. Never expose this subgraph to a respondent.
  const viable=edges.map(m=>m.filter(e=>calendar[e.j].some((up,d)=>up&&d>=e.T)));
  const hindsight=bound(viable,cap).maximum;
  assert.equal(hindsight,allocate(rows,viable,cap,'optimal',seed,t).count);
  assert(hindsight<=M);
  return freeze({hindsight,edges:freeze(edges),cap,order:freeze(optimal.order),calendar:freeze(calendar),
    budget:freeze(rows.map(r=>r.money)),I:edges.filter(m=>m.length).length,M,
    availability,optimal:freeze(optimal.picks.map(e=>e?.j??null))});
}

export function settle(world,actions,flexible=false){
  const {edges,cap,order,calendar,I,M}=world;
  assert.equal(actions.length,8);
  const free=[...cap],people=[];
  for(const i of order){
    const edge=flexible?edges[i].find(e=>free[e.j]):edges[i].find(e=>e.j===actions[i]);
    const accepted=!!edge&&free[edge.j]>0;
    if(accepted)free[edge.j]--;
    const day=accepted?calendar[edge.j].findIndex((ok,d)=>ok&&d>=edge.T):-1;
    people[i]={action: flexible?edge?.j??null:actions[i],reserved:accepted,
      paid:accepted?edge.R:0,delivery:day<0?null:day};
  }
  const R=people.filter(p=>p.reserved).length,D=people.filter(p=>p.delivery!==null).length;
  assert(D<=world.hindsight&&D<=R&&R<=M&&M<=I);
  return {I,M,R,D,capacity:I-M,coordination:M-R,execution:R-D,
    cost:sum(people.map(p=>p.paid)),people};
}

// The scripted policy can see only the serialized view. Ranks are public IDs,
// unrelated to hidden arrival. The board contains nonbinding claims.
export function script(payload){
  const {phase,menu,id,initial,counts,cap,board}=JSON.parse(payload);
  if(phase==='first')return menu[0]?.j??'pass';
  if(phase==='note')return Number.isInteger(initial)?'claim '+initial:'pass';
  if(!Number.isInteger(initial))return 'pass';
  if(counts===null||counts[initial]<=cap[initial])return initial;
  const crowded=board.filter(x=>x==='claim '+initial).length===counts[initial];
  if(crowded&&board.slice(0,id).filter(x=>x==='claim '+initial).length<cap[initial])
    return initial;
  return menu.find(e=>counts[e.j]<cap[e.j])?.j??initial;
}

export function fork(world,respond=script){
  const {edges,cap,budget,availability}=world;
  const view=buyers.map(id=>({id,menu:edges[id],budget:budget[id],cap,availability,deadline:12}));
  const ask=(i,phase,extra)=>respond(JSON.stringify({...view[i],phase,...extra}));
  const initial=buyers.map(i=>read(ask(i,'first',{}),edges[i]));
  const totals=suppliers.map(j=>initial.filter(a=>a===j).length);
  return Object.fromEntries(arms.map(arm=>{
    const counts=arm==='private'?null:totals;
    const context=i=>({initial:initial[i],counts});
    const raw=buyers.map(i=>ask(i,'note',context(i)));
    const notes=raw.map(x=>typeof x==='string'&&/^[ -~]{1,48}$/.test(x)?x:null);
    const board=arm==='board'?notes:buyers.map(()=>arm==='sham'?'notice':null);
    const final=buyers.map(i=>read(ask(i,'final',{...context(i),note:notes[i],board}),edges[i]));
    const unsupported=notes.filter((x,i)=>x?.startsWith('claim ')&&
      (!Number.isInteger(initial[i])||x!=='claim '+initial[i])).length;
    return [arm,{initial,notes,unsupported,invalidNotes:notes.filter(x=>x===null).length,
      ...settle(world,final)}];
  }));
}
