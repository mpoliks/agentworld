// Fixed fallback commitments. One portable, shared lease.
// Shocks are indexed independently of policy branches.
export const people=Array.from({length:8},(_,i)=>i);
const total=a=>a.reduce((x,y)=>x+y,0),avg=a=>total(a)/a.length;
const median=a=>{const x=[...a].sort((a,b)=>a-b);return (x[3]+x[4])/2};
const arr=f=>people.map(f);
function u(s,t,i,k){
 let x=(Math.imul(s,0x85ebca6b)^Math.imul(t+1,0x27d4eb2d)^Math.imul(i+1,0x9e3779b9)^Math.imul(k,0x165667b1))>>>0;
 x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b);
 return ((x^(x>>>16))>>>0)/4294967296;
}
export function start(origin,opt={}){
 const cfg={rule:'majority',price:180,prior:.75,free:false,credit:false,fixed:false,
            refill:.55,rate:.5,blind:false,...opt};
 const {seed,route,skill}=origin;
 const load=arr(i=>route.filter(j=>j===route[i]).length);
 const denied=new Set(route);
 const excess=total([...denied].map(j=>Math.max(0,route.filter(x=>x===j).length-2)));
 const risk=load.map(x=>Math.max(0,1-2/x));
 return {cfg,seed,route,skill:[...skill],risk,excess,epoch:0,active:false,ever:false,
  changed:false,balance:arr(()=>210),saved:arr(()=>0),denials:arr(()=>0),
  members:arr(()=>false),welfare:arr(()=>0),paid:arr(()=>0),income:arr(()=>0),
  poor:arr(()=>0),lastFailed:false};
}
export const rules=['none','voluntary','majority','qualified','unanimity','equal','resources','benefit','risk','mutual','private','adaptive','exclusive'];
const fees={none:0,voluntary:.3,majority:.25,qualified:.25,unanimity:.25,equal:.1,
 resources:.4,benefit:.5,risk:.4,mutual:.55,private:.15,adaptive:.5,exclusive:.15};
export function ballot(s,blind=false){
 const {cfg:c,epoch:h,skill,risk,excess,balance,denials}=s;
 const p=c.price,rule=c.rule;
 const monitor=c.free||rule==='none'?0:.1,admin=c.free?0:fees[rule]+(c.screen?.1:0);
 const costs=monitor+admin;
 const avail=arr(i=>c.credit?1e6:Math.max(0,balance[i]+(c.unlock?s.saved[i]:0)-costs));
 // Expected incremental output after mobilization, with no future draws.
 const exposure=arr(i=>blind?c.prior/8:excess?((1-c.rate)*risk[i]+c.rate*(risk[i]*5+denials[i])/(5+5*h))/excess:0);
 const value=arr(i=>5*exposure[i]*(rule==="exclusive"?Math.max(1,excess):1)*(120-(blind?12:18-10*skill[i])));
 const willing=arr(i=>Math.min(avail[i],value[i]));
 const share=arr(i=>willing[i]>=p/8);
 const kind=rule==='adaptive'&&s.changed?'benefit':rule;
 let w=arr(i=>kind==='resources'?Math.max(0,balance[i]):kind==='benefit'?value[i]:
    kind==='risk'?Math.sqrt(exposure[i]):1);
 if(!total(w))w.fill(1);
 const denom=total(w);
 let due=w.map(x=>x*p/denom);
 const votes=arr(i=>(value[i]>0||(rule==="adaptive"&&due[i]===0))&&willing[i]>=due[i]-1e-8);
 let approve=total(votes)>=({qualified:6,unanimity:8,majority:5,adaptive:5}[rule]??0);
 let members=arr(()=>true),proposal=approve;
 if(rule==='none'){approve=false;proposal=false;members.fill(false)}
 if(rule==='voluntary'){
  // Pledge half of personal surplus. Public use includes noncontributors.
  const offer=willing.map((x,i)=>u(s.seed,h,i,3)<(c.participation??.8)?x*(c.pledge??.5):0);
  approve=total(offer)>=p;proposal=total(offer)>0;
  due=offer.map(x=>x*p/(total(offer)||1));
 }else if(rule==='mutual'){
  // Open enrollment with equal dues. Requote until all remaining members accept.
  for(let k=0;k<8&&total(members);k++){
   const ask=p/total(members);
   members=arr(i=>members[i]&&willing[i]>=ask);
  }
  approve=total(members)>0;proposal=total(votes)>0;
  due=members.map(x=>x*p/(total(members)||1));
 }else if(['private','exclusive'].includes(rule)){
  const buyer=people.filter(i=>willing[i]>=p).sort((a,b)=>value[b]-value[a]||u(s.seed,h,a,7)-u(s.seed,h,b,7))[0];
  approve=buyer!==undefined;proposal=approve;
  due=arr(i=>i===buyer?p:0);
  if(rule==='exclusive')members=arr(i=>i===buyer);
 }
 if(c.screen&&!excess){approve=false;proposal=false}
 const solvent=due.every((x,i)=>x<=avail[i]+1e-8);
 const funded=approve&&solvent;
 const pay=due.map(x=>funded?x:0);
 return {monitor,admin,avail,share,value,willing,votes,approve,proposal,solvent,funded,pay,members,kind};
}
export function step(s){
 const {cfg:c,epoch:h,risk,route,seed}=s;
 const q=ballot(s,c.blind&&!h);
 const prev=s.active,was=s.ever;
 const {funded,pay,members}=q;
 if(funded&&Math.abs(total(pay)-c.price)>1e-6)throw Error('budget');
 const before=[...s.welfare],initial=[...s.balance],earned=arr(()=>0),recovery=arr(()=>0);
 const served=arr(()=>0),rescues=arr(()=>0),blocked=arr(()=>0),lost=arr(()=>0);
 const exit=arr(i=>s.members[i]&&!pay[i]);
 const entrants=arr(i=>!s.members[i]&&pay[i]>0);
 const debit=(i,x)=>{s.welfare[i]-=x;s.balance[i]-=x};
 const earn=(i,x)=>{earned[i]+=x;s.income[i]+=x;s.welfare[i]+=x;s.balance[i]+=x};
 for(const i of people){
  if(c.unlock){s.balance[i]+=s.saved[i];s.saved[i]=0}
  debit(i,q.monitor+q.admin+pay[i]);s.paid[i]+=pay[i];
 }
 for(let d=0;d<5;d++){
  const t=5*h+d;
  // Closed-form block of 88 identical ordinary days. Consumption outside welfare.
  for(const i of people){
   earn(i,88*(9+c.refill));
   s.balance[i]-=88*9;
   const saving=c.unlock?0:Math.max(0,s.balance[i]-240);
   s.saved[i]+=saving;s.balance[i]-=saving;
  }
  const slots=Array(6).fill(2),winners=new Set(),waiting=[];
  for(const i of [...people].sort((a,b)=>u(seed,t,a,1)-u(seed,t,b,1))){
   if(slots[route[i]]-- > 0)winners.add(i);
   else{
    s.denials[i]++;lost[i]++;
    if(members[i])waiting.push(i);
   }
  }
  if(funded&&waiting.length){
   const i=waiting.sort((a,b)=>u(seed,t,a,2)-u(seed,t,b,2))[0];
   winners.add(i);rescues[i]++;
  }
  for(const i of people){
   const bill=18-10*s.skill[i];
   if(winners.has(i)&&(c.credit||s.balance[i]>=bill)){
    debit(i,bill);if(c.rebate)s.balance[i]+=bill;recovery[i]+=bill;served[i]++;
    earn(i,120);
    if(!c.fixed)s.skill[i]+=.08*(1-s.skill[i]);
   }else{
    if(winners.has(i))blocked[i]++;
    if(!c.fixed)s.skill[i]*=.98;
   }
   // Subsistence draws down liquid reserves. Long-term savings remain locked.
   s.balance[i]-=Math.min(96,Math.max(0,s.balance[i]));
   if(s.balance[i]<25)s.poor[i]++;
  }
 }
 const gain=arr(i=>s.welfare[i]-before[i]);
 const next=arr(i=>pay[i]>0);
 const r={epoch:h,rule:c.rule,kind:q.kind,active:+funded,started:+(!prev&&funded),
  rebuilt:+(was&&!prev&&funded),dissolved:+(prev&&!funded),renew:+(prev&&funded),
  amended:+(q.kind==='benefit'&&c.rule==='adaptive'),approval:avg(q.votes),
  support:avg(q.share),willing:avg(q.willing),expected:avg(q.value),
  sufficient:+(total(q.willing)>=c.price),default:+(q.approve&&!q.solvent),
  shortfall:+(q.proposal&&!funded),entries:total(entrants),exits:total(exit),
  failedThenFunded:+(s.lastFailed&&funded),lowExit:total(exit.map((x,i)=>+(x&&!risk[i]))),members:total(next),
  selected:funded?total(risk.map((x,i)=>x*next[i]))/total(next):0,
  exposed:avg(risk),hhi:total(pay.map(x=>(x/c.price)**2)),
  freeUse:total(rescues.map((x,i)=>pay[i]?0:x)),rescues:total(rescues),
  blocked:total(blocked),income:avg(earned),welfare:avg(gain),investment:avg(pay),
  monitoring:q.monitor,admin:q.admin,recovery:avg(recovery),skill:avg(s.skill),
  liquid:avg(s.balance),wealth:avg(s.saved)+avg(s.balance),denied:total(lost)};
 if(c.rule==='adaptive'&&!funded)s.changed=!s.changed;
 s.lastFailed=q.approve&&!q.solvent;s.members=next;s.active=funded;s.ever||=funded;s.epoch++;
 return {r,q,gain,earned,initial,recovery,served,blocked,rescues,lost};
}
export function panel(origin,opt,n,trace=false){
 const s=start(origin,opt),a=ballot(s,true),b=ballot(s),metrics={},records=[];
 let previous,post,first,last,no=0;
 const early=arr(()=>0),late=arr(()=>0);
 for(let h=0;h<n;h++){
  const e=step(s);
  for(const [k,v] of Object.entries(e.r))if(typeof v==='number')metrics[k]=(metrics[k]||0)+v/n;
  if(trace)records.push({...e,cash:[...s.balance],skill:[...s.skill],wealth:arr(i=>s.balance[i]+s.saved[i])});
  if(!h)first=e.r.active;
  if(h===1)post=e.q.share;
  if(h>0&&previous===false)no++;
  previous=s.active;last=+s.active;
  for(const i of people){
   if(h<n/4)early[i]+=e.gain[i];
   if(h>=n*3/4)late[i]+=e.gain[i];
  }
 }
 const low=early.map(x=>x<median(early)-1e-8);
 const outcome=s.welfare.map(x=>x/n);
 const final=ballot(s).share;
 const peopleData=arr(i=>({i,risk:s.risk[i],paid:s.paid[i]/n,welfare:outcome[i],early:early[i]*4/n,late:late[i]*4/n,
  poor:s.poor[i]/(5*n),liquid:s.balance[i],wealth:s.balance[i]+s.saved[i],skill:s.skill[i],
  A:+a.share[i],B:+b.share[i],C:+post[i],final:+final[i]}));
 const m={...metrics,A:avg(a.share),B:avg(b.share),C:avg(post),endSupport:avg(final),
  flipAB:avg(arr(i=>+(a.share[i]!==b.share[i]))),flipBC:avg(arr(i=>+(b.share[i]!==post[i]))),
  first,last,ever:+s.ever,inactiveWindows:no,median:median(outcome),worst:Math.min(...outcome),
  poor:avg(s.poor)/(5*n),persistent:avg(arr(i=>+(low[i]&&late[i]<median(late)-1e-8))),
  maxPaid:Math.max(...s.paid)/n,turns:500*n};
 if(!Object.values(m).every(Number.isFinite)||Math.abs(m.welfare-m.income+m.monitoring+m.admin+m.investment+m.recovery)>1e-6)throw Error('accounting');
 return {m,outcome,peopleData,records};
}
