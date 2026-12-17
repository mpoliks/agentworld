import fs from 'node:fs';
import assert from 'node:assert/strict';
import {simulate} from '../../cycle5/job.mjs';
import {engine} from '../../cycle5/stream.mjs';

const cfg=JSON.parse(process.argv[2]), {seed,record}=cfg;
const ids=n=>Array.from({length:n},(_,i)=>i),six=ids(6),buyers=ids(8);
const sum=x=>x.reduce((a,b)=>a+b,0);
const prefix=simulate({seed,mode:'pair',forget:true,T:250,arms:['remove','never','random','rewire']}).rows;
const m=engine(),draw=m.tape(seed),alternative=m.tape(seed+300000);
const keys=['D','G','K','W','out','training','setup','maintenance','links','A','N','directN','instant','budget','minR','minT','concentration','failed','accept'];
const result=cfg.menu.map(config=>{
 const c={origin:'remove',strategy:'rotate',rate:.04,cost:.5,loss:.005,cap:12,refill:.12,
  size:2,period:100,preserve:null,...config};
 const base=prefix.find(r=>r.name===c.origin);
 const states=base.snapshot.map((links,i)=>{
  const k=[...base.snapshots.at(-1).K[i]];
  if(c.transfer)k.fill(Math.max(...k));
  return {links:[...links],k,money:c.cap};
 });
 return {c,states,metrics:Object.fromEntries(keys.map(k=>[k,0])),probes:[],w:0,volume:Array(6).fill(0)};
});
function audit(s,c,i,age){
 const {links,k,money}=s;
 const primary=links.reduce((a,b)=>k[b]>k[a]?b:a);
 const orders=six.slice().sort((a,b)=>k[b]-k[a]||a-b);
 const choices=orders.map((j,l)=>{
  const access=links.includes(j);
  let z=k[j],R=access?0:5,T=+!access;
  if(!access){
   if(c.preserve!==null && c.preserve*z<=money-5)R+=c.preserve*z;
   else z*=1-c.loss;
  }
  while(z<.6-1e-12&&c.rate>0&&T<1000){
   const gain=c.rate*(1-z);
   R+=.25+c.cost*gain;z+=gain;T++;
  }
  const tech=z>=.6-1e-12,afford=tech&&R<=money+1e-10,timely=tech&&T<=12;
  return {j,rank:l+1,K:k[j],gap:k[orders[0]]-k[j],principal:j===primary,
   access,tech,R:tech?R:null,T:tech?T:null,afford,timely,viable:afford&&timely};
 });
 return {i,age,money,primary,choices};
}
for(let age=1;age<=1000;age++){
 const t=250+age, f=draw(t),alt=alternative(t),trace={};
 const late=age>900,probe=late&&age%20===10;
 for(const run of result){
  const {c,states,metrics:v}=run;
  const keepTrace=record&&cfg.capture.includes(c.name);
  if(keepTrace)trace[c.name]=[];
  for(const i of buyers){
   const s=states[i],k=s.k;
   let bill=0,setup=0,upkeep=0,fail=0,accept=0;
   s.money=Math.min(c.cap,s.money+c.refill);
   if((age-1)%c.period===0){
    let target=s.links;
    if(c.strategy==='rotate')target=alt.order[i].slice(0,c.size);
    if(['voluntary','add'].includes(c.strategy)&&s.links.length===2){
     const benefit=20*10*.65*((1-c.p)*.35**2+c.p*.35);
     if(c.strategy==='add'||benefit>25)target=[...s.links,alt.order[i].find(j=>!s.links.includes(j))];
    }
    if(target!==s.links){
     const cost=5*target.filter(j=>!s.links.includes(j)).length;
     if(cost<=s.money){s.links=target;setup=cost;s.money-=cost;accept=1}
     else fail=1;
    }
   }
   const eligible=f.order[i].filter(j=>s.links.includes(j)&&f.up.includes(j));
   if(!c.blind)eligible.sort((a,b)=>k[b]-k[a]);
   const seller=eligible[0]??null;
   const sale=+(seller!==null);
   const practice=c.strategy==='practice'?alt.order[i].find(j=>!s.links.includes(j)):null;
   const before=sale?k[seller]:0;
   const used=new Set();
   for(const j of [seller,practice]){
    if(j===null)continue;
    const gain=c.rate*(1-k[j]),charge=c.cost*gain+(j===practice?.25:0);
    if(s.money>=charge){
     s.money-=charge;bill+=charge;k[j]+=gain;used.add(j);
     if(c.transfer)k.fill(k[j]);
    }else if(j===seller)used.add(j);
   }
   if(!c.transfer){
    for(const j of f.order[i])if(!used.has(j)){
     const cost=c.preserve*k[j];
     if(c.preserve!==null&&cost<=s.money){upkeep+=cost;s.money-=cost}
     else k[j]*=1-c.loss;
    }
   }else if(!sale)for(const j of six)k[j]*=1-c.loss;
   const work=sale*(7-before)+s.links.length-sale;
   const w=18*sale-work-setup-bill-upkeep;
   run.w+=w/8;
   assert(work<=10&&s.money>=-1e-9);
   if(keepTrace)trace[c.name].push({i,seller,practice,w,setup,bill,upkeep,work,...s});
   if(!late)continue;
   if(sale)run.volume[seller]++;
   let D=0;
   for(const j of six)for(let l=0;l<j;l++)D+=Math.abs(k[j]-k[l]);
   const sorted=[...k].sort((a,b)=>b-a);
   v.D+=D/15/800;v.G+=(sorted[0]-sorted[1])/800;v.K+=sum(k)/4800;
   v.W+=w/800;v.out+=sale/800;v.training+=bill/800;v.setup+=setup/800;
   v.maintenance+=upkeep/800;v.links+=s.links.length/800;v.budget+=s.money/800;
   v.failed+=fail/8;v.accept+=accept/8;
   if(probe){
    const row=audit(s,c,i,age);run.probes.push(row);
    const opts=row.choices.filter(x=>!x.principal),valid=opts.filter(x=>x.viable);
    v.A+=Number(opts.some(x=>x.afford))/40;v.N+=valid.length/40;
    v.directN+=valid.filter(x=>x.access).length/40;
    v.instant+=Number(valid.some(x=>x.T===0))/40;
    const possible=opts.filter(x=>x.tech);
    for(const key of ['R','T']){
     if(!possible.length)v['min'+key]=null;
     else if(v['min'+key]!==null)v['min'+key]+=Math.min(...possible.map(x=>x[key]))/40;
    }
   }
  }
 }
 if(record)fs.appendFileSync(record,JSON.stringify({t,up:f.up,trace})+'\n');
}
for(const r of result){
 r.metrics.concentration=sum(r.volume.map(n=>(n/sum(r.volume))**2));
 assert(r.probes.length===40);
}
console.log(JSON.stringify({result,record,MiB:process.resourceUsage().maxRSS/1024}));
