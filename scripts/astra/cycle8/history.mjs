import {ids,sum} from './static.mjs';
function u(s,t,k){
 let x=Math.imul(s,0x85ebca6b)^Math.imul(t+1,0x27d4eb2d)^Math.imul(k+1,0x9e3779b9);
 x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);
 return ((x^(x>>>16))>>>0)/4294967296;
}
export function origin(seed){
 return {seed,n:3+Math.floor(6*u(seed,0,500)),p:.12+.40*u(seed,0,501)};
}
export const menu={
 bare:{},none:{rule:'none'},always:{rule:'always'},deep:{d:4},deepFlat:{d:4,b:1},
 buffer:{buf:2},stock:{buf:8},bufferNone:{buf:2,rule:"none"},splitNone:{buf:2,plants:4,rule:"none"},isolate:{safe:8},deepStock:{buf:2,d:4},
 substitute:{alt:1},flex:{alt:.5},special:{safe:2},split:{plants:4},
 splitStock:{plants:4,buf:2},commonStock:{plants:4,buf:2,common:true},rewire:{offset:3},private:{invest:true},
 cheap:{invest:true,build:3},dear:{invest:true,build:30},
 combined:{buf:2,d:4,plants:4,alt:.25,invest:true},
 combinedNone:{buf:2,d:4,plants:4,alt:.25,invest:true,rule:'none'}
};
// Production order, pipeline, sales, settlement. Nominal counts intermediate
// and final sales plus insurance and leases. Physical input is expensed once.
export function simulate(o,T,opts={},capture=false){
 const {seed,n,p}=o;
 const {d=1,b=.94,buf=0,alt=0,plants=1,safe=0,rule='vote',invest=false,build=9,offset=0}=opts;
 const lanes=ids.map(i=>{const j=(i+offset)%8;return {risk:j<n,plant:j%plants,flex:j<safe?1:alt,
  stock:buf,pipe:Array(d).fill(1),contract:0,cash:100,units:0,pivots:0,profit:0}});
 const concentration=sum(Array.from({length:plants},(_,j)=>(lanes.filter(l=>l.risk&&l.plant===j).length/n)**2));
 let active=false,ever=false,unfunded=0;
 const trace=[];
 const a={yes:0,active:0,starts:0,stops:0,rebuilt:0,renew:0,opportunities:0,units:0,raw:0,
  stock:0,idle:0,nominal:0,real:0,welfare:0,fees:0,leases:0,backup:0,denied:0,protected:0,
  pivots:0,investments:0,upstream:0,early:0,late:0,contract:0};
 for(let t=0;t<T;t++){
  let votes=0;
  for(const l of lanes){
   let available=l.stock;
   for(const q of l.pipe)available=Math.max(0,available+q-1);
   l.willing=l.risk&&!l.contract&&!available?p*5*b**d*(1-l.flex):0;
   l.yes=l.willing>=1-1e-10;
   votes+=+l.yes;
  }
  const cover=rule==='always'||(rule==='vote'&&votes>=5);
  a.yes+=votes/8;a.active+=+cover;a.fees+=8*cover;
  if(active){a.opportunities++;a.renew+=+cover}
  if(!active&&cover){a.starts++;a.rebuilt+=+ever}
  if(active&&!cover)a.stops++;
  active=cover;ever||=cover;
  if(t<T/5)a.early+=+cover;
  if(t>=4*T/5)a.late+=+cover;
  unfunded=cover?0:unfunded+1;
  let today=0,raw=0,leases=0;
  for(const [i,l] of lanes.entries()){
   if((votes===5&&l.yes)||(votes===4&&!l.yes)){a.pivots++;l.pivots++}
   // A ten-dispatch contract can be purchased before any current draws.
   const buy=invest&&!cover&&unfunded>=2&&l.willing*(1-b**10)/(1-b)>build&&l.cash>=build;
   if(buy){l.contract=10;a.investments++;leases+=build}
   const arrived=l.pipe.shift();
   l.stock+=arrived;
   const sold=+(l.stock>0);
   l.stock-=sold;
   const failure=l.risk&&u(seed,t,opts.common?0:l.plant)<p;
   const backup=failure&&!cover&&(l.contract>0||u(seed,t,50+(i+offset)%8)<l.flex);
   const live=!failure||cover||backup;
   // One catch-up unit when past shortfalls leave room. Outstanding units
   // count toward the inventory target. No replenishment beyond that target.
   const request=Math.min(2,buf+d-l.stock-sum(l.pipe));
   const shipped=live?request:0;
   if(request<0||l.stock<0||shipped>2)throw Error('stock bound');
   l.pipe.push(shipped);
   a.denied+=failure&&!live?request:0;a.protected+=failure&&cover?request:0;
   a.backup+=backup?shipped:0;a.contract+=+(l.contract>0);
   l.contract=Math.max(0,l.contract-1);
   l.cash+=8*sold-3*shipped-Number(cover)-build*buy;
   l.profit+=5*sold-Number(cover)-build*buy;
   l.units+=sold;
   raw+=shipped;today+=sold;a.stock+=l.stock;
  }
  const fees=8*cover;
  a.raw+=raw;a.units+=today;a.idle+=8-today;a.leases+=leases;
  a.upstream+=2*raw;a.nominal+=12*today+3*raw+fees+leases;
  a.real+=raw+4*today+fees+leases;
  a.welfare+=7*today-fees-leases;
  if(capture)trace.push({t,votes,cover,today,raw,leases,stocks:lanes.map(l=>l.stock),cash:lanes.map(l=>l.cash)});
 }
 const inventory=sum(lanes.map(l=>l.stock+sum(l.pipe)))-8*(buf+d);
 const profits=sum(lanes.map(l=>l.profit));
 const change=sum(lanes.map(l=>l.cash-100));
 if(inventory!==a.raw-a.units||change+3*inventory!==profits||
   a.welfare!==12*a.units-a.real+inventory||a.welfare!==change+a.upstream+inventory)
   throw Error('flow identity');
 const metrics=Object.fromEntries(Object.entries(a).map(([k,v])=>[k,v/T]));
 Object.assign(metrics,{concentration,secure:profits/T,liquid:change/T,stockDelta:inventory,
   worst:Math.min(...lanes.map(l=>l.profit))/T,power:a.pivots?sum(lanes.map(l=>(l.pivots/a.pivots)**2)):0,
   renewal:a.opportunities?a.renew/a.opportunities:0,ever:+ever,last:+active,early:a.early*5/T,late:a.late*5/T});
 return {metrics,trace};
}
