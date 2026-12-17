// One qualifying reservation per buyer. No policy sees future shocks.
export const ids=n=>Array.from({length:n},(_,i)=>i);
export const sum=a=>a.reduce((x,y)=>x+y,0);
export const rules=['optimal','independent','arrival','auction','cooperative','minimum','invest'];
export function draw(seed,t,i){
 let x=(seed^Math.imul(t,0x7feb352d)^Math.imul(i+1,0x9e3779b9))>>>0;
 x=Math.imul(x^(x>>>16),0x7feb352d);
 x=Math.imul(x^(x>>>15),0x846ca68b);
 return ((x^(x>>>16))>>>0)/4294967296;
}
export function menus(rows,deadline=12,shock='links'){
 return rows.map(r=>r.choices.filter(x=>x.tech&&x.afford&&x.T<=deadline&&
  (shock==='links'?!x.principal:shock==='institution'?x.access:
   shock==='supplier'?x.j!==0:shock==='region'?x.j>1:true))
   .sort((a,b)=>a.T-b.T||a.R-b.R||a.j-b.j));
}
// Enumerate supplier subsets, counting buyers trapped inside each cut.
export function bound(edges,cap){
 const masks=edges.map(es=>es.reduce((z,e)=>z|1<<e.j,0));
 let deficit=0,cut=0;
 for(let s=0;s<64;s++){
  let gap=0;
  for(let j=0;j<6;j++)if(s>>j&1)gap-=cap[j];
  for(const mask of masks)if(!(mask&~s))gap++;
  if(gap>deficit){deficit=gap;cut=s}
 }
 return {maximum:edges.length-deficit,cut,deficit};
}
export function allocate(rows,edges,capacity,rule,seed,t,served=[],extra=0){
 const n=rows.length,order=ids(n).sort((a,b)=>draw(seed,t,a)-draw(seed,t,b));
 const cap=[...capacity],slots=ids(6).map(()=>[]),picks=Array(n).fill(null);
 const demand=ids(6).map(j=>edges.filter(es=>es[0]?.j===j).length);
 const reports=sum(edges.map(es=>es.length));
 let info=0,ops=0,fees=0,capital=0;
 if(rule==='invest'||extra){
  const k=extra||(rule==='invest'?1:0);
  for(let h=0;h<k;h++){
   const j=ids(6).sort((a,b)=>(demand[b]-cap[b])-(demand[a]-cap[a]))[0];
   cap[j]++;capital+=24;
  }
  info+=n;ops+=6*k;
 }
 function admit(i,e){
  ops++;
  if(slots[e.j].length>=cap[e.j])return false;
  slots[e.j].push(i);picks[i]=e;return true;
 }
 function augment(i,seen){
  for(const e of edges[i]){
   const j=e.j;ops++;
   if(seen[j])continue;
   seen[j]=true;
   if(admit(i,e))return true;
   for(let h=0;h<slots[j].length;h++){
    if(augment(slots[j][h],seen)){
     slots[j][h]=i;picks[i]=e;return true;
    }
   }
  }
  return false;
 }
 if(['optimal','minimum','invest'].includes(rule)){
  info+=reports+6;
  if(rule==='minimum'){
   info+=n;
   order.sort((a,b)=>(served[a]||0)-(served[b]||0)||edges[a].length-edges[b].length);
  }
  for(const i of order)augment(i,[]);
 }else if(rule==='auction'){
  const offers=order.flatMap(i=>edges[i].map(e=>({i,e,bid:Math.max(0,rows[i].money-e.R)/(1+e.T)})));
  info+=2*offers.length;
  offers.sort((a,b)=>{ops++;return b.bid-a.bid});
  for(const {i,e,bid} of offers)if(!picks[i]&&admit(i,e))fees+=bid;
 }else{
  if(rule==='cooperative'){
   info+=reports+6;
   order.sort((a,b)=>edges[a].length-edges[b].length);
  }
  for(const i of order){
   const menu=rule==='cooperative'?[...edges[i]].sort((a,b)=>demand[a.j]-demand[b.j]):edges[i];
   for(const e of menu){
    info++;
    if(admit(i,e)||rule==='independent')break;
   }
  }
 }
 const count=picks.filter(Boolean).length;
 return {picks,order,count,cap,info,ops,fees,capital,cost:.02*info+.002*ops+capital};
}
