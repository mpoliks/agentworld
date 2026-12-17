// Cycle 4. All costs in effort units. Transfer prices affect private choices only.
export const buyers=8, sources=6, ready=.65, lapse=.15;
export const sum=a=>a.reduce((x,y)=>x+y,0);
export const mean=a=>sum(a)/a.length;
const ids=n=>Array.from({length:n},(_,i)=>i);
export const sellers=ids(sources), agents=ids(buyers);
function mix(x){
 x=Math.imul(x^(x>>>16),0x7feb352d);
 x=Math.imul(x^(x>>>15),0x846ca68b);
 return (x^(x>>>16))>>>0;
}
// Counter addresses, with distinct streams for each kind of shock.
export function u(seed,t,event,i=0,j=0){
 return mix(mix(seed ^ 0x80000000)^mix((((t*32+event)*16+i)*16+j)>>>0))/4294967296;
}
export function tape(seed){
 return ids(161).map(t=>({seed,
  up:sellers.filter(j=>u(seed,t,1,0,j)<ready),
  order:agents.map(i=>[...sellers].sort((a,b)=>u(seed,t,2,i,a)-u(seed,t,2,i,b))),
  risk:agents.map(i=>sellers.map(j=>u(seed,t,3,i,j))),
  fail:u(seed,t,4),repair:u(seed,t,5),severity:u(seed,t,6)
 }));
}
export function evolve(start,priority,risk,seller,keep,build){
 const protectedLinks=[...start].sort((a,b)=>(b===seller)-(a===seller)||priority.indexOf(a)-priority.indexOf(b)).slice(0,keep);
 const end=start.filter(j=>protectedLinks.includes(j)||risk[j]>=lapse);
 if(build!==null)end.push(build);
 if(new Set(end).size!==end.length||end.length>sources)throw Error('link conservation');
 return end;
}
export const defaultRisk={belief:.05,repair:.2,severe:.5,horizon:120,discount:.93,averse:false,rule:'free'};
const binomial=[ [1] ];
for(let n=1;n<=6;n++){
 const a=binomial[n-1];
 binomial.push(ids(n+1).map(j=>(a[j]||0)*lapse+(a[j-1]||0)*(1-lapse)));
}
function transitions(h,r,s){return [[1-h,h*(1-s),h*s],[r,1-r,0],[r,0,1-r]]}
const pos=(e,k)=>e*7+k;
const signal=(k,e,z)=> [Math.pow(.35,6),Math.pow(.35,k)-Math.pow(.35,6),1-Math.pow(.35,k)][z];
// z=0 offline suppliers, z=1 only noncontacts online, z=2 direct option online.
function actions(k,e,z,rule){
 const options=[];
 for(let route of ['direct','broker','idle']){
  if(route==='direct'&&z!==2||route==='broker'&&(e||!z))continue;
  const direct=+(route==='direct'), sale=+(route!=='idle');
  for(let keep=direct;keep<=k;keep++)for(let build=0;build<=+(k<6);build++){
   if(!e&&rule==='abandon'&&(keep>direct||build))continue;
   if(!e&&rule==='reserve'&&keep+build<1)continue;
   const setup=[5,3,8][e]*build;
   const effort=4*sale+3*direct+keep-direct+setup;
   if(effort>10)continue;
   const w=18*sale-effort, cash=w-2*sale-Number(route==='broker');
   options.push({route,keep,build,effort,setup,w,cash,sale,probs:binomial[k-keep]});
  }
 }
 return options;
}
function next(v,mat,e,a){
 let n=0;
 for(let f=0;f<3;f++)if(mat[e][f]){
  let x=0;
  for(let j=0;j<a.probs.length;j++)x+=a.probs[j]*v[pos(f,a.keep+a.build+j)];
  n+=mat[e][f]*x;
 }
 return n;
}
export function solve(settings={}){
 const c={...defaultRisk,...settings}, mat=transitions(c.belief,c.repair,c.severe);
 const states=ids(21).map(s=>ids(3).map(z=>actions(s%7,Math.floor(s/7),z,c.rule)));
 let v=ids(21).map(()=>0);
 const table=[null];
 for(let left=1;left<=c.horizon;left++){
  const choices=[], nv=[];
  for(let s=0;s<21;s++){
   const k=s%7,e=Math.floor(s/7);
   choices[s]=[];nv[s]=0;
   for(let z=0;z<3;z++){
    let best=-Infinity, decision;
    for(const a of states[s][z]){
     const util=c.averse?-Math.exp(-.18*a.cash):a.cash;
     const q=util+c.discount*next(v,mat,e,a);
     if(q>best+1e-10||Math.abs(q-best)<1e-10&&a.keep>decision.keep){best=q;decision=a}
    }
    choices[s].push(decision);
    nv[s]+=signal(k,e,z)*best;
   }
  }
  v=nv;table.push(choices);
 }
 return {c,table};
}
export function expected(policy,h,repair=.2,severe=.5){
 const {c,table}=policy;
 const mat=transitions(h,repair,severe);
 let vector=[new Float64Array(21),new Float64Array(21),new Float64Array(21),new Float64Array(21)];
 for(let left=1;left<=120;left++){
  const nv=vector.map(()=>new Float64Array(21));
  for(let s=0;s<21;s++){
   const e=Math.floor(s/7),k=s%7;
   for(let z=0;z<3;z++){
    const a=table[Math.min(left,c.horizon)][s][z], p=signal(k,e,z);
    if(!p)continue;
    const flow=[a.w,a.cash,c.averse?-Math.exp(-.18*a.cash):a.cash,a.sale];
    for(let i=0;i<4;i++)nv[i][s]+=p*(flow[i]+(i===2?c.discount:1)*next(vector[i],mat,e,a));
   }
  }
  vector=nv;
 }
 const [w,cash,objective,units]=vector.map(v=>v[2]);
 return {w,cash,objective,units};
}
export function riskRun(shocks,policy,h,repair=.2,severe=.5,manual=null){
 const {c,table}=policy;
 const links=shocks[0].order.map(o=>o.slice(0,2)), frames=[];
 let e=0;
 for(let t=1;t<=120;t++){
  const f=shocks[t];
  if(t>1)e=e?(f.repair<repair?0:e):(f.fail<h?(f.severity<severe?2:1):0);
  if(manual)e=manual(t,e);
  const rows=agents.map(i=>{
   const start=links[i], order=f.order[i], active=order.filter(j=>f.up.includes(j));
   const direct=active.find(j=>start.includes(j));
   const z=direct!==undefined?2:active.length?1:0;
   const a=table[Math.min(121-t,c.horizon)][pos(e,start.length)][z];
   const seller=a.route==='direct'?direct:a.route==='broker'?active[0]:null;
   const build=a.build?order.find(j=>!start.includes(j)):null;
   const end=evolve(start,order,f.risk[i],a.route==='direct'?seller:null,a.keep,build);
   links[i]=end;
   return {start,end,seller,route:a.route,w:a.w,cash:a.cash,paid:a.w-a.cash,effort:a.effort,setup:a.setup,
    maintenance:a.keep-Number(a.route==='direct'),ready:+(direct!==undefined)};
  });
  frames.push({t,e,up:f.up,rows});
 }
 return frames;
}

export const arms=['retain','loseA','loseB','entrant','clone','remove','publish','local','commons','rebuild','never'];
export const architectures=['standard','fragmented','lean'];
// Passive independent provider audits. Records live for six rounds.
// Query costs and infrastructure work are charged even if a service is shared.
export function networkRun(shocks,policy,arm,arch='standard',entry=21,exit=101,transfer=false){
 if(!arms.includes(arm)||!architectures.includes(arch))throw Error('unknown regime');
 const links=shocks[0].order.map(o=>o.slice(0,2));
 const books={A:Array(6).fill(-99),B:Array(6).fill(-99),C:Array(6).fill(-99)};
 const frames=[];
 let file=[],organized=false;
 const lean=arch==='lean', translation=arch==='fragmented'?2:0;
 for(let t=1;t<=160;t++){
  const f=shocks[t], after=t>=exit, entered=t>=entry&&arm!=='never';
  let names=entered?['A','B']:[];
  let shared=false,local=false,publish=false;
  if(after&&entered){
   publish=['publish','local','commons','rebuild'].includes(arm)||transfer;
   if(arm==='loseA')names=['B'];
   if(arm==='loseB')names=['A'];
   if(arm==='entrant')names=['C','B'];
   if(['remove','publish','local','commons','rebuild'].includes(arm))names=[];
   if(t===exit&&publish)file=sellers.filter(j=>Math.max(books.A[j],books.B[j])>0);
   local=arm==='local';
   shared=arm==='commons'||(arm==='rebuild'&&organized);
  }
  let overhead=0;
  if(publish&&t===exit)overhead+=file.length*(lean?.125:1+translation);
  for(const name of names){
   const code={A:7,B:8,C:9}[name];
   for(const j of sellers)if(u(shocks[0].seed,t,code,0,j)<.18)books[name][j]=t;
   overhead+=1; // one auditing/compute shift per active operator
  }
  const records=Object.fromEntries(names.map(n=>[n,sellers.filter(j=>books[n][j]>t-6)]));
  if(shared){
   overhead+=lean?.5:2+translation;
   records.open=file;
  }
  const routing=Object.keys(records);
  const h=t<81?0:3;
  const votes=agents.map(i=>{
   // Expected extra reachable orders, no prediction of current availability.
   const k=links[i].length, reach=new Set([...links[i],...file]).size;
   return 9*(.35**k-.35**reach)>(lean?.125:(2+translation)/4);
  });
  const willBuild=after&&arm==='rebuild'&&!organized&&votes.filter(Boolean).length>=4;
  if(willBuild)overhead+=lean?2:8+file.length*translation;
  const rows=agents.map(i=>{
   const start=links[i],k=start.length,order=f.order[i], active=order.filter(j=>f.up.includes(j));
   const direct=active.find(j=>start.includes(j));
   let route=direct===undefined?'idle':'direct',seller=direct??null;
   let effort=seller===null?0:7,fee=0;
   const offers=routing.filter(n=>active.some(j=>records[n].includes(j)));
   if(offers.length&&(seller===null||h+1<3)){
    const name=offers[Math.floor(u(shocks[0].seed,t,10,i)*offers.length)];
    seller=active.find(j=>records[name].includes(j));
    route=name==='A'&&after&&arm==='clone'?'clone':name;
    fee=name==='open'?0:1;
    effort=4+(name==='open'?3:h);
   }
   if(local&&seller===null){
    // Pay to scan a static list, including fruitless checks. No central routing.
    for(const j of order.filter(j=>file.includes(j))){
     const test=lean?.1:.45;
     if(effort+test+4+3+translation>10)break;
     effort+=test;
     if(active.includes(j)){seller=j;route='search';effort+=4+3+translation;break}
    }
   }
   const used=Number(route==='direct'), access=routing.length>0||local;
   let target=2;
   if(access){
    // A precaution heuristic using the full-service policy as a lookup.
    const action=policy.table[policy.c.horizon][k][direct!==undefined?2:active.length?1:0];
    target=action.keep+action.build;
   }
   if(policy.c.rule==='reserve')target=Math.max(target,1);
   if(policy.c.rule==='abandon'&&access)target=0;
   const keep=Math.max(used,Math.min(k,target,used+Math.floor(10-effort+1e-8)));
   effort+=keep-used;
   let build=null,setup=0;
   if(k<target&&k<6){
    const listed=order.find(j=>file.includes(j)&&!start.includes(j));
    setup=listed===undefined?5:(lean?.5:2+translation);
    if(effort+setup<=10){build=listed??order.find(j=>!start.includes(j));effort+=setup}
    else setup=0;
   }
   const end=evolve(start,order,f.risk[i],used?seller:null,keep,build);
   links[i]=end;
   if(effort>10.00001||seller!==null&&!active.includes(seller))throw Error('infeasible route');
   const paid=2*Number(seller!==null)+fee;
   const w=18*Number(seller!==null)-effort-overhead/buyers;
   return {start,end,seller,route,w,cash:w-paid,paid,effort,setup,maintenance:keep-used,ready:+(direct!==undefined)};
  });
  frames.push({t,up:f.up,rows,records,file,overhead,shared,willBuild,votes:arm==='rebuild'&&after?votes:[]});
  organized=organized||willBuild;
 }
 return frames;
}
