import fs from 'node:fs';
import {future} from './evolve.mjs';
import {episode} from '../recovery.mjs';
import {ids,sum,rules,draw} from '../market.mjs';
const {folder,index}=JSON.parse(process.argv[2]);
const job=JSON.parse(fs.readFileSync(process.env.C5C_ROOT+'/'+folder+'/'+String(index).padStart(5,'0')+'.json'));
const {seed}=job.config;
if(seed!==(folder==='bench'?100701:101001)+index)throw Error('seed mismatch');
const result={};
for(const arm of job.result.filter(a=>['fixed','rotate'].includes(a.c.name))){
 const ag=result[arm.c.name]={};
 function add(label,e,bought=0){
  const r=ag[label]??={n:0,losses:Array(8).fill(0),recovery:Array(14).fill(0)};
  r.n++;
  for(const [k,v] of Object.entries({...e.metrics,bought}))r[k]=(r[k]||0)+v;
  e.jobs.forEach((j,i)=>{r.losses[i]+=e.losses[i];r.recovery[j.ready]++});
 }
 for(const t of ids(5)){
  const rows=arm.probes.slice(8*t,8*t+8);
  const test=(label,opt)=>add(label,episode(rows,{seed,t,...opt}));
  test('links',{});
  for(const resource of ['training','registry','lanes','compute','inputs','joint'])test(resource,{resource});
  for(const rule of rules){
   test('slots_'+rule,{c:2,rule});
   test('combined_'+rule,{c:2,rule,resource:'joint'});
  }
  for(const shock of ['all','supplier','institution','region'])test(shock,{shock,c:2});
  test('outage',{shock:'all',resource:'outage',c:2});
  test('sameCount',{shock:'all',c:2,stock:[-2,0,-2,0,0,0]});
  const down=ids(6).map(j=>draw(seed,200+t,j)<1/3?-2:0);
  test('iid',{shock:'all',c:2,stock:down});
  test('cluster',{shock:'all',c:2,stock:ids(6).map(j=>down[j-j%2])});
 }
 let personal=Array(8).fill(0),social=Array(6).fill(0);
 let plans=[];
 for(const [t,rows] of Array.from(future(seed,arm)).entries()){
  const base=episode(rows,{seed,t,c:2,rule:'independent'});
  add('repeat',base);
  add('erosion',episode(rows,{seed,t,c:4-Math.floor(t/25),rule:'independent'}));
  add('flat',episode(rows,{seed,t,c:2+t%2,rule:'independent'}));
  if(t%5===0){
   plans=[];
   for(const price of [24,180,620]){
    const privateSlots=personal.map(x=>x>price);
    const stock=social.map(x=>+(x>price));
    for(const [kind,opt,count,signals] of [['private',{privateSlots},sum(privateSlots),8],['pool',{stock},sum(stock),40]]){
     plans.push({kind:kind+price,opt,count,bill:count*price+.02*signals});
    }
   }
   personal.fill(0);social.fill(0);
  }
  for(const p of plans){
   const buy=t%5===0;
   add(p.kind,episode(rows,{seed,t,c:2,rule:'independent',...p.opt,bill:buy?p.bill:0}),buy?p.count:0);
  }
  const seen=new Set();
  for(const i of base.a.order){
   const e=base.edges[i][0];
   if(e&&!base.picks[i]){
    const gain=10*(13-Math.max(1,e.T))-e.R;
    personal[i]+=gain;
    if(!seen.has(e.j)){social[e.j]+=gain;seen.add(e.j)}
   }
  }
 }
}
console.log(JSON.stringify({result,seed,MiB:process.resourceUsage().maxRSS/1024}));
