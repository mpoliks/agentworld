// One-period accounts. A failed plant, never a failed secure firm.
export const ids=Array.from({length:8},(_,i)=>i);
export const sum=a=>a.reduce((x,y)=>x+y,0);
export const modes=['disconnected','supplier','customer','complement','compute','physical','chain','cascade','competitor','inventory','substitute','redundant','recipe','reserve','rewire'];
export const actions=['abandon','protect','function','replace','develop','acquire','diversify'];
export function clear({mode='supplier',n=5,depth=3,price=8,elastic=1,kit=3,spareSlots=8,action='abandon'},shock){
 const exposed=i=>mode==='rewire'?i>=8-n:i<n;
 const offline=shock&&action!=='protect';
 const alternative=['function','replace','develop','acquire'].includes(action);
 const retired=['acquire','replace'].includes(action);
 const intact=!offline&&!retired;
 const restores=alternative||intact;
 const premium={abandon:0,protect:price,function:6,replace:9,develop:12,acquire:4,diversify:3}[action];
 const ledger={A:0,B:0,backup:0,households:0,inputs:0};
 const income=ids.map(()=>0),trace=[];
 let nominal=0,real=0,output=0,intermediate=0,used=0,inventory=0,transfer=0;
 function pay(from,to,v){
  if(v<0)throw Error('negative transfer');
  const book=(x,z)=>{if(typeof x==='number')income[x]+=z;else ledger[x]+=z};
  book(from,-v);book(to,v);nominal+=v;
 }
 function cost(actor,v){pay(actor,'inputs',v);real+=v}
 for(const i of ids){
  cost(i,premium/8);
  if(action==='acquire'){pay(i,'A',1);transfer++}
 }
 // Captive A/B orders, one unit per lane. A secure-owned acquisition
 // distributes net receipts to the eight new owners below.
 const owner=retired||offline&&alternative?'backup':'A';
 let tools=0;
 const capacity={A:(intact?8:0),B:8,backup:8};
 const throughput={A:0,B:0,backup:0};
 const stock={opening:8,closing:8};
 const shared={compute:8,power:8};
 let spare=spareSlots;
 for(const i of ids){
  const atRisk=exposed(i)&&mode!=='disconnected';
  const fallback=['inventory','substitute','redundant','recipe','reserve'].includes(mode)&&spare>0;
  if(atRisk&&!restores&&fallback)spare--;
  const partial=action==='diversify'&&i%2===0;
  let ready=!atRisk||restores||fallback||partial;
  const external=atRisk&&!intact&&(fallback||partial)&&!alternative;
  let plant=atRisk?external?'B':owner:'B';
  let maker=plant,assembler=i,reason='kit',stages=1;
  if(mode==='customer'){
   maker=i;assembler=plant;reason='customer order';
  }
  if(mode==='competitor'){
   maker='B';assembler=plant;reason='displaced sale';
   if(!ready)assembler=i;
  }
  if(mode==='complement')reason='essential half kit';
  if(['compute','physical','redundant'].includes(mode))reason=mode==='compute'?'compute slot':'power slot';
  if(mode==='chain'){stages=depth;reason='serial conversion'}
  if(mode==='cascade'){
   // Processing a kit also issues the physical tool needed by the next lane.
   // A starter tool is supplied at each root. Break groups every depth lanes.
   if(i%depth===0)tools=1;
   else{maker='B';ready=tools===1}
   tools=ready?1:0;reason='predecessor tool';
  }
  const qty=ready?1:mode==='competitor'?elastic:0;
  const old=mode==='inventory'&&external?qty:0;
  if(old){inventory+=old;stock.closing-=old}
  if(mode==='compute'||mode==='physical'||mode==='redundant'){
   const resource=mode==='compute'?'compute':'power';
   shared[resource]-=qty;
   if(shared[resource]<0)throw Error('resource overdraw');
  }
  const kitFlow=(src,q)=>{
   if(!q)return;
   if(typeof src==='string'&&!old){
    throughput[src]+=q;
    if(throughput[src]>capacity[src]+1e-8)throw Error('capacity');
   }
   cost(src,q);
   pay(assembler,src,kit*q);
   intermediate+=q;
  };
  if(mode==='complement'||mode==='recipe'){
   kitFlow('B',qty/2);kitFlow(maker,qty/2);
  }else kitFlow(maker,qty);
  let flow=qty;
  for(let stage=1;stage<stages;stage++){
   used+=flow;intermediate+=flow;
  }
  used+=flow;
  cost(assembler,4*flow);pay('households',assembler,12*flow);output+=flow;
  trace.push({i,atRisk,maker,assembler,qty,old,reason,stages,
   idle:stages*(1-qty),displaced:mode==='competitor'&&!ready?qty:0});
 }
 if(action==='acquire'||action==='develop'){
  const dividend=ledger.backup/8;
  for(const i of ids)pay('backup',i,dividend);
 }
 const welfare=12*output-real;
 const profits=sum(income)+ledger.A+ledger.B+ledger.backup;
 if(Math.abs(profits-welfare)>1e-8||Math.abs(used-intermediate)>1e-8||
    Math.abs(ledger.households+ledger.inputs+profits)>1e-8)throw Error('unbalanced');
 return {income,ledger,output,welfare,real,nominal,inventory,transfer,intermediate,stock,shared,throughput,trace};
}
export function assess(c){
 const {p=.3}=c;
 const mix=(a,b)=>a*(1-p)+b*p;
 const normal=clear(c,false),failure=clear(c,true);
 const income=ids.map(i=>mix(normal.income[i],failure.income[i]));
 const result={normal,failure,income,secure:sum(income)};
 for(const k of ['output','welfare','real','nominal','inventory','transfer'])result[k]=mix(normal[k],failure[k]);
 for(const k of ['A','B','backup'])result[k]=mix(normal.ledger[k],failure.ledger[k]);
 return result;
}
export function ballot(c){
 const a=assess({...c,action:'abandon'}),b=assess({...c,action:'protect'});
 const net=ids.map(i=>b.income[i]-a.income[i]);
 return {net,votes:net.filter(x=>x>=-1e-10).length,welfare:b.welfare-a.welfare};
}
